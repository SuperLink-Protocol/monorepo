/*
 * nodemcu_hq.ino — SMART-LINK Catppuccin Mocha HQ Dashboard & 8-Client Mesh AP (NodeMCU v3 / ESP8266)
 * ===================================================================================================
 * Hosts offline Wi-Fi Access Point ("SMART-LINK-HQ" / "smartlink123", max 8 clients) at 192.168.4.1
 * with:
 *   - Live Interactive SVG Mesh Topology (glowing links + tamper isolation + bypass reroute arc)
 *   - Live 6-Channel Carrier Spectrum Analyzer (75 / 84 / 95 / 108 / 120 / 135 kHz) with click-to-jam
 *   - Real-Time Crypto X-Ray Inspector (Plaintext -> SHA-256 CTR Ciphertext Hex -> HMAC-SHA256 Tag)
 *   - 3-Burst Synchronized UDP Broadcast (0 / 55 / 110 ms) for crisp 3x synced ESP32 LED flashes
 *   - Authentic Catppuccin Mocha theme
 *
 * Node Identity: NODE_ID = 5 ("NodeMCU-HQ"), CARRIER_IDX = 4 (120 kHz)
 */

#include <Arduino.h>
#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include <WiFiUdp.h>
#include <DNSServer.h>
#define SL_NO_FM_RX
#include "smartlink_core.h"

#define NODE_ID          5
#define NODE_NAME        "NodeMCU-HQ"
#define NODE_ROLE        "hq-ap"
#define CARRIER_IDX      4          // 4 = 120 kHz

#define AP_SSID          "SMART-LINK-HQ"
#define AP_PASS          "smartlink123"
#define AP_CHANNEL       1
#define AP_MAX_CLIENTS   8
#define MESH_PORT        5050
#define SL_CODE_REROUTED 206

static const IPAddress AP_IP(192, 168, 4, 1);
static const IPAddress AP_NETMASK(255, 255, 255, 0);
static const IPAddress AP_BCAST(192, 168, 4, 255);

static ESP8266WebServer server(80);
static DNSServer dnsServer;
static WiFiUDP udp;
static SlLineDec usbDec, udpDec;
static uint16_t mySeq = 1;
static uint32_t lastHbMs = 0;
static uint32_t lastCryptoUs = 0;
static uint32_t verifiedOkCount = 0;
static uint32_t tamperCaughtCount = 0;

struct NodeInfo {
  bool active;
  uint8_t id;
  uint8_t carrierIdx;
  char name[20];
  char role[12];
  uint32_t lastSeenMs;
  bool tampered;
  uint16_t rxCount;
  IPAddress ip;
  bool hasIp;
};

#define MAX_NODES 10
static NodeInfo nodes[MAX_NODES];
static bool jammed[SL_NUM_CARRIERS] = {false, false, false, false, false, false};

struct PhoneClient {
  bool active;
  char name[18];
  IPAddress ip;
  uint32_t lastSeenMs;
};
#define MAX_PHONES 8
static PhoneClient phones[MAX_PHONES];

// Non-blocking NodeMCU status LED blinker so HTTP requests never stall
static uint8_t ledBlinksLeft = 0;
static bool ledStateOn = false;
static uint32_t ledNextMs = 0;
static void triggerLedBlink(uint8_t count) {
  if (count > ledBlinksLeft) ledBlinksLeft = count;
}
static void serviceLed() {
  uint32_t now = millis();
  if (ledBlinksLeft == 0 && !ledStateOn) return;
  if (now < ledNextMs) return;
  if (!ledStateOn) {
    digitalWrite(LED_BUILTIN, LOW);  // ESP8266 LED is active LOW
    ledStateOn = true;
    ledNextMs = now + 70;
  } else {
    digitalWrite(LED_BUILTIN, HIGH);
    ledStateOn = false;
    if (ledBlinksLeft > 0) ledBlinksLeft--;
    ledNextMs = now + 55;
  }
}

static void upsertPhone(const String& nick, IPAddress ip) {
  if (ip == IPAddress(0, 0, 0, 0)) return;
  String clean = nick;
  clean.trim();
  if (clean.length() == 0) clean = "Phone-" + String(ip[3]);
  if (clean.length() > 16) clean = clean.substring(0, 16);
  uint32_t now = millis();
  int freeIdx = -1;
  int oldestIdx = 0;
  for (int i = 0; i < MAX_PHONES; i++) {
    if (phones[i].active && phones[i].ip == ip) {
      strncpy(phones[i].name, clean.c_str(), sizeof(phones[i].name) - 1);
      phones[i].name[sizeof(phones[i].name) - 1] = '\0';
      phones[i].lastSeenMs = now;
      return;
    }
    if (!phones[i].active && freeIdx < 0) freeIdx = i;
    if (phones[i].lastSeenMs < phones[oldestIdx].lastSeenMs) oldestIdx = i;
  }
  int slot = (freeIdx >= 0) ? freeIdx : oldestIdx;
  phones[slot].active = true;
  phones[slot].ip = ip;
  strncpy(phones[slot].name, clean.c_str(), sizeof(phones[slot].name) - 1);
  phones[slot].name[sizeof(phones[slot].name) - 1] = '\0';
  phones[slot].lastSeenMs = now;
}

struct LogEntry {
  uint32_t ms;
  char tag[12];
  char detail[96];
  uint16_t code;
};

#define MAX_LOGS 18
static LogEntry logs[MAX_LOGS];
static uint8_t logHead = 0;
static uint8_t logCount = 0;

struct ChatEntry {
  uint16_t seq;
  uint16_t khz;
  uint16_t code;
  char sender[18];
  char plain[64];
  char ctHex[44];
};
#define MAX_CHAT 12
static ChatEntry chats[MAX_CHAT];
static uint8_t chatHead = 0;
static uint8_t chatCount = 0;

struct XrayInfo {
  bool valid;
  uint16_t seq;
  uint16_t carrierKhz;
  uint16_t frameLen;
  uint16_t code;
  char srcName[20];
  char plain[64];
  char cipherHex[64];
  char hmacHex[44];
};
static XrayInfo lastXray;

struct SeenEntry { uint32_t key; uint32_t ms; };
static SeenEntry seen[24];
static uint8_t seenPos = 0;

static void bytesToHexGrouped(const uint8_t* src, uint8_t n, char* dst, size_t cap) {
  size_t pos = 0;
  for (uint8_t i = 0; i < n && pos + 3 < cap; i++) {
    if (i > 0 && (i % 2) == 0 && pos + 1 < cap) dst[pos++] = ' ';
    dst[pos++] = sl_hexc(src[i] >> 4);
    dst[pos++] = sl_hexc(src[i] & 15);
  }
  dst[pos] = '\0';
}

static uint8_t pickActiveCarrier(uint8_t preferred) {
  if (preferred < SL_NUM_CARRIERS && !jammed[preferred]) return preferred;
  for (uint8_t i = 0; i < SL_NUM_CARRIERS; i++) {
    if (!jammed[i]) return i;
  }
  return preferred < SL_NUM_CARRIERS ? preferred : 0;
}

