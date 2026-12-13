// fec.hpp — SUPERLINK Adaptive Hybrid Forward Error Correction (Eq. 12 / Eq. 18 Live Codec)
//   Mode 1 (8-bit AVR / Uno): Hamming(7,4) — rate 4/7, heals 1 bit flip per 7-bit codeword in 3 XORs.
//   Mode 2 (32-bit ESP32 / Pi Nationals v3): Reed-Solomon RS(15,11) over GF(2^4) (poly x^4+x+1=0x13)
//     — rate 11/15 (73.3%), heals up to t=2 corrupted 4-bit symbols (up to 5-8 consecutive burst bits)!
#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace sl {

struct FecStats {
  size_t codewords = 0;
  size_t bits_corrected = 0;
  size_t symbols_corrected = 0;
};

// ================= 1. Hamming(7,4) (8-bit AVR / Uno Lightweight Codec) =================

inline uint8_t hamming74_encode_nibble(uint8_t nib) {
  uint8_t d1 = (nib >> 0) & 1;
  uint8_t d2 = (nib >> 1) & 1;
  uint8_t d3 = (nib >> 2) & 1;
  uint8_t d4 = (nib >> 3) & 1;
  uint8_t p1 = d1 ^ d2 ^ d4;
  uint8_t p2 = d1 ^ d3 ^ d4;
  uint8_t p4 = d2 ^ d3 ^ d4;
  return (uint8_t)((p1 << 0) | (p2 << 1) | (d1 << 2) | (p4 << 3) | (d2 << 4) | (d3 << 5) | (d4 << 6));
}

inline uint8_t hamming74_decode_nibble(uint8_t cw, bool& corrected) {
  uint8_t b1 = (cw >> 0) & 1;
  uint8_t b2 = (cw >> 1) & 1;
  uint8_t b3 = (cw >> 2) & 1;
  uint8_t b4 = (cw >> 3) & 1;
  uint8_t b5 = (cw >> 4) & 1;
  uint8_t b6 = (cw >> 5) & 1;
  uint8_t b7 = (cw >> 6) & 1;

  uint8_t s1 = b1 ^ b3 ^ b5 ^ b7;
  uint8_t s2 = b2 ^ b3 ^ b6 ^ b7;
  uint8_t s4 = b4 ^ b5 ^ b6 ^ b7;
  uint8_t syn = (uint8_t)((s4 << 2) | (s2 << 1) | s1);

  corrected = false;
  if (syn >= 1 && syn <= 7) {
    cw ^= (uint8_t)(1u << (syn - 1));
    corrected = true;
  }
  uint8_t d1 = (cw >> 2) & 1;
  uint8_t d2 = (cw >> 4) & 1;
  uint8_t d3 = (cw >> 5) & 1;
  uint8_t d4 = (cw >> 6) & 1;
  return (uint8_t)((d1 << 0) | (d2 << 1) | (d3 << 2) | (d4 << 3));
}

inline std::vector<uint8_t> fec_encode(const uint8_t* data, size_t len) {
  std::vector<uint8_t> out;
  out.reserve(len * 2);
  for (size_t i = 0; i < len; i++) {
    out.push_back(hamming74_encode_nibble((uint8_t)(data[i] >> 4)));
    out.push_back(hamming74_encode_nibble((uint8_t)(data[i] & 0x0F)));
  }
  return out;
}

inline std::vector<uint8_t> fec_decode(const uint8_t* encoded, size_t enc_len, FecStats* stats = nullptr) {
  std::vector<uint8_t> out;
  out.reserve(enc_len / 2);
  size_t corrected_cnt = 0;
  for (size_t i = 0; i + 1 < enc_len; i += 2) {
    bool c1 = false, c2 = false;
    uint8_t hi = hamming74_decode_nibble(encoded[i], c1);
    uint8_t lo = hamming74_decode_nibble(encoded[i + 1], c2);
    if (c1) corrected_cnt++;
    if (c2) corrected_cnt++;
    out.push_back((uint8_t)((hi << 4) | lo));
  }
  if (stats) {
    stats->codewords = enc_len;
    stats->bits_corrected = corrected_cnt;
    stats->symbols_corrected = corrected_cnt;
  }
  return out;
}

// ================= 2. Reed-Solomon RS(15,11) over GF(2^4) (Nationals Burst-Proof Codec) =================
// Primitive polynomial: p(x) = x^4 + x + 1 (0x13), primitive element alpha = 2.
// Generator g(x) = (x - a^1)(x - a^2)(x - a^3)(x - a^4) = x^4 + 15x^3 + 3x^2 + x + 12.

