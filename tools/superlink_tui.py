#!/usr/bin/env python3
"""
tools/superlink_tui.py — SMART-LINK Zero-Wi-Fi Air-Gapped & Mesh Messenger TUI
===============================================================================
Pure Python 3 stdlib (curses + subprocess) terminal messenger wrapping the
compiled C++17 `engine/build/smartlink` binary.

Features:
  - `--airgap` Zero-Wi-Fi Airplane Mode: pure Acoustic/FM FSK audio TX+RX
    between Laptop and Raspberry Pi (no Wi-Fi, no Bluetooth, no router).
  - Live 3-pane layout: Nodes & 6-Carrier Spectrum | Encrypted Chat Feed |
    Live Crypto X-Ray Wire Inspector (SHA-256 CTR + 128-bit HMAC-SHA256).
  - Verified `400` / Tamper `401` / O(1) Failover badges & slash commands.
  - `--self-test` automated verification mode (non-interactive).
"""

import argparse
import curses
import datetime
import os
import queue
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

CARRIERS = [75, 84, 95, 108, 120, 135]

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
RX_OK_RE = re.compile(
    r"\[RX ([^\]]+)\]\s+from=(\S+)\s+seq=(\d+)\s+\|\s+hops=\[(.*?)\]\s+\|\s+msg=\"(.*)\"\s+\|\s+STATUS:\s+SUCCESS\s+(\d+)"
)
RX_BAD_RE = re.compile(
    r"\[RX ([^\]]+)\]\s+from=(\S+)\s+seq=(\d+)\s+\|\s+HMAC CHAIN TAMPERED!\s+\|\s+STATUS:\s+ERROR\s+(\d+)"
)
AIRGAP_TX_RE = re.compile(
    r"\[(AIRGAP-TX|LOCAL-LOOPBACK)\]\s+seq=(\d+)\s+\|\s+carrier=(\d+)kHz.*?\|\s+msg=\"(.*)\"\s+\|\s+HMAC=(\w+)\s+\|\s+STATUS:\s+SUCCESS\s+(\d+)"
)
MESH_ON_RE = re.compile(r"\[MESH\]\s+Node\s+(\S+)\s+\(ID=(\d+),\s+role=(\S+)\)\s+ONLINE\s+via\s+(\S+)")
MESH_OFF_RE = re.compile(r"\[HEARTBEAT LOST\]\s+(\S+)\s+\(ID=(\d+)\)")
XRAY_RE = re.compile(
    r"\[XRAY\]\s+seq=(\d+)\s+carrier=(\S+)\s+len=(\d+)\s+ct=([0-9a-fA-F]*)\s+hmac=([0-9a-fA-F]+)\s+code=(\d+)"
)
JAM_RE = re.compile(r"\[SPECTRUM\]\s+Jammed\s+(\d+)kHz")
UNJAM_RE = re.compile(r"\[SPECTRUM\]\s+Unjammed\s+(\d+)kHz")