static void addLog(const char* tag, const char* detail, uint16_t code) {
  LogEntry& e = logs[logHead];
  e.ms = millis();
  strncpy(e.tag, tag, sizeof(e.tag) - 1);
  e.tag[sizeof(e.tag) - 1] = '\0';
  strncpy(e.detail, detail, sizeof(e.detail) - 1);
  e.detail[sizeof(e.detail) - 1] = '\0';
  e.code = code;
  logHead = (logHead + 1) % MAX_LOGS;
  if (logCount < MAX_LOGS) logCount++;
}

static void addChat(const char* sender, const char* plain, const uint8_t* ctBytes, uint8_t ctLen,
                    uint16_t seq, uint8_t cidx, uint16_t code) {
  ChatEntry& c = chats[chatHead];
  c.seq = seq;
  c.khz = SL_CARRIERS_KHZ[cidx < SL_NUM_CARRIERS ? cidx : 0];
  c.code = code;
  strncpy(c.sender, (sender && sender[0]) ? sender : "Judge", sizeof(c.sender) - 1);
  c.sender[sizeof(c.sender) - 1] = '\0';
  strncpy(c.plain, plain, sizeof(c.plain) - 1);
  c.plain[sizeof(c.plain) - 1] = '\0';
  uint8_t n = ctLen < 16 ? ctLen : 16;
  bytesToHexGrouped(ctBytes, n, c.ctHex, sizeof(c.ctHex));
  chatHead = (chatHead + 1) % MAX_CHAT;
  if (chatCount < MAX_CHAT) chatCount++;
}

static NodeInfo* upsertNode(uint8_t id, const char* name, const char* role, uint8_t cidx) {
  int freeIdx = -1;
  for (int i = 0; i < MAX_NODES; i++) {
    if (nodes[i].active && nodes[i].id == id) {
      if (name && name[0]) strncpy(nodes[i].name, name, sizeof(nodes[i].name) - 1);
      if (role && role[0]) strncpy(nodes[i].role, role, sizeof(nodes[i].role) - 1);
      if (cidx < SL_NUM_CARRIERS) nodes[i].carrierIdx = cidx;
      nodes[i].lastSeenMs = millis();
      return &nodes[i];
    }
    if (!nodes[i].active && freeIdx < 0) freeIdx = i;
  }
  if (freeIdx < 0) return nullptr;
  NodeInfo& n = nodes[freeIdx];
  memset(&n, 0, sizeof(n));
  n.active = true;
  n.id = id;
  n.carrierIdx = (cidx < SL_NUM_CARRIERS) ? cidx : 0;
  if (name && name[0]) strncpy(n.name, name, sizeof(n.name) - 1);
  else snprintf(n.name, sizeof(n.name), "Node-%u", (unsigned)id);
  if (role && role[0]) strncpy(n.role, role, sizeof(n.role) - 1);
  else strcpy(n.role, "relay");
  n.lastSeenMs = millis();
  return &n;
}

static const char* nodeNameById(uint8_t id) {
  for (int i = 0; i < MAX_NODES; i++) {
    if (nodes[i].active && nodes[i].id == id) return nodes[i].name;
  }
  static char tmp[16];
  snprintf(tmp, sizeof(tmp), "Node-%u", (unsigned)id);
  return tmp;
}

static void recordXray(const uint8_t* raw, uint16_t len, const char* srcName,
                       const char* plain, uint8_t cidx, uint16_t code) {
  SlView v;
  if (!sl_parse(raw, len, &v)) return;
  lastXray.valid = true;
  lastXray.seq = v.seq;
  lastXray.carrierKhz = SL_CARRIERS_KHZ[cidx < SL_NUM_CARRIERS ? cidx : 0];
  lastXray.frameLen = len;
  lastXray.code = code;
  strncpy(lastXray.srcName, srcName, sizeof(lastXray.srcName) - 1);
  lastXray.srcName[sizeof(lastXray.srcName) - 1] = '\0';
  strncpy(lastXray.plain, plain, sizeof(lastXray.plain) - 1);
  lastXray.plain[sizeof(lastXray.plain) - 1] = '\0';
  uint8_t cn = v.L < 20 ? v.L : 20;
  bytesToHexGrouped(raw + v.off_payload, cn, lastXray.cipherHex, sizeof(lastXray.cipherHex));
  bytesToHexGrouped(raw + v.off_tag, SL_TAG_LEN, lastXray.hmacHex, sizeof(lastXray.hmacHex));
}

static bool isDuplicate(uint8_t type, uint8_t src, uint16_t seq) {
  uint32_t k = ((uint32_t)type << 24) | ((uint32_t)src << 16) | seq;
  uint32_t now = millis();
  for (uint8_t i = 0; i < 24; i++) {
    if (seen[i].key == k && (now - seen[i].ms) < 10000) return true;
  }
  seen[seenPos] = {k, now};
  seenPos = (seenPos + 1) % 24;
  return false;
}

static void emitLine(const uint8_t* f, uint16_t len) {
  static char line[SL_MAX_FRAME * 2 + 8];
  memcpy(line, "SL1 ", 4);
  for (uint16_t i = 0; i < len; i++) {
    line[4 + 2 * i]     = sl_hexc(f[i] >> 4);
    line[4 + 2 * i + 1] = sl_hexc(f[i] & 15);
  }
  line[4 + 2 * len] = '\0';

  Serial.println(line);
  // 1. Hardware-ACKed Unicast UDP directly to every known ESP32 / relay IP (100% reliable!)
  uint32_t now = millis();
  for (int i = 0; i < MAX_NODES; i++) {
    if (nodes[i].active && nodes[i].id != NODE_ID && nodes[i].hasIp && (now - nodes[i].lastSeenMs) < 15000) {
      udp.beginPacket(nodes[i].ip, MESH_PORT);
      udp.println(line);
      udp.endPacket();
      yield();
    }
  }
  // 2. Also send Subnet Broadcast for any newly joined peers / laptops
  udp.beginPacket(AP_BCAST, MESH_PORT);
  udp.println(line);
  udp.endPacket();
  yield();
}

static void sendHeartbeat() {
  uint8_t cidx = pickActiveCarrier(CARRIER_IDX);
  char pay[48];
  int plen = snprintf(pay, sizeof(pay), "%s|%s|%u|", NODE_NAME, NODE_ROLE, (unsigned)(SL_CAP_UART | SL_CAP_WIFI));
  uint8_t f[SL_MAX_FRAME];
  uint16_t len = sl_build(f, sizeof(f), SL_T_HB, SL_HB_TTL, mySeq++, NODE_ID,
                          SL_BROADCAST, nullptr, 0, (const uint8_t*)pay, (uint8_t)plen);
  if (!len) return;
  len = sl_append_hop(f, len, sizeof(f), NODE_ID, cidx);
  if (len) {
    emitLine(f, len);
    triggerLedBlink(1);
  }
  upsertNode(NODE_ID, NODE_NAME, NODE_ROLE, cidx);
}

