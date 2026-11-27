// fec.hpp — SMART-LINK Hamming(7,4) Forward Error Correction (Eq. 18 Live Codec)
// Encodes each 4-bit nibble into a 7-bit Hamming(7,4) codeword (rate 4/7, d_min = 3):
//   Bit positions (1-indexed): [1:p1, 2:p2, 3:d1, 4:p4, 5:d2, 6:d3, 7:d4]
//   Syndrome s = (s4<<2) | (s2<<1) | s1 directly gives the 1-indexed corrupted bit!
#pragma once
#include <cstddef>
#include <cstdint>
#include <vector>

namespace sl {

struct FecStats {
  size_t codewords = 0;
  size_t bits_corrected = 0;
};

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
  }
  return out;
}

}  // namespace sl