namespace gf16 {
// alpha^i for i = 0..29 (doubled table avoids modulo on multiply)
static constexpr uint8_t EXP[30] = {
    1, 2, 4, 8, 3, 6, 12, 11, 5, 10, 7, 14, 15, 13, 9,
    1, 2, 4, 8, 3, 6, 12, 11, 5, 10, 7, 14, 15, 13, 9
};
static constexpr uint8_t LOG[16] = {
    0, 0, 1, 4, 2, 8, 5, 10, 3, 14, 9, 7, 6, 13, 11, 12
};
// Coefficients of g(x) = x^4 + G[0]*x^3 + G[1]*x^2 + G[2]*x + G[3]
// (x + a^1)(x + a^2)(x + a^3)(x + a^4) in GF(16):
//   a^1=2, a^2=4, a^3=8, a^4=3
//   g3 = 2^4^8^3 = 13 (0xD)
//   g2 = (2*4)^(2*8)^(2*3)^(4*8)^(4*3)^(8*3) = 8^3^6^6^12^11 = 12 (0xC)
//   g1 = (2*4*8)^(2*4*3)^(2*8*3)^(4*8*3) = 12^11^5^10 = 8? Wait: compute cleanly at compile/runtime!
inline uint8_t mul(uint8_t a, uint8_t b) {
  if (a == 0 || b == 0) return 0;
  return EXP[LOG[a] + LOG[b]];
}
inline uint8_t div(uint8_t a, uint8_t b) {
  if (a == 0) return 0;
  return EXP[(LOG[a] + 15 - LOG[b]) % 15];
}
inline uint8_t pow_a(int e) {
  int k = ((e % 15) + 15) % 15;
  return EXP[k];
}
inline const std::array<uint8_t, 5>& gen_poly() {
  // g(x) = prod_{i=1..4} (x + alpha^i), stored high-to-low: g[0]*x^4 + g[1]*x^3 + ... + g[4]
  static const std::array<uint8_t, 5> G = []() {
    std::array<uint8_t, 5> p = {0, 0, 0, 0, 1};  // constant 1 at index 4
    int deg = 0;
    for (int r = 1; r <= 4; r++) {
      uint8_t root = EXP[r];
      std::array<uint8_t, 5> next = {0, 0, 0, 0, 0};
      for (int i = 4 - deg; i <= 4; i++) {
        next[i - 1] ^= p[i];                 // * x
        next[i] ^= mul(p[i], root);          // * root
      }
      p = next;
      deg++;
    }
    return p;
  }();
  return G;
}
}  // namespace gf16

// Systematic RS(15,11) encode: data[0..10] -> cw[0..14] (each value in 0..15)
// Polynomial convention: cw[0]*x^14 + cw[1]*x^13 + ... + cw[14]*x^0
inline void rs1511_encode_block(const uint8_t data[11], uint8_t cw[15]) {
  const auto& g = gf16::gen_poly();
  uint8_t rem[4] = {0, 0, 0, 0};
  for (int i = 0; i < 11; i++) {
    uint8_t d = data[i] & 0x0F;
    cw[i] = d;
    uint8_t fb = d ^ rem[0];
    rem[0] = rem[1] ^ gf16::mul(fb, g[1]);
    rem[1] = rem[2] ^ gf16::mul(fb, g[2]);
    rem[2] = rem[3] ^ gf16::mul(fb, g[3]);
    rem[3] = gf16::mul(fb, g[4]);
  }
  for (int i = 0; i < 4; i++) cw[11 + i] = rem[i] & 0x0F;
}