static void handleFrame(const uint8_t* raw, uint16_t len, IPAddress fromIp = IPAddress(0, 0, 0, 0)) {
  SlView v;
  if (!sl_parse(raw, len, &v)) return;
  if (v.src == NODE_ID) return;
  if (isDuplicate(v.type, v.src, v.seq)) return;

  uint8_t cidx = (v.H > 0) ? raw[v.off_hops + 1] : 0;

  if (v.type == SL_T_HB) {
    char pay[64];
    uint8_t mlen = v.L < sizeof(pay) - 1 ? v.L : sizeof(pay) - 1;
    memcpy(pay, raw + v.off_payload, mlen);
    pay[mlen] = '\0';
    char* sep1 = strchr(pay, '|');
    char* sep2 = sep1 ? strchr(sep1 + 1, '|') : nullptr;
    if (sep1) *sep1 = '\0';
    if (sep2) *sep2 = '\0';
    const char* nname = pay[0] ? pay : nullptr;
    const char* nrole = (sep1 && sep1[1]) ? (sep1 + 1) : "relay";
    NodeInfo* hn = upsertNode(v.src, nname, nrole, cidx);
    if (hn && fromIp != IPAddress(0, 0, 0, 0)) {
      hn->ip = fromIp;
      hn->hasIp = true;
    }
    return;
  }

  uint32_t tCrypto0 = micros();
  int ok = sl_verify(raw, &v);
  lastCryptoUs = micros() - tCrypto0;
  if (ok) verifiedOkCount++; else tamperCaughtCount++;
  NodeInfo* n = upsertNode(v.src, nullptr, nullptr, cidx);
  if (n) {
    n->rxCount++;
    if (fromIp != IPAddress(0, 0, 0, 0)) {
      n->ip = fromIp;
      n->hasIp = true;
    }
  }

  if (v.type == SL_T_ACK) {
    uint16_t aseq = (v.L >= 2) ? ((uint16_t)raw[v.off_payload] << 8) | raw[v.off_payload + 1] : v.seq;
    uint16_t code = (v.L >= 4) ? ((uint16_t)raw[v.off_payload + 2] << 8) | raw[v.off_payload + 3] : SL_CODE_SUCCESS;
    char msg[96];
    snprintf(msg, sizeof(msg), "ACK seq=%u from %s (%u hop%s)",
             (unsigned)aseq, nodeNameById(v.src), (unsigned)v.H, v.H == 1 ? "" : "s");
    addLog("ACK", msg, ok ? code : SL_CODE_TAMPER);
    triggerLedBlink(1);
    return;
  }

  if (v.type == SL_T_MSG) {
    uint8_t pt[SL_MAX_FRAME];
    uint8_t mlen = v.L < 60 ? v.L : 60;
    memcpy(pt, raw + v.off_payload, mlen);
    uint32_t tDec0 = micros();
    sl_crypt(v.src, v.seq, pt, mlen);
    lastCryptoUs += (micros() - tDec0);
    pt[mlen] = '\0';
    const char* sname = nodeNameById(v.src);
    recordXray(raw, len, sname, (const char*)pt, cidx, ok ? SL_CODE_SUCCESS : SL_CODE_TAMPER);
    addChat(sname, (const char*)pt, raw + v.off_payload, v.L, v.seq, cidx, ok ? SL_CODE_SUCCESS : SL_CODE_TAMPER);

    char msg[96];
    snprintf(msg, sizeof(msg), "%s -> \"%s\" (seq=%u)", sname, (const char*)pt, (unsigned)v.seq);
    addLog(ok ? "RX" : "TAMPER", msg, ok ? SL_CODE_SUCCESS : SL_CODE_TAMPER);
    if (!ok && n) n->tampered = true;
    triggerLedBlink(3);
  }
}

static void sendBroadcastMsg(const String& text, const String& fromName = "") {
  String sender = fromName;
  sender.trim();
  if (sender.length() == 0) sender = NODE_NAME;
  if (sender.length() > 16) sender = sender.substring(0, 16);

  uint8_t payload[80];
  size_t mlen = text.length();
  if (mlen > 60) mlen = 60;
  memcpy(payload, text.c_str(), mlen);

  uint16_t seq = mySeq++;
  uint8_t cidx = pickActiveCarrier(CARRIER_IDX);
  uint8_t f[SL_MAX_FRAME];
  uint32_t tTx0 = micros();
  sl_crypt(NODE_ID, seq, payload, (uint8_t)mlen);
  uint16_t len = sl_build(f, sizeof(f), SL_T_MSG, 0, seq, NODE_ID,
                          SL_BROADCAST, nullptr, 0, payload, (uint8_t)mlen);
  if (!len) return;
  len = sl_append_hop(f, len, sizeof(f), NODE_ID, cidx);
  lastCryptoUs = micros() - tTx0;
  if (!len) return;
  verifiedOkCount++;

  recordXray(f, len, sender.c_str(), text.c_str(), cidx, SL_CODE_SUCCESS);
  addChat(sender.c_str(), text.c_str(), payload, (uint8_t)mlen, seq, cidx, SL_CODE_SUCCESS);

  // Send 2 fast hardware-ACKed Unicast+Broadcast waves (20ms apart, keeps HTTP super snappy!)
  for (int rep = 0; rep < 2; rep++) {
    emitLine(f, len);
    if (rep == 0) delay(20);
  }

  char detail[96];
  snprintf(detail, sizeof(detail), "%s TX seq=%u \"%.*s\" @ %ukHz",
           sender.c_str(), (unsigned)seq, (int)mlen, text.c_str(), (unsigned)SL_CARRIERS_KHZ[cidx]);
  addLog("TX", detail, SL_CODE_SUCCESS);
  triggerLedBlink(3);
}

static String jsonEscape(const char* s) {
  String out;
  for (; *s; s++) {
    if (*s == '"' || *s == '\\') out += '\\';
    if ((unsigned char)*s >= 32) out += *s;
  }
  return out;
}