def find_engine_binary() -> Path:
    root = Path(__file__).resolve().parent.parent
    candidates = [
        root / "engine" / "build" / "smartlink",
        root / "engine" / "build" / "smartlink.exe",
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(
        f"SMART-LINK C++17 binary not found. Run `./smartlink.sh build` in {root} first."
    )


def group_hex(h: str, limit: int = 32) -> str:
    h = h[:limit].upper()
    return " ".join(h[i : i + 4] for i in range(0, len(h), 4))


class MeshState:
    def __init__(self, my_id: int, my_name: str, airgap: bool):
        self.lock = threading.Lock()
        self.my_id = my_id
        self.my_name = my_name
        self.airgap = airgap
        self.fm_tx = True
        self.active_carrier = 75
        self.jammed = set()
        self.nodes = {
            my_id: {"name": my_name, "role": "hq", "online": True, "via": "airgap-fm" if airgap else "local"}
        }
        self.messages = []  # list of dicts: {ts, badge, kind, sender, text, code, meta}
        self.xray = {
            "valid": False,
            "seq": 0,
            "carrier": "75kHz",
            "len": 0,
            "ct": "--",
            "hmac": "--",
            "code": 400,
        }
        self.stats = {"tx": 0, "rx": 0, "verified": 0, "tamper": 0}
        self.add_system(
            "AIR-GAPPED MODE ACTIVE — Zero Wi-Fi! Audio/FM FSK TX+RX armed."
            if airgap
            else "SMART-LINK Mesh HQ started — UDP + USB Serial + FM FSK armed.",
            "info",
        )

    def _now(self) -> str:
        return datetime.datetime.now().strftime("%H:%M:%S")

    def add_system(self, text: str, kind: str = "info", badge: str = "SYS", code: int = 0):
        with self.lock:
            self.messages.append(
                {
                    "ts": self._now(),
                    "badge": badge,
                    "kind": kind,
                    "sender": "",
                    "text": text,
                    "code": code,
                    "meta": "",
                }
            )
            if len(self.messages) > 200:
                self.messages = self.messages[-200:]

    def ingest_line(self, raw_line: str):
        line = ANSI_RE.sub("", raw_line).strip()
        if not line:
            return
        # Strip interactive prompt prefix if glued to stdout
        while line.startswith("smartlink-hq>"):
            line = line[len("smartlink-hq>") :].strip()
        if not line:
            return
        # Strip leading [HH:MM:SS] from C++ sl::logf
        line = re.sub(r"^\[\d{2}:\d{2}:\d{2}\]\s*", "", line)

        m = XRAY_RE.search(line)
        if m:
            with self.lock:
                self.xray = {
                    "valid": True,
                    "seq": int(m.group(1)),
                    "carrier": m.group(2),
                    "len": int(m.group(3)),
                    "ct": group_hex(m.group(4), 32) or "(empty)",
                    "hmac": group_hex(m.group(5), 32),
                    "code": int(m.group(6)),
                }
                c_digits = re.sub(r"\D", "", m.group(2))
                if c_digits:
                    self.active_carrier = int(c_digits)
            return

        m = RX_OK_RE.search(line)
        if m:
            via, sender, seq, hops, msg, code = m.groups()
            with self.lock:
                self.stats["rx"] += 1
                self.stats["verified"] += 1
                self.messages.append(
                    {
                        "ts": self._now(),
                        "badge": f"RX {via.upper()}",
                        "kind": "rx",
                        "sender": sender,
                        "text": msg,
                        "code": int(code),
                        "meta": f"seq={seq} hops={hops}",
                    }
                )
            return

        m = RX_BAD_RE.search(line)
        if m:
            via, sender, seq, code = m.groups()
            with self.lock:
                self.stats["rx"] += 1
                self.stats["tamper"] += 1
                self.messages.append(
                    {
                        "ts": self._now(),
                        "badge": f"TAMPER {via.upper()}",
                        "kind": "tamper",
                        "sender": sender,
                        "text": "HMAC-SHA256 CHAIN VERIFICATION FAILED — PACKET QUARANTINED!",
                        "code": int(code),
                        "meta": f"seq={seq}",
                    }
                )
            return

        m = AIRGAP_TX_RE.search(line)
        if m:
            tag, seq, khz, msg, hmac_st, code = m.groups()
            with self.lock:
                self.active_carrier = int(khz)
                self.stats["tx"] += 1
                self.stats["verified"] += 1
                self.messages.append(
                    {
                        "ts": self._now(),
                        "badge": "FM-AIRGAP" if self.airgap else "TX-LOCAL",
                        "kind": "tx",
                        "sender": self.my_name,
                        "text": msg,
                        "code": int(code),
                        "meta": f"seq={seq} {khz}kHz HMAC={hmac_st}",
                    }
                )
            return

        if "[TAMPER-TEST]" in line:
            with self.lock:
                self.stats["tamper"] += 1
                self.messages.append(
                    {
                        "ts": self._now(),
                        "badge": "MITM-TEST",
                        "kind": "tamper",
                        "sender": "ATTACKER",
                        "text": line.replace("[TAMPER-TEST]", "").strip(),
                        "code": 401,
                        "meta": "1-byte ciphertext flip caught by HMAC-SHA256",
                    }
                )
            return

        m = MESH_ON_RE.search(line)
        if m:
            name, nid, role, via = m.groups()
            with self.lock:
                self.nodes[int(nid)] = {"name": name, "role": role, "online": True, "via": via}
            self.add_system(f"Node {name} (ID={nid}, {role}) ONLINE via {via}", "ok", "MESH", 400)
            return

        m = MESH_OFF_RE.search(line)
        if m:
            name, nid = m.groups()
            with self.lock:
                if int(nid) in self.nodes:
                    self.nodes[int(nid)]["online"] = False
            self.add_system(f"Node {name} (ID={nid}) LOST — Inference Engine rerouting!", "warn", "FAILOVER", 206)
            return

        m = JAM_RE.search(line)
        if m:
            khz = int(m.group(1))
            with self.lock:
                self.jammed.add(khz)
                for c in CARRIERS:
                    if c not in self.jammed:
                        self.active_carrier = c
                        break
            self.add_system(f"Carrier {khz} kHz JAMMED -> DSATUR hopped to {self.active_carrier} kHz", "warn", "JAM", 206)
            return

        m = UNJAM_RE.search(line)
        if m:
            khz = int(m.group(1))
            with self.lock:
                self.jammed.discard(khz)
            self.add_system(f"Carrier {khz} kHz UNJAMMED -> spectrum nominal", "ok", "SPECTRUM", 400)
            return

        if line.startswith("[TX]"):
            with self.lock:
                self.stats["tx"] += 1
            self.add_system(line, "tx", "TX", 400)
            return

        if line.startswith("[ACK]") or line.startswith("[FAILOVER") or line.startswith("[INFERENCE]") or line.startswith("[HEAL]") or line.startswith("[FEC-DEMO]"):
            kind = "warn" if ("FAILOVER" in line or "INFERENCE" in line) else "ok"
            code = 206 if kind == "warn" else 400
            badge = "FEC-EQ18" if "[FEC-DEMO]" in line else "ENGINE"
            self.add_system(line, kind, badge, code)
            return

        if line.startswith("[AIR-GAP]") or line.startswith("[USB-SERIAL]") or line.startswith("[WARN]"):
            self.add_system(line, "warn" if "[WARN]" in line else "info", "LINK", 0)
            return

        # Show concise status/other lines if relevant
        if line.startswith("Active Links") or line.startswith("  [") or line.startswith("  "):
            self.add_system(line, "info", "STATUS", 0)


class EngineBridge:
    def __init__(self, args, state: MeshState):
        self.args = args
        self.state = state
        self.proc = None
        self.reader_thread = None

    def start(self):
        binary = find_engine_binary()
        cmd = [
            str(binary),
            "--no-color",
            "--id",
            str(self.args.id),
            "--name",
            self.args.name,
            "--role",
            "hq",
        ]
        if self.args.airgap:
            cmd.append("--airgap")
        else:
            if self.args.fm_rx:
                cmd.append("--fm-rx")
            for p in self.args.peer or ["192.168.4.1", "192.168.4.255"]:
                cmd.extend(["--peer", p])
        if self.args.no_fm_tx:
            cmd.append("--no-fm-tx")
        for s in self.args.serial:
            cmd.extend(["--serial", s])

        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        self.reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self.reader_thread.start()

    def _read_loop(self):
        assert self.proc and self.proc.stdout
        for line in self.proc.stdout:
            self.state.ingest_line(line)

    def send_cmd(self, line: str):
        if self.proc and self.proc.stdin and self.proc.poll() is None:
            try:
                self.proc.stdin.write(line + "\n")
                self.proc.stdin.flush()
            except BrokenPipeError:
                pass

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.send_cmd("quit")
                self.proc.wait(timeout=1.5)
            except Exception:
                self.proc.terminate()


def handle_user_input(raw: str, bridge: EngineBridge, state: MeshState) -> bool:
    """Returns False if user requested quit."""
    cmd = raw.strip()
    if not cmd:
        return True
    if cmd in ("/quit", "/exit", "quit", "exit"):
        return False
    if cmd == "/clear":
        with state.lock:
            state.messages.clear()
        return True
    if cmd == "/sos":
        bridge.send_cmd("SOS FLOOD SECTOR 4 — NEED MEDICAL BOAT IMMEDIATELY")
        return True
    if cmd == "/tamper" or cmd.startswith("/tamper "):
        rest = cmd[7:].strip()
        bridge.send_cmd(f"tamper {rest}" if rest else "tamper")
        return True
    if cmd == "/fec" or cmd.startswith("/fec "):
        rest = cmd[4:].strip()
        bridge.send_cmd(f"fec {rest}" if rest else "fec 12")
        return True
    if cmd.startswith("/jam "):
        bridge.send_cmd("jam " + cmd[5:].strip())
        return True
    if cmd.startswith("/unjam "):
        bridge.send_cmd("unjam " + cmd[7:].strip())
        return True
    if cmd.startswith("/unplug "):
        bridge.send_cmd("unplug " + cmd[8:].strip())
        return True
    if cmd.startswith("/plug "):
        bridge.send_cmd("plug " + cmd[6:].strip())
        return True
    if cmd.startswith("/cut "):
        bridge.send_cmd("cut " + cmd[5:].strip())
        return True
    if cmd.startswith("/heal "):
        bridge.send_cmd("heal " + cmd[6:].strip())
        return True
    if cmd == "/status":
        bridge.send_cmd("status")
        return True
    if cmd in ("/fm on", "/fm off"):
        bridge.send_cmd(cmd[1:])
        with state.lock:
            state.fm_tx = cmd.endswith("on")
        state.add_system(f"FM audio TX toggled {'ON' if state.fm_tx else 'OFF'}", "info", "FM")
        return True
    if cmd == "/help":
        state.add_system(
            "Commands: /sos | /tamper | /jam <khz> | /unjam <khz> | /cut <a> <b> | /heal <a> <b> | /status | /fm on|off | /clear | /quit",
            "info",
            "HELP",
        )
        return True
    # Normal encrypted chat message
    bridge.send_cmd(cmd)
    return True


def safe_addnstr(win, y: int, x: int, s: str, n: int, attr: int = 0):
    if n <= 0 or y < 0 or x < 0:
        return
    try:
        win.addnstr(y, x, s, n, attr)
    except curses.error:
        pass


def draw_tui(stdscr, bridge: EngineBridge, state: MeshState):
    curses.curs_set(1)
    stdscr.nodelay(True)
    stdscr.timeout(120)
    curses.start_color()
    curses.use_default_colors()

    curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_MAGENTA)   # Header bar
    curses.init_pair(2, curses.COLOR_GREEN, -1)                    # VERIFIED 400 / Online
    curses.init_pair(3, curses.COLOR_RED, -1)                      # TAMPER 401 / Jammed
    curses.init_pair(4, curses.COLOR_YELLOW, -1)                   # Failover / Warn
    curses.init_pair(5, curses.COLOR_CYAN, -1)                     # TX / FM Carrier
    curses.init_pair(6, curses.COLOR_MAGENTA, -1)                  # Mauve / Crypto
    curses.init_pair(7, curses.COLOR_WHITE, -1)                    # Normal text

    buf = ""
    history = []
    hist_idx = -1

    while True:
        h, w = stdscr.getmaxyx()
        stdscr.erase()

        with state.lock:
            nodes_snap = dict(state.nodes)
            jammed_snap = set(state.jammed)
            active_c = state.active_carrier
            msgs_snap = list(state.messages)
            xray_snap = dict(state.xray)
            stats_snap = dict(state.stats)
            airgap = state.airgap

        # 1. Top Header Bar
        mode_str = "AIR-GAP FM/ACOUSTIC (ZERO WI-FI)" if airgap else "LIVE MESH (UDP + USB + FM)"
        hdr = f" SMART-LINK TUI  |  {state.my_name} (ID={state.my_id})  |  {mode_str}  |  TX:{stats_snap['tx']} RX:{stats_snap['rx']} OK:{stats_snap['verified']} TAMPER:{stats_snap['tamper']} "
        safe_addnstr(stdscr, 0, 0, hdr.ljust(w), w, curses.color_pair(1) | curses.A_BOLD)

        if h < 12 or w < 52:
            safe_addnstr(stdscr, 2, 2, "Terminal too small (min 52x12). Resize window.", w - 4, curses.color_pair(4))
        else:
            side_w = min(30, max(22, w // 4))
            main_x = side_w + 1
            main_w = w - main_x - 1
            xray_y = h - 4
            input_y = h - 1
            body_h = xray_y - 1

            # Vertical divider
            for row in range(1, xray_y):
                safe_addnstr(stdscr, row, side_w, "│", 1, curses.color_pair(6))

            # Left Sidebar: Nodes
            r = 1
            safe_addnstr(stdscr, r, 1, "LIVE MESH NODES", side_w - 2, curses.color_pair(6) | curses.A_BOLD)
            r += 1
            for nid, nd in sorted(nodes_snap.items()):
                if r >= xray_y - 10:
                    break
                dot = "●" if nd["online"] else "○"
                col = curses.color_pair(2) if nd["online"] else curses.color_pair(3)
                line = f"{dot} {nd['name'][:12]} (ID:{nid})"
                safe_addnstr(stdscr, r, 1, line, side_w - 2, col)
                r += 1

            # Left Sidebar: 6-Carrier Spectrum
            r += 1
            if r < xray_y - 7:
                safe_addnstr(stdscr, r, 1, "FM CARRIER SPECTRUM", side_w - 2, curses.color_pair(6) | curses.A_BOLD)
                r += 1
                for khz in CARRIERS:
                    if r >= xray_y - 3:
                        break
                    if khz in jammed_snap:
                        lbl = f"  {khz:>3} kHz  [JAMMED]"
                        col = curses.color_pair(3) | curses.A_BOLD
                    elif khz == active_c:
                        lbl = f"▶ {khz:>3} kHz  [ACTIVE]"
                        col = curses.color_pair(2) | curses.A_BOLD
                    else:
                        lbl = f"  {khz:>3} kHz  [READY ]"
                        col = curses.color_pair(7)
                    safe_addnstr(stdscr, r, 1, lbl, side_w - 2, col)
                    r += 1

            # Left Sidebar: Quick Commands
            r += 1
            cmds_help = ["/sos  /tamper  /fec", "/jam 75  /unjam 75", "/status  /quit"]
            if r < xray_y - 1:
                safe_addnstr(stdscr, r, 1, "QUICK COMMANDS", side_w - 2, curses.color_pair(5) | curses.A_BOLD)
                r += 1
                for ch in cmds_help:
                    if r >= xray_y:
                        break
                    safe_addnstr(stdscr, r, 1, ch, side_w - 2, curses.color_pair(7))
                    r += 1

            # Main Chat Pane
            safe_addnstr(
                stdscr,
                1,
                main_x + 1,
                "ENCRYPTED CHAT & VERIFICATION STREAM (SHA-256 CTR + 128-bit HMAC)",
                main_w - 2,
                curses.color_pair(5) | curses.A_BOLD,
            )

            # Render recent messages bottom-aligned
            max_lines = body_h - 1
            visible = msgs_snap[-max_lines:]
            cy = 2
            for m in visible:
                if cy >= xray_y:
                    break
                kind = m["kind"]
                if kind == "tamper":
                    attr = curses.color_pair(3) | curses.A_BOLD
                    st = " [TAMPER 401]"
                elif kind == "rx":
                    attr = curses.color_pair(2)
                    st = " [VERIFIED 400]"
                elif kind == "tx":
                    attr = curses.color_pair(5)
                    st = " [VERIFIED 400]"
                elif kind == "warn":
                    attr = curses.color_pair(4)
                    st = f" [STATUS {m['code']}]" if m["code"] else ""
                elif kind == "ok":
                    attr = curses.color_pair(2)
                    st = ""
                else:
                    attr = curses.color_pair(7)
                    st = ""

                who = f"{m['sender']}: " if m["sender"] else ""
                line = f"{m['ts']} [{m['badge']}] {who}{m['text']}{st}"
                safe_addnstr(stdscr, cy, main_x + 1, line, main_w - 1, attr)
                cy += 1

            # Crypto X-Ray Strip
            safe_addnstr(stdscr, xray_y, 0, "─" * w, w, curses.color_pair(6))
            if xray_snap["valid"]:
                x_hdr = (
                    f" CRYPTO X-RAY | seq={xray_snap['seq']} | carrier={xray_snap['carrier']} "
                    f"| frame={xray_snap['len']}B | STATUS {xray_snap['code']}"
                )
                x_col = curses.color_pair(3) if xray_snap["code"] == 401 else curses.color_pair(2)
                safe_addnstr(stdscr, xray_y + 1, 0, x_hdr, w - 1, x_col | curses.A_BOLD)
                x_hex = f" CT(SHA256-CTR): {xray_snap['ct']}   |   HMAC(128b): {xray_snap['hmac']}"
                safe_addnstr(stdscr, xray_y + 2, 0, x_hex, w - 1, curses.color_pair(6))
            else:
                safe_addnstr(
                    stdscr,
                    xray_y + 1,
                    0,
                    " CRYPTO X-RAY | Type any message or /sos to inspect live SHA-256 CTR ciphertext + HMAC-SHA256 tag",
                    w - 1,
                    curses.color_pair(7),
                )
                safe_addnstr(stdscr, xray_y + 2, 0, " Tip: Run `/tamper` to simulate a 1-byte MITM attack and trigger TAMPER 401", w - 1, curses.color_pair(4))

            # Bottom Input Bar
            prompt = " AIRGAP MSG > " if airgap else " MESH MSG > "
            safe_addnstr(stdscr, input_y, 0, prompt, len(prompt), curses.color_pair(5) | curses.A_BOLD)
            max_in = max(1, w - len(prompt) - 1)
            shown = buf[-max_in:]
            safe_addnstr(stdscr, input_y, len(prompt), shown, max_in, curses.color_pair(7))
            try:
                stdscr.move(input_y, len(prompt) + len(shown))
            except curses.error:
                pass

        stdscr.refresh()

        ch = stdscr.getch()
        if ch == -1:
            continue
        if ch in (3, 4):  # Ctrl+C / Ctrl+D
            break
        elif ch in (10, 13, curses.KEY_ENTER):
            line = buf
            buf = ""
            hist_idx = -1
            if line.strip():
                history.append(line)
                if not handle_user_input(line, bridge, state):
                    break
        elif ch in (curses.KEY_BACKSPACE, 127, 8):
            buf = buf[:-1]
        elif ch == curses.KEY_UP:
            if history:
                hist_idx = len(history) - 1 if hist_idx < 0 else max(0, hist_idx - 1)
                buf = history[hist_idx]
        elif ch == curses.KEY_DOWN:
            if history and hist_idx >= 0:
                hist_idx += 1
                if hist_idx >= len(history):
                    hist_idx = -1
                    buf = ""
                else:
                    buf = history[hist_idx]
        elif 32 <= ch <= 126:
            if len(buf) < 120:
                buf += chr(ch)


def run_self_test(args) -> int:
    print("=== SMART-LINK Air-Gapped Messenger TUI Self-Test ===")
    args.airgap = True
    args.no_fm_tx = True  # silent self-test (no audio hardware needed in CI/sandbox)
    state = MeshState(args.id, args.name, airgap=True)
    bridge = EngineBridge(args, state)
    bridge.start()
    try:
        time.sleep(0.35)
        handle_user_input("/sos", bridge, state)
        time.sleep(0.25)
        handle_user_input("/jam 75", bridge, state)
        time.sleep(0.25)
        handle_user_input("FLOOD SHELTER OPEN AT ADYAR", bridge, state)
        time.sleep(0.25)
        handle_user_input("/tamper", bridge, state)
        time.sleep(0.25)
        handle_user_input("/fec 12", bridge, state)
        time.sleep(0.35)
    finally:
        bridge.stop()

    with state.lock:
        print(f"  TX count: {state.stats['tx']} | Verified 400: {state.stats['verified']} | Tamper 401 caught: {state.stats['tamper']}")
        print(f"  Active carrier after jamming 75 kHz: {state.active_carrier} kHz (jammed={sorted(state.jammed)})")
        print(f"  Last X-Ray: seq={state.xray['seq']} len={state.xray['len']}B ct={state.xray['ct'][:24]}... hmac={state.xray['hmac'][:24]}... code={state.xray['code']}")
        ok = (
            state.stats["tx"] >= 2
            and state.stats["verified"] >= 2
            and state.stats["tamper"] >= 1
            and 75 in state.jammed
            and state.active_carrier == 84
            and state.xray["valid"]
            and any("[FEC-DEMO]" in m["text"] and "healed 12/12" in m["text"] for m in state.messages)
        )
    if not ok:
        print("[FAIL] TUI self-test assertions failed!")
        return 1
    print("TUI SELF-TEST PASSED -> STATUS: SUCCESS 400")
    return 0


def main():
    ap = argparse.ArgumentParser(description="SMART-LINK Zero-Wi-Fi Air-Gapped & Mesh Messenger TUI")
    ap.add_argument("--airgap", action="store_true", help="Zero-Wi-Fi Airplane Mode (Acoustic/FM FSK TX+RX only)")
    ap.add_argument("--id", type=int, default=4, help="Node ID (default: 4 for Laptop HQ, use 2 for RPi)")
    ap.add_argument("--name", default="HP-ProBook", help="Node display name")
    ap.add_argument("--serial", action="append", default=[], help="USB serial device(s) to bridge")
    ap.add_argument("--peer", action="append", default=[], help="UDP peer IP(s) in mesh mode")
    ap.add_argument("--fm-rx", action="store_true", help="Enable live FM audio RX in mesh mode")
    ap.add_argument("--no-fm-tx", action="store_true", help="Disable FM audio TX")
    ap.add_argument("--self-test", action="store_true", help="Run automated non-interactive TUI test")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(run_self_test(args))

    state = MeshState(args.id, args.name, airgap=args.airgap)
    bridge = EngineBridge(args, state)
    bridge.start()
    try:
        curses.wrapper(draw_tui, bridge, state)
    finally:
        bridge.stop()


if __name__ == "__main__":
    main()