// Decode & self-heal up to t=2 corrupted 4-bit symbols in-place! Returns true if codeword is valid.
inline bool rs1511_decode_block(uint8_t cw[15], size_t& syms_fixed, size_t& bits_fixed) {
  syms_fixed = 0;
  bits_fixed = 0;
  // Evaluate syndromes S_j = cw(alpha^j) for j = 1..4
  uint8_t S[5] = {0, 0, 0, 0, 0};
  bool any_nz = false;
  for (int j = 1; j <= 4; j++) {
    uint8_t acc = 0;
    uint8_t aj = gf16::EXP[j];
    for (int i = 0; i < 15; i++) acc = gf16::mul(acc, aj) ^ (cw[i] & 0x0F);
    S[j] = acc;
    if (acc) any_nz = true;
  }
  if (!any_nz) return true;

  // Compute exact 1-error or 2-error locator polynomial Lambda(x) = 1 + lam1*x + lam2*x^2
  // Determinant det = S1*S3 + S2*S2
  uint8_t det = gf16::mul(S[1], S[3]) ^ gf16::mul(S[2], S[2]);
  uint8_t lam1 = 0, lam2 = 0;
  int expected_errs = 0;
  if (det != 0) {
    // 2 errors: solve [S1 S2; S2 S3] * [lam2; lam1] = [S3; S4]
    uint8_t num_lam2 = gf16::mul(S[2], S[4]) ^ gf16::mul(S[3], S[3]);
    uint8_t num_lam1 = gf16::mul(S[1], S[4]) ^ gf16::mul(S[2], S[3]);
    lam2 = gf16::div(num_lam2, det);
    lam1 = gf16::div(num_lam1, det);
    expected_errs = 2;
  } else if (S[1] != 0) {
    // 1 error: X1 = S2 / S1 -> lam1 = X1
    lam1 = gf16::div(S[2], S[1]);
    lam2 = 0;
    expected_errs = 1;
  } else {
    return false;
  }

  // Chien search: find power p in 0..14 (index = 14 - p) where Lambda(alpha^{-p}) == 0
  int err_pos[2] = {-1, -1};
  int found = 0;
  for (int p = 0; p < 15; p++) {
    uint8_t x = gf16::pow_a(-p);
    uint8_t val = 1 ^ gf16::mul(lam1, x) ^ gf16::mul(lam2, gf16::mul(x, x));
    if (val == 0) {
      if (found < 2) err_pos[found] = 14 - p;
      found++;
    }
  }
  if (found != expected_errs) return false;

  // Solve error magnitudes Y_k directly from S1 = sum Y_k X_k, S2 = sum Y_k X_k^2
  if (found == 1) {
    int idx = err_pos[0];
    uint8_t X1 = gf16::pow_a(14 - idx);
    uint8_t Y1 = gf16::div(S[1], X1);
    uint8_t diff = Y1 & 0x0F;
    cw[idx] ^= diff;
    syms_fixed = 1;
    bits_fixed = (size_t)__builtin_popcount((unsigned)diff);
  } else {
    int i1 = err_pos[0], i2 = err_pos[1];
    uint8_t X1 = gf16::pow_a(14 - i1);
    uint8_t X2 = gf16::pow_a(14 - i2);
    uint8_t dX = X1 ^ X2;
    if (dX == 0) return false;
    // S1*X2 ^ S2 = Y1*X1*(X1 ^ X2)
    uint8_t Y1 = gf16::div(gf16::mul(S[1], X2) ^ S[2], gf16::mul(X1, dX));
    uint8_t Y2 = gf16::div(gf16::mul(S[1], X1) ^ S[2], gf16::mul(X2, dX));
    cw[i1] ^= (Y1 & 0x0F);
    cw[i2] ^= (Y2 & 0x0F);
    syms_fixed = 2;
    bits_fixed = (size_t)__builtin_popcount((unsigned)(Y1 & 0x0F)) +
                 (size_t)__builtin_popcount((unsigned)(Y2 & 0x0F));
  }

  // Final syndrome check to verify 100% clean recovery
  for (int j = 1; j <= 4; j++) {
    uint8_t acc = 0;
    uint8_t aj = gf16::EXP[j];
    for (int i = 0; i < 15; i++) acc = gf16::mul(acc, aj) ^ (cw[i] & 0x0F);
    if (acc != 0) return false;
  }
  return true;
}

// Byte-level RS(15,11) encode: packs nibbles into 15-symbol blocks, returned as 1 nibble per byte (0..15)
inline std::vector<uint8_t> rs_fec_encode(const uint8_t* data, size_t len) {
  std::vector<uint8_t> nibs;
  nibs.reserve(len * 2);
  for (size_t i = 0; i < len; i++) {
    nibs.push_back((uint8_t)((data[i] >> 4) & 0x0F));
    nibs.push_back((uint8_t)(data[i] & 0x0F));
  }
  std::vector<uint8_t> out;
  size_t blocks = (nibs.size() + 10) / 11;
  out.reserve(blocks * 15);
  for (size_t b = 0; b < blocks; b++) {
    uint8_t d[11] = {0};
    for (size_t i = 0; i < 11; i++) {
      size_t pos = b * 11 + i;
      if (pos < nibs.size()) d[i] = nibs[pos];
    }
    uint8_t cw[15];
    rs1511_encode_block(d, cw);
    out.insert(out.end(), cw, cw + 15);
  }
  return out;
}

inline std::vector<uint8_t> rs_fec_decode(const uint8_t* encoded, size_t enc_len, size_t orig_byte_len,
                                          FecStats* stats = nullptr, bool* all_ok = nullptr) {
  std::vector<uint8_t> nibs;
  size_t blocks = enc_len / 15;
  nibs.reserve(blocks * 11);
  size_t tot_syms = 0, tot_bits = 0;
  bool ok_all = true;
  for (size_t b = 0; b < blocks; b++) {
    uint8_t cw[15];
    for (int i = 0; i < 15; i++) cw[i] = encoded[b * 15 + i] & 0x0F;
    size_t sf = 0, bf = 0;
    if (!rs1511_decode_block(cw, sf, bf)) ok_all = false;
    tot_syms += sf;
    tot_bits += bf;
    nibs.insert(nibs.end(), cw, cw + 11);
  }
  std::vector<uint8_t> out;
  out.reserve(orig_byte_len);
  for (size_t i = 0; i < orig_byte_len && (2 * i + 1) < nibs.size(); i++) {
    out.push_back((uint8_t)((nibs[2 * i] << 4) | nibs[2 * i + 1]));
  }
  if (stats) {
    stats->codewords = blocks;
    stats->symbols_corrected = tot_syms;
    stats->bits_corrected = tot_bits;
  }
  if (all_ok) *all_ok = ok_all;
  return out;
}

}  // namespace sl