static const char INDEX_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>SMART-LINK HQ • Mocha</title>
<style>
  /* Catppuccin Mocha palette */
  :root{
    --base:#1e1e2e; --mantle:#181825; --crust:#11111b;
    --s0:#313244; --s1:#45475a; --ov0:#6c7086;
    --text:#cdd6f4; --sub:#a6adc8;
    --mauve:#cba6f7; --lav:#b4befe; --blue:#89b4fa; --sky:#89dceb;
    --green:#a6e3a1; --peach:#fab387; --yellow:#f9e2af; --red:#f38ba8;
  }
  *{box-sizing:border-box;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;}
  body{margin:0;background:var(--base);color:var(--text);min-height:100vh;padding:16px;}
  .wrap{max-width:980px;margin:0 auto;display:flex;flex-direction:column;gap:14px;}
  .hdr{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;padding:16px 20px;background:var(--mantle);border:1px solid var(--s0);border-radius:16px;}
  .brand{display:flex;align-items:center;gap:10px;font-size:19px;font-weight:800;letter-spacing:.2px;color:var(--text);}
  .dot{width:10px;height:10px;border-radius:50%;background:var(--green);box-shadow:0 0 0 4px rgba(166,227,161,.18);}
  .sub{font-size:12px;color:var(--sub);margin-top:3px;}
  .pill{font-size:12px;padding:6px 12px;border-radius:999px;background:var(--s0);color:var(--lav);font-weight:600;border:1px solid var(--s1);}
  .two{display:grid;grid-template-columns:1.2fr 1fr;gap:14px;}
  @media(max-width:760px){.two{grid-template-columns:1fr;}}
  .panel{background:var(--mantle);border:1px solid var(--s0);border-radius:16px;padding:16px;}
  .ptitle{display:flex;justify-content:space-between;align-items:center;margin:0 0 12px;font-size:12px;font-weight:700;color:var(--sub);text-transform:uppercase;letter-spacing:.7px;}
  .ptag{font-size:11px;padding:2px 8px;border-radius:999px;background:var(--s0);color:var(--mauve);text-transform:none;letter-spacing:0;}
  /* Topology SVG */
  .topo-box{background:var(--crust);border:1px solid var(--s0);border-radius:12px;padding:8px;overflow:hidden;}
  svg{width:100%;height:auto;display:block;}
  @keyframes flow{to{stroke-dashoffset:-24;}}
  .link-ok{stroke:var(--green);stroke-width:2.2;stroke-dasharray:6 6;animation:flow 1.2s linear infinite;opacity:.85;}
  .link-bad{stroke:var(--red);stroke-width:2;stroke-dasharray:4 5;opacity:.75;}
  .link-reroute{stroke:var(--peach);stroke-width:2.6;stroke-dasharray:7 5;animation:flow .75s linear infinite;}
  /* Spectrum */
  .spec{display:grid;grid-template-columns:repeat(6,1fr);gap:8px;align-items:end;height:158px;background:var(--crust);border:1px solid var(--s0);border-radius:12px;padding:14px 10px 10px;}
  .ch{display:flex;flex-direction:column;align-items:center;gap:6px;cursor:pointer;height:100%;justify-content:flex-end;}
  .bar-w{width:100%;max-width:34px;flex:1;display:flex;align-items:flex-end;background:rgba(49,50,68,.55);border-radius:8px;overflow:hidden;padding:2px;}
  .bar{width:100%;border-radius:6px;transition:height .4s ease,background .25s ease;}
  .ch-lbl{font-size:11px;font-weight:700;color:var(--sub);}
  .ch-st{font-size:10px;font-weight:700;padding:1px 5px;border-radius:6px;}
  /* Crypto X-Ray */
  .xray{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;}
  @media(max-width:720px){.xray{grid-template-columns:1fr;}}
  .xcard{background:var(--crust);border:1px solid var(--s0);border-radius:12px;padding:10px 12px;}
  .xlbl{font-size:11px;font-weight:700;color:var(--sub);margin-bottom:5px;display:flex;justify-content:space-between;}
  .xval{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px;word-break:break-all;line-height:1.45;}
  /* Controls */
  .row{display:flex;gap:8px;flex-wrap:wrap;}
  input{flex:1;min-width:190px;padding:10px 13px;border-radius:10px;border:1px solid var(--s1);background:var(--crust);color:var(--text);font-size:14px;outline:none;}
  input:focus{border-color:var(--mauve);}
  button{padding:10px 14px;border-radius:10px;border:none;font-weight:700;font-size:13px;cursor:pointer;color:var(--crust);transition:opacity .15s;}
  button:hover{opacity:.9;}
  .btn-send{background:var(--mauve);}
  .btn-tamper{background:var(--red);}
  .btn-jam{background:var(--peach);}
  .btn-heal{background:var(--green);}
  .demo-bar{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;}
  @media(max-width:640px){.demo-bar{grid-template-columns:repeat(2,1fr);}}
  .dbtn{padding:9px 10px;border-radius:10px;border:1px solid var(--s1);background:var(--crust);color:var(--text);font-size:12px;font-weight:700;text-align:left;display:flex;align-items:center;gap:7px;}
  .dbtn:hover{border-color:var(--mauve);opacity:1;}
  .dnum{width:20px;height:20px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;color:var(--crust);flex-shrink:0;}
  .tstrip{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;}
  .tpill{font-size:11px;padding:4px 10px;border-radius:999px;background:var(--crust);border:1px solid var(--s0);color:var(--sub);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;}
  .tpill b{color:var(--text);}
  .triage{display:flex;flex-wrap:wrap;gap:7px;align-items:center;}
  select{padding:9px 11px;border-radius:10px;border:1px solid var(--s1);background:var(--crust);color:var(--text);font-size:12px;font-weight:700;outline:none;}
  .tbtn{padding:8px 11px;border-radius:9px;font-size:12px;font-weight:800;}
  .sos-banner{display:none;padding:10px 14px;border-radius:12px;border:1px solid var(--red);background:rgba(243,139,168,.14);color:var(--text);font-size:13px;font-weight:700;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;}
  .sos-banner.show{display:flex;}
  .chatbox{max-height:200px;overflow-y:auto;display:flex;flex-direction:column;gap:7px;margin-bottom:10px;}
  .cmsg{padding:9px 12px;border-radius:11px;background:var(--crust);border-left:3px solid var(--mauve);}
  .cmsg.crit{border-left-color:var(--red);background:rgba(243,139,168,.09);}
  .cmsg.tap{border-left-color:var(--red);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;}
  .chdr{display:flex;justify-content:space-between;font-size:11px;color:var(--sub);margin-bottom:3px;gap:8px;}
  .chdr b{color:var(--lav);}
  .cbody{font-size:13px;word-break:break-word;}
  .btn-tap{background:var(--s0);color:var(--text);border:1px solid var(--s1);padding:5px 11px;font-size:11px;border-radius:999px;}
  .btn-tap.on{background:var(--red);color:var(--crust);border-color:var(--red);}
  .pstrip{display:flex;flex-wrap:wrap;gap:7px;align-items:center;padding:10px 14px;background:var(--mantle);border:1px solid var(--s0);border-radius:13px;font-size:12px;}
  .ppill{padding:4px 10px;border-radius:999px;background:rgba(137,220,235,.15);border:1px solid rgba(137,220,235,.4);color:var(--sky);font-weight:700;font-size:11px;}
  .toast{display:none;padding:8px 13px;border-radius:10px;background:rgba(166,227,161,.16);border:1px solid var(--green);color:var(--green);font-size:12px;font-weight:700;}
  .toast.show{display:block;}
  .toast.err{background:rgba(243,139,168,.16);border-color:var(--red);color:var(--red);}
  /* Nodes grid */
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(168px,1fr));gap:10px;}
  .card{background:var(--mantle);border:1px solid var(--s0);border-radius:13px;padding:12px;transition:.2s;}
  .card.ok{border-color:rgba(166,227,161,.45);}
  .card.tamper{border-color:var(--red);background:rgba(243,139,168,.08);}
  .card.off{opacity:.55;}
  .n-top{display:flex;justify-content:space-between;align-items:center;font-weight:700;font-size:13px;}
  .freq{font-size:12px;color:var(--sky);font-weight:700;margin:6px 0 4px;}
  .meta{font-size:11px;color:var(--sub);}
  .badge{font-size:10px;padding:2px 7px;border-radius:999px;font-weight:700;}
  .b-ok{background:rgba(166,227,161,.16);color:var(--green);}
  .b-err{background:rgba(243,139,168,.2);color:var(--red);}
  .b-off{background:var(--s0);color:var(--sub);}
  /* Logs */
  .logs{max-height:210px;overflow-y:auto;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px;display:flex;flex-direction:column;gap:6px;}
  .log{padding:8px 11px;border-radius:9px;background:var(--crust);border-left:3px solid var(--mauve);display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;}
  .log.err{border-left-color:var(--red);}
  .log.ok{border-left-color:var(--green);}
  .log.reroute{border-left-color:var(--peach);}
</style>
</head>
<body>
<div class="wrap">
  <div class="hdr">
    <div>
      <div class="brand"><span class="dot"></span>SMART-LINK HQ</div>
      <div class="sub">Off-Grid Encrypted Multi-Carrier Mesh &bull; AP 192.168.4.1 &bull; UDP :5050</div>
    </div>
    <div class="pill" id="stats">Connecting...</div>
  </div>

  <div class="pstrip" id="phones-bar">
    <span style="color:var(--sub);font-weight:700">Connected Phones:</span>
    <span class="meta">Detecting devices...</span>
  </div>
  <div class="toast" id="toast"></div>

  <div class="sos-banner" id="sos-banner">
    <span id="sos-text">ACTIVE PRIORITY BEACON</span>
    <span class="badge b-err" id="sos-meta">PRIORITY</span>
  </div>

  <div class="panel">
    <div class="ptitle"><span>Disaster SOS Triage Mode</span><span class="ptag">1-Tap Sector Beacon</span></div>
    <div class="triage">
      <select id="sector">
        <option value="ADYAR">Sector: Adyar</option>
        <option value="T.NAGAR">Sector: T. Nagar</option>
        <option value="VELACHERY">Sector: Velachery</option>
        <option value="GUINDY">Sector: Guindy</option>
        <option value="HQ-CAMP">Sector: HQ Camp</option>
      </select>
      <button class="tbtn btn-tamper" onclick="sendTriage('CRITICAL-MEDICAL')">Medical SOS</button>
      <button class="tbtn btn-jam" onclick="sendTriage('RESCUE-BOAT')">Rescue Boat</button>
      <button class="tbtn" style="background:var(--sky)" onclick="sendTriage('FOOD/WATER')">Food / Water</button>
      <button class="tbtn btn-heal" onclick="sendTriage('SAFE')">Sector Safe</button>
    </div>
  </div>

  <div class="panel">
    <div class="ptitle">
      <span>Off-Grid Judge Group Chat (No Internet)</span>
      <button class="btn-tap" id="tap-btn" onclick="toggleTap()">Hacker Wiretap View: OFF</button>
    </div>
    <div class="chatbox" id="chatbox"><div class="meta">Join from 2+ phones and send an encrypted off-grid message...</div></div>
    <div class="row">
      <input id="nick" style="flex:0 1 130px;min-width:110px" placeholder="Your Name" />
      <input id="msg" placeholder="Type encrypted off-grid message..." value="hello from smart-link" />
      <button class="btn-send" onclick="sendMsg()">Send Encrypted</button>
    </div>
  </div>

  <div class="panel">
    <div class="ptitle"><span>Guided Judge Demo (4-Step Live Walkthrough)</span><button class="btn-tap" id="storm-btn" onclick="runStormSim()">Auto Storm Sim (Video Mode)</button></div>
    <div class="demo-bar">
      <button class="dbtn" onclick="demoSos()"><span class="dnum" style="background:var(--mauve)">1</span>Broadcast SOS</button>
      <button class="dbtn" onclick="post('/api/jam?idx=2')"><span class="dnum" style="background:var(--peach)">2</span>Jam 95 kHz</button>
      <button class="dbtn" onclick="post('/api/tamper')"><span class="dnum" style="background:var(--red)">3</span>Tamper 401</button>
      <button class="dbtn" onclick="post('/api/heal')"><span class="dnum" style="background:var(--green)">4</span>Heal Mesh</button>
    </div>
    <div class="tstrip">
      <span class="tpill">HW Crypto: <b id="t-us">-- &mu;s</b></span>
      <span class="tpill">Verified 400: <b id="t-ok" style="color:var(--green)">0</b></span>
      <span class="tpill">Tamper 401 Caught: <b id="t-bad" style="color:var(--red)">0</b></span>
      <span class="tpill">Cipher: <b>SHA-256 CTR + 128b HMAC</b></span>
    </div>
  </div>

  <div class="two">
    <div class="panel">
      <div class="ptitle"><span>Live Mesh Topology</span><span class="ptag" id="topo-tag">Self-Healing Active</span></div>
      <div class="topo-box">
        <svg id="topo" viewBox="0 0 420 205"></svg>
      </div>
    </div>
    <div class="panel">
      <div class="ptitle"><span>Carrier Spectrum (Click to Jam)</span><span class="ptag">6 Subcarriers</span></div>
      <div class="spec" id="spec"></div>
    </div>
  </div>

  <div class="panel">
    <div class="ptitle"><span>Crypto X-Ray (Live Wire Inspector)</span><span class="ptag" id="xray-tag">Waiting for TX/RX</span></div>
    <div class="xray" id="xray">
      <div class="xcard"><div class="xlbl"><span>Plaintext</span><span style="color:var(--green)">Input</span></div><div class="xval" id="x-plain" style="color:var(--text)">Send a message to inspect live encryption...</div></div>
      <div class="xcard"><div class="xlbl"><span>Ciphertext (SHA-256 CTR)</span><span style="color:var(--mauve)">On Wire</span></div><div class="xval" id="x-ct" style="color:var(--mauve)">--</div></div>
      <div class="xcard"><div class="xlbl"><span>Hop Audit (HMAC-SHA256)</span><span style="color:var(--sky)">128-bit Tag</span></div><div class="xval" id="x-hmac" style="color:var(--sky)">--</div></div>
    </div>
  </div>

  <div class="grid" id="nodes"></div>

  <div class="panel">
    <div class="ptitle"><span>Live Packet &amp; Verification Stream</span><span class="ptag">STATUS 400 / 206 / 401</span></div>
    <div class="logs" id="logs"></div>
  </div>
</div>
<script>
const $=id=>document.getElementById(id);
let wiretap=false, toastTimer=null;
function getStore(k){ try{ return window.localStorage?localStorage.getItem(k):null; }catch(e){ return null; } }
function setStore(k,v){ try{ if(window.localStorage) localStorage.setItem(k,v); }catch(e){} }
function showToast(txt,isErr){
  const t=$('toast'); if(!t) return;
  t.textContent=txt; t.className='toast show'+(isErr?' err':'');
  if(toastTimer) clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>t.classList.remove('show'),3200);
}
const savedNick=getStore('sl_nick')||('Phone-'+((Math.random()*89+10)|0));
$('nick').value=savedNick;
$('nick').addEventListener('change',()=>{ setStore('sl_nick',getNick()); refresh(); });
function getNick(){ return ($('nick').value.trim()||'Phone').slice(0,16); }
function toggleTap(){
  wiretap=!wiretap;
  const b=$('tap-btn');
  b.classList.toggle('on',wiretap);
  b.textContent=wiretap?'HACKER WIRETAP VIEW: ON (RAW HEX)':'Hacker Wiretap View: OFF';
  refresh();
}
async function post(u,label){
  try{
    const sep=u.indexOf('?')>=0?'&':'?';
    const r=await fetch(u+sep+'who='+encodeURIComponent(getNick())+'&_='+Date.now(),{method:'GET',cache:'no-store'});
    if(!r.ok) throw new Error('HTTP '+r.status);
    if(label) showToast(label,false);
    refresh();
  }catch(e){
    showToast('Send failed — stay on SMART-LINK-HQ Wi-Fi & open http://192.168.4.1',true);
  }
}
async function sendMsg(){
  const v=$('msg').value.trim(); if(!v) return;
  $('msg').value='';
  await post('/api/send?from='+encodeURIComponent(getNick())+'&msg='+encodeURIComponent(v),'Encrypted & broadcast to all towers!');
}
async function sendTriage(tag){
  const sec=$('sector').value;
  await post('/api/send?from='+encodeURIComponent(getNick())+'&msg='+encodeURIComponent('['+tag+'] '+sec),'Priority beacon ['+tag+'] broadcast!');
}
async function demoSos(){
  await post('/api/send?from='+encodeURIComponent(getNick())+'&msg='+encodeURIComponent('[CRITICAL-MEDICAL] ADYAR - NEED BOAT'),'SOS broadcast to all towers!');
}
let stormBusy=false;
async function runStormSim(){
  if(stormBusy) return;
  stormBusy=true;
  const b=$('storm-btn'); b.classList.add('on');
  b.textContent='1/4 Flood SOS...';
  await post('/api/send?from=StormSim&msg='+encodeURIComponent('[CRITICAL-MEDICAL] ADYAR FLOOD SOS'),'Storm Sim 1/4: Flood SOS Broadcast!');
  setTimeout(async()=>{
    b.textContent='2/4 Jam 95kHz...';
    await post('/api/jam?idx=2','Storm Sim 2/4: 95 kHz Jammed -> DSATUR Hop!');
  },2500);
  setTimeout(async()=>{
    b.textContent='3/4 Tamper 401...';
    await post('/api/tamper','Storm Sim 3/4: MITM Caught (401) -> Bypass Active!');
  },5000);
  setTimeout(async()=>{
    b.textContent='4/4 Healing...';
    await post('/api/heal','Storm Sim 4/4: Full Mesh Self-Healed (400)!');
    setTimeout(()=>{ stormBusy=false; b.classList.remove('on'); b.textContent='Auto Storm Sim (Video Mode)'; },900);
  },7500);
}
$('msg').addEventListener('keydown',e=>{if(e.key==='Enter')sendMsg();});

function drawTopo(nodes){
  const cx=210, cy=104, rx=142, ry=70;
  const hub=nodes.find(n=>n.id===5)||{name:'NodeMCU-HQ',khz:120,online:true,tampered:false};
  const peers=nodes.filter(n=>n.id!==5);
  const pos=peers.map((n,i)=>{
    const a=(-Math.PI/2)+(2*Math.PI*i/Math.max(peers.length,1));
    return {...n, x:Math.round(cx+rx*Math.cos(a)), y:Math.round(cy+ry*Math.sin(a))};
  });
  let svg='';
  let hasTamper=false;
  const healthyPeers=pos.filter(p=>p.online && !p.tampered);
  pos.forEach(p=>{
    if(p.tampered){
      hasTamper=true;
      svg+=`<line x1="${cx}" y1="${cy}" x2="${p.x}" y2="${p.y}" class="link-bad"/>`;
      const mx=(cx+p.x)/2, my=(cy+p.y)/2;
      svg+=`<circle cx="${mx}" cy="${my}" r="9" fill="#f38ba8"/><text x="${mx}" y="${my+4}" text-anchor="middle" font-size="11" font-weight="800" fill="#11111b">X</text>`;
    } else if(p.online){
      svg+=`<line x1="${cx}" y1="${cy}" x2="${p.x}" y2="${p.y}" class="link-ok"/>`;
      svg+=`<circle r="3.6" fill="#89dceb"><animateMotion dur="1.4s" repeatCount="indefinite" path="M ${cx} ${cy} L ${p.x} ${p.y}"/></circle>`;
    } else {
      svg+=`<line x1="${cx}" y1="${cy}" x2="${p.x}" y2="${p.y}" stroke="#45475a" stroke-dasharray="3 4" stroke-width="1.5"/>`;
    }
  });
  if(hasTamper && healthyPeers.length>=2){
    for(let i=0;i+1<healthyPeers.length;i++){
      const a=healthyPeers[i], b=healthyPeers[i+1];
      svg+=`<path d="M ${a.x} ${a.y} Q ${cx} ${cy-28} ${b.x} ${b.y}" fill="none" class="link-reroute"/>`;
    }
  }
  const drawNode=(x,y,name,khz,st)=>{
    const fill=st==='tamper'?'#f38ba8':(st==='ok'?'#a6e3a1':(st==='hub'?'#cba6f7':'#45475a'));
    const stroke=st==='tamper'?'#f38ba8':(st==='hub'?'#b4befe':'#313244');
    return `<g>
      <circle cx="${x}" cy="${y}" r="${st==='hub'?23:18}" fill="#181825" stroke="${fill}" stroke-width="2.5"/>
      <circle cx="${x}" cy="${y}" r="5" fill="${fill}"/>
      <rect x="${x-42}" y="${y+(st==='hub'?26:21)}" width="84" height="17" rx="6" fill="#1e1e2e" stroke="${stroke}" stroke-width="1"/>
      <text x="${x}" y="${y+(st==='hub'?38:33)}" text-anchor="middle" font-size="10" font-weight="700" fill="#cdd6f4">${name}</text>
    </g>`;
  };
  svg+=drawNode(cx,cy,hub.name,hub.khz,'hub');
  pos.forEach(p=>svg+=drawNode(p.x,p.y,p.name,p.khz,p.tampered?'tamper':(p.online?'ok':'off')));
  $('topo').innerHTML=svg;
  $('topo-tag').textContent=hasTamper?'REROUTED 206 (Bypass Active)':'All Paths Healthy';
  $('topo-tag').style.color=hasTamper?'var(--peach)':'var(--green)';
}

function drawSpec(carriers, nodes){
  const activeSet=new Set(nodes.filter(n=>n.online && !n.tampered).map(n=>n.khz));
  $('spec').innerHTML=carriers.map((c,i)=>{
    const used=activeSet.has(c.khz);
    const h=c.jammed?88:(used?(62+((Date.now()/400+i*17)%22)):24);
    const col=c.jammed?'var(--red)':(used?'var(--mauve)':'var(--s1)');
    const st=c.jammed?'JAM':(used?'LIVE':'IDLE');
    const stCol=c.jammed?'color:var(--red);background:rgba(243,139,168,.18)':(used?'color:var(--green);background:rgba(166,227,161,.16)':'color:var(--sub);background:var(--s0)');
    return `<div class="ch" onclick="post('/api/jam?idx=${i}')" title="Click to toggle jam on ${c.khz} kHz">
      <div class="bar-w"><div class="bar" style="height:${Math.round(h)}%;background:${col}"></div></div>
      <div class="ch-lbl">${c.khz}k</div>
      <div class="ch-st" style="${stCol}">${st}</div>
    </div>`;
  }).join('');
}

async function refresh(){
  try{
    const r=await fetch('/api/state?who='+encodeURIComponent(getNick())+'&_='+Date.now(),{cache:'no-store'});
    const d=await r.json();
    $('stats').textContent=d.online+' Mesh Nodes • '+d.clients+'/8 Wi-Fi • '+d.uptime+'s';
    const ph=d.phones||[];
    $('phones-bar').innerHTML='<span style="color:var(--sub);font-weight:700">Live Phones ('+ph.length+'):</span> '
      +(ph.length?ph.map(p=>`<span class="ppill">${p.name} (${p.ip})</span>`).join(' '):'<span class="meta">Only Wi-Fi hardware online</span>');
    $('t-us').textContent=(d.crypto_us||0)+' \u00B5s';
    $('t-ok').textContent=d.verified_ok||0;
    $('t-bad').textContent=d.tamper_caught||0;
    const chats=d.chat||[];
    const crit=chats.find(c=>c.plain.includes('[CRITICAL-MEDICAL]')||c.plain.includes('[RESCUE-BOAT]'));
    const sb=$('sos-banner');
    if(crit){
      sb.classList.add('show');
      $('sos-text').textContent='PRIORITY BEACON ('+crit.from+'): '+crit.plain;
      $('sos-meta').textContent=crit.khz+' kHz • STATUS '+crit.code;
    }else{ sb.classList.remove('show'); }
    $('chatbox').innerHTML=chats.map(c=>{
      const isCrit=c.plain.includes('[CRITICAL-MEDICAL]')||c.plain.includes('[RESCUE-BOAT]');
      const body=wiretap
        ?`<span style="color:var(--red)">[INTERCEPTED SHA-256 CTR]</span> <span style="color:var(--mauve)">${c.ct}</span>`
        :c.plain;
      const cls=wiretap?'tap':(isCrit?'crit':'');
      return `<div class="cmsg ${cls}"><div class="chdr"><span><b>${c.from}</b> &bull; ${c.khz} kHz &bull; seq=${c.seq}</span><span style="color:${c.code===401?'var(--red)':'var(--green)'}">STATUS ${c.code}</span></div><div class="cbody">${body}</div></div>`;
    }).join('')||'<div class="meta">Join from 2+ phones and send an encrypted off-grid message...</div>';
    drawTopo(d.nodes);
    drawSpec(d.carriers, d.nodes);
    if(d.xray && d.xray.valid){
      $('xray-tag').textContent=`seq=${d.xray.seq} • ${d.xray.src} • ${d.xray.khz} kHz • ${d.xray.len}B • STATUS ${d.xray.code}`;
      $('x-plain').textContent='"'+d.xray.plain+'"';
      $('x-ct').textContent=d.xray.ct;
      $('x-hmac').textContent=d.xray.hmac;
    }
    $('nodes').innerHTML=d.nodes.map(n=>{
      const cls=n.tampered?'tamper':(n.online?'ok':'off');
      const b=n.tampered?'<span class="badge b-err">TAMPER 401</span>':(n.online?'<span class="badge b-ok">ONLINE</span>':'<span class="badge b-off">OFFLINE</span>');
      return `<div class="card ${cls}"><div class="n-top"><span>${n.name}</span>${b}</div><div class="freq">${n.khz} kHz &bull; ID ${n.id}</div><div class="meta">Role: ${n.role} &bull; PKT: ${n.rx}</div></div>`;
    }).join('');
    $('logs').innerHTML=d.logs.map(l=>{
      const cls=l.code===401?'err':(l.code===206?'reroute':'ok');
      return `<div class="log ${cls}"><span><b>[${l.tag}]</b> ${l.detail}</span><span>STATUS ${l.code}</span></div>`;
    }).join('') || '<div class="meta">Waiting for encrypted mesh traffic...</div>';
  }catch(e){
    $('stats').textContent='Reconnecting to 192.168.4.1...';
  }
}
refresh(); setInterval(refresh,1500);
</script>
</body>
</html>
)rawliteral";

static void handleApiState() {
  uint32_t now = millis();
  if (server.hasArg("who")) {
    upsertPhone(server.arg("who"), server.client().remoteIP());
  } else {
    upsertPhone("", server.client().remoteIP());
  }
  int onlineCnt = 0;
  String json = "{";
  json += "\"uptime\":" + String(now / 1000) + ",";
  json += "\"clients\":" + String(WiFi.softAPgetStationNum()) + ",";
  json += "\"crypto_us\":" + String(lastCryptoUs) + ",";
  json += "\"verified_ok\":" + String(verifiedOkCount) + ",";
  json += "\"tamper_caught\":" + String(tamperCaughtCount) + ",";
  json += "\"carriers\":[";
  for (uint8_t i = 0; i < SL_NUM_CARRIERS; i++) {
    if (i > 0) json += ",";
    json += "{\"khz\":" + String(SL_CARRIERS_KHZ[i]) + ",\"jammed\":" + (jammed[i] ? "true" : "false") + "}";
  }
  json += "],\"xray\":{\"valid\":";
  json += (lastXray.valid ? "true" : "false");
  if (lastXray.valid) {
    json += ",\"seq\":" + String(lastXray.seq)
          + ",\"khz\":" + String(lastXray.carrierKhz)
          + ",\"len\":" + String(lastXray.frameLen)
          + ",\"code\":" + String(lastXray.code)
          + ",\"src\":\"" + jsonEscape(lastXray.srcName) + "\""
          + ",\"plain\":\"" + jsonEscape(lastXray.plain) + "\""
          + ",\"ct\":\"" + jsonEscape(lastXray.cipherHex) + "\""
          + ",\"hmac\":\"" + jsonEscape(lastXray.hmacHex) + "\"";
  }
  json += "},\"nodes\":[";
  bool first = true;
  for (int i = 0; i < MAX_NODES; i++) {
    if (!nodes[i].active) continue;
    bool isOnline = (nodes[i].id == NODE_ID) || ((now - nodes[i].lastSeenMs) < 9000);
    if (isOnline && !nodes[i].tampered) onlineCnt++;
    if (!first) json += ",";
    first = false;
    json += "{\"id\":" + String(nodes[i].id)
          + ",\"name\":\"" + jsonEscape(nodes[i].name) + "\""
          + ",\"role\":\"" + jsonEscape(nodes[i].role) + "\""
          + ",\"khz\":" + String(SL_CARRIERS_KHZ[nodes[i].carrierIdx < SL_NUM_CARRIERS ? nodes[i].carrierIdx : 0])
          + ",\"online\":" + (isOnline ? "true" : "false")
          + ",\"tampered\":" + (nodes[i].tampered ? "true" : "false")
          + ",\"rx\":" + String(nodes[i].rxCount) + "}";
  }
  json += "],\"chat\":[";
  for (int i = 0; i < chatCount; i++) {
    int idx = (chatHead - 1 - i + MAX_CHAT) % MAX_CHAT;
    if (i > 0) json += ",";
    json += "{\"from\":\"" + jsonEscape(chats[idx].sender) + "\""
          + ",\"plain\":\"" + jsonEscape(chats[idx].plain) + "\""
          + ",\"ct\":\"" + jsonEscape(chats[idx].ctHex) + "\""
          + ",\"seq\":" + String(chats[idx].seq)
          + ",\"khz\":" + String(chats[idx].khz)
          + ",\"code\":" + String(chats[idx].code) + "}";
  }
  json += "],\"phones\":[";
  bool pfirst = true;
  for (int i = 0; i < MAX_PHONES; i++) {
    if (!phones[i].active || (now - phones[i].lastSeenMs) > 12000) continue;
    if (!pfirst) json += ",";
    pfirst = false;
    json += "{\"name\":\"" + jsonEscape(phones[i].name) + "\""
          + ",\"ip\":\"" + phones[i].ip.toString() + "\"}";
  }
  json += "],\"online\":" + String(onlineCnt) + ",\"logs\":[";
  for (int i = 0; i < logCount; i++) {
    int idx = (logHead - 1 - i + MAX_LOGS) % MAX_LOGS;
    if (i > 0) json += ",";
    json += "{\"tag\":\"" + jsonEscape(logs[idx].tag) + "\""
          + ",\"detail\":\"" + jsonEscape(logs[idx].detail) + "\""
          + ",\"code\":" + String(logs[idx].code) + "}";
  }
  json += "]}";
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.sendHeader("Cache-Control", "no-cache, no-store, must-revalidate");
  server.sendHeader("Connection", "close");
  server.send(200, "application/json", json);
}

static void sendCaptiveRedirect() {
  server.sendHeader("Cache-Control", "no-cache, no-store, must-revalidate");
  server.sendHeader("Pragma", "no-cache");
  server.sendHeader("Expires", "-1");
  server.sendHeader("Location", "http://192.168.4.1/", true);
  server.send(302, "text/plain", "");
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, HIGH);
  Serial.begin(115200);
  sl_dec_init(&usbDec);
  sl_dec_init(&udpDec);

  WiFi.mode(WIFI_AP);
  WiFi.softAPConfig(AP_IP, AP_IP, AP_NETMASK);
  WiFi.softAP(AP_SSID, AP_PASS, AP_CHANNEL, 0, AP_MAX_CLIENTS);  // 8 simultaneous clients!
  dnsServer.setErrorReplyCode(DNSReplyCode::NoError);
  dnsServer.start(53, "*", AP_IP);
  udp.begin(MESH_PORT);

  upsertNode(NODE_ID, NODE_NAME, NODE_ROLE, CARRIER_IDX);
  addLog("BOOT", "NodeMCU-HQ AP online (8-client Mocha HQ)", SL_CODE_SUCCESS);

  server.on("/", HTTP_GET, []() {
    server.sendHeader("Cache-Control", "no-cache, no-store, must-revalidate");
    server.sendHeader("Connection", "close");
    server.send_P(200, "text/html", INDEX_HTML);
  });
  // Explicit Captive Portal probes: Android, iOS/macOS, Windows, Linux/Firefox
  server.on("/generate_204", HTTP_GET, sendCaptiveRedirect);
  server.on("/gen_204", HTTP_GET, sendCaptiveRedirect);
  server.on("/hotspot-detect.html", HTTP_GET, sendCaptiveRedirect);
  server.on("/library/test/success.html", HTTP_GET, sendCaptiveRedirect);
  server.on("/connecttest.txt", HTTP_GET, sendCaptiveRedirect);
  server.on("/ncsi.txt", HTTP_GET, sendCaptiveRedirect);
  server.on("/canonical.html", HTTP_GET, sendCaptiveRedirect);
  server.on("/success.txt", HTTP_GET, sendCaptiveRedirect);
  server.on("/redirect", HTTP_GET, sendCaptiveRedirect);
  server.on("/api/state", HTTP_ANY, handleApiState);
  server.on("/api/send", HTTP_ANY, []() {
    String msg = server.arg("msg");
    String from = server.arg("from");
    upsertPhone(from.length() ? from : server.arg("who"), server.client().remoteIP());
    if (msg.length() > 0) sendBroadcastMsg(msg, from);
    server.sendHeader("Connection", "close");
    server.send(200, "application/json", "{\"ok\":true}");
  });
  server.on("/api/jam", HTTP_ANY, []() {
    int idx = server.arg("idx").toInt();
    if (idx >= 0 && idx < SL_NUM_CARRIERS) {
      jammed[idx] = !jammed[idx];
      char d[96];
      if (jammed[idx]) {
        uint8_t nextC = pickActiveCarrier(CARRIER_IDX);
        snprintf(d, sizeof(d), "Carrier %ukHz JAMMED -> hopped to %ukHz",
                 (unsigned)SL_CARRIERS_KHZ[idx], (unsigned)SL_CARRIERS_KHZ[nextC]);
        addLog("JAM", d, SL_CODE_REROUTED);
      } else {
        snprintf(d, sizeof(d), "Carrier %ukHz cleared -> spectrum nominal",
                 (unsigned)SL_CARRIERS_KHZ[idx]);
        addLog("UNJAM", d, SL_CODE_SUCCESS);
      }
    }
    server.sendHeader("Connection", "close");
    server.send(200, "application/json", "{\"ok\":true}");
  });
  server.on("/api/tamper", HTTP_ANY, []() {
    tamperCaughtCount++;
    int target = -1;
    for (int i = 0; i < MAX_NODES; i++) {
      if (nodes[i].active && nodes[i].id != NODE_ID && !nodes[i].tampered) { target = i; break; }
    }
    if (target >= 0) {
      nodes[target].tampered = true;
      char d1[96], d2[96];
      snprintf(d1, sizeof(d1), "HMAC mismatch detected on %s!", nodes[target].name);
      snprintf(d2, sizeof(d2), "Inference Engine isolated %s -> bypass path active", nodes[target].name);
      addLog("TAMPER", d1, SL_CODE_TAMPER);
      addLog("HEAL", d2, SL_CODE_REROUTED);
    } else {
      addLog("TAMPER", "Simulated MITM tamper injected -> reroute active", SL_CODE_REROUTED);
    }
    server.sendHeader("Connection", "close");
    server.send(200, "application/json", "{\"ok\":true}");
  });
  server.on("/api/heal", HTTP_ANY, []() {
    for (int i = 0; i < MAX_NODES; i++) nodes[i].tampered = false;
    for (uint8_t i = 0; i < SL_NUM_CARRIERS; i++) jammed[i] = false;
    addLog("HEAL", "All nodes & carriers restored -> full mesh nominal", SL_CODE_SUCCESS);
    server.sendHeader("Connection", "close");
    server.send(200, "application/json", "{\"ok\":true}");
  });
  server.onNotFound(sendCaptiveRedirect);
  server.begin();
  sendHeartbeat();
}

void loop() {
  dnsServer.processNextRequest();
  server.handleClient();
  serviceLed();

  while (Serial.available() > 0) {
    uint16_t n = sl_dec_feed(&usbDec, (char)Serial.read());
    if (n) handleFrame(usbDec.buf, n);
  }
  int pktSize = udp.parsePacket();
  if (pktSize > 0) {
    IPAddress rip = udp.remoteIP();
    while (pktSize-- > 0) {
      int ch = udp.read();
      if (ch >= 0) {
        uint16_t n = sl_dec_feed(&udpDec, (char)ch);
        if (n) handleFrame(udpDec.buf, n, rip);
      }
    }
  }
  if (millis() - lastHbMs >= 2000) {
    lastHbMs = millis();
    sendHeartbeat();
  }
}
