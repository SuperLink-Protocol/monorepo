#!/usr/bin/env python3
"""
research/build_poster.py
Generates a razor-sharp, 100% vector print-ready A3/A2/A4 landscape exhibition poster
for SUPERLINK (24th RSBVP 2027 — Mathematical Modelling & Computational Thinking).
Uses exact empirical data from cluster_lab_results.json and the real Wi-Fi QR SVG
from Stall-QR-Cards.html.
"""

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "cluster_lab_results.json").read_text())


def extract_wifi_qr_svg() -> str:
    qr_html = (ROOT / "Stall-QR-Cards.html").read_text(encoding="utf-8")
    m = re.search(r"(<svg[^>]*viewBox=\"0 0 33 33\"[\s\S]*?</svg>)", qr_html)
    if not m:
        return ""
    rects = [(int(x), int(y)) for x, y in re.findall(r'<rect x="(\d+)" y="(\d+)" width="1" height="1"', m.group(1))]
    by_row = {}
    for x, y in rects:
        by_row.setdefault(y, []).append(x)
    segs = []
    for y in sorted(by_row):
        xs = sorted(by_row[y])
        i = 0
        while i < len(xs):
            start = xs[i]
            end = start + 1
            while i + 1 < len(xs) and xs[i + 1] == end:
                i += 1
                end += 1
            segs.append(f"M{start+2} {y+2}h{end-start}v1h-{end-start}z")
            i += 1
    return (
        '<svg viewBox="0 0 33 33" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges">'
        '<rect width="33" height="33" fill="#ffffff"/>'
        f'<path d="{"".join(segs)}" fill="#000000"/>'
        '</svg>'
    )


def svg_hadwiger_nelson() -> str:
    """Crisp 7-colour Eisenstein hexagonal plane (q + 3r) mod 7 with unit rod d=1."""
    # Distinct print-safe + screen-safe palette (7 harmonious colours)
    palette = [
        "#059669",  # 0 Emerald (75 kHz)
        "#0284c7",  # 1 Sky (84 kHz)
        "#7c3aed",  # 2 Violet (95 kHz)
        "#d97706",  # 3 Amber (108 kHz)
        "#db2777",  # 4 Rose (120 kHz)
        "#0d9488",  # 5 Teal (135 kHz)
        "#475569",  # 6 Slate (7th plane bound)
    ]
    r = 16.5
    cx0, cy0 = 160.0, 92.0
    hexes = []
    centers = {}
    for q in range(-4, 5):
        for s in range(-3, 4):
            x = cx0 + r * math.sqrt(3) * (q + s / 2.0)
            y = cy0 + r * 1.5 * s
            if x < 18 or x > 302 or y < 16 or y > 168:
                continue
            cid = (q + 3 * s) % 7
            pts = []
            for i in range(6):
                ang = math.radians(60 * i - 30)
                pts.append(f"{x + (r - 1.1) * math.cos(ang):.1f},{y + (r - 1.1) * math.sin(ang):.1f}")
            centers[(q, s)] = (x, y, cid)
            fill = palette[cid]
            hexes.append(
                f'<polygon points="{" ".join(pts)}" fill="{fill}" fill-opacity="0.22" '
                f'stroke="{fill}" stroke-width="1.35"/>'
            )
            hexes.append(
                f'<text x="{x:.1f}" y="{y+3.5:.1f}" text-anchor="middle" font-size="9" '
                f'font-weight="800" fill="{fill}">{cid + 1}</text>'
            )

    # Unit-distance rod d = 1 connecting two different colours
    p1 = centers.get((-1, 0), (131.4, 92.0, 6))
    p2 = centers.get((1, 0), (188.6, 92.0, 1))
    rod = (
        f'<line x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" '
        f'class="ink-stroke" stroke-width="2.6" stroke-linecap="round"/>'
        f'<circle cx="{p1[0]:.1f}" cy="{p1[1]:.1f}" r="4.2" class="ink-fill"/>'
        f'<circle cx="{p2[0]:.1f}" cy="{p2[1]:.1f}" r="4.2" class="ink-fill"/>'
        f'<rect x="{(p1[0]+p2[0])/2 - 22:.1f}" y="{p1[1]-22:.1f}" width="44" height="15" rx="4" class="pill-bg"/>'
        f'<text x="{(p1[0]+p2[0])/2:.1f}" y="{p1[1]-11.5:.1f}" text-anchor="middle" font-size="9" '
        f'font-weight="800" class="pill-txt">d = 1</text>'
    )

    return f"""<svg viewBox="0 0 320 184" class="fig-svg" aria-label="Hadwiger-Nelson 7-colour hexagonal tiling">
      <rect x="0.5" y="0.5" width="319" height="183" rx="8" class="fig-bg"/>
      {''.join(hexes)}
      {rod}
      <rect x="8" y="8" width="134" height="18" rx="4" class="tag-bg"/>
      <text x="14" y="20" font-size="8.5" font-weight="800" class="ink-txt">Eisenstein: (q + 3r) mod 7</text>
      <rect x="196" y="158" width="116" height="18" rx="4" class="tag-bg"/>
      <text x="254" y="170" text-anchor="middle" font-size="8.5" font-weight="800" fill="#059669">Zero Co-Channel Clash</text>
    </svg>"""


def svg_failover_mesh() -> str:
    """Backbone spanning tree + crimson CUT link + emerald O(1) bypass[e] chord."""
    nodes = {
        "HQ": (56, 78, "HQ"),
        "A": (132, 34, "ESP1"),
        "B": (146, 126, "ESP2"),
        "C": (236, 42, "ESP3"),
        "D": (256, 122, "UNO"),
    }
    return f"""<svg viewBox="0 0 320 166" class="fig-svg" aria-label="O(1) Pre-Computed Bypass Failover">
      <rect x="0.5" y="0.5" width="319" height="165" rx="8" class="fig-bg"/>
      <!-- Surviving tree edges -->
      <line x1="56" y1="78" x2="132" y2="34" class="ink-stroke" stroke-width="2.4"/>
      <line x1="56" y1="78" x2="146" y2="126" class="ink-stroke" stroke-width="2.4"/>
      <line x1="146" y1="126" x2="256" y2="122" class="ink-stroke" stroke-width="2.4"/>
      <!-- CUT primary edge A -> C -->
      <line x1="132" y1="34" x2="236" y2="42" stroke="#dc2626" stroke-width="2.2" stroke-dasharray="5 4"/>
      <circle cx="184" cy="38" r="9.5" fill="#dc2626"/>
      <path d="M180 34 L188 42 M188 34 L180 42" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round"/>
      <text x="184" y="21" text-anchor="middle" font-size="8.5" font-weight="800" fill="#dc2626">CUT BRIDGE e</text>
      <!-- Pre-computed O(1) bypass chord D -> C (active emerald!) -->
      <path d="M256 122 Q278 82 236 42" fill="none" stroke="#059669" stroke-width="3.2" stroke-dasharray="6 3"/>
      <rect x="192" y="76" width="118" height="22" rx="5" fill="#059669"/>
      <text x="251" y="90" text-anchor="middle" font-size="8.8" font-weight="800" fill="#ffffff">bypass[e] · 0.54 µs</text>
      <!-- Secondary backup chord -->
      <line x1="132" y1="34" x2="146" y2="126" stroke="#059669" stroke-opacity="0.45" stroke-width="1.8" stroke-dasharray="4 3"/>
      <!-- Nodes -->
      {''.join(
        f'<circle cx="{x}" cy="{y}" r="16" class="node-bg" stroke="{ "#059669" if k in ("HQ","C","D") else "#334155" }" stroke-width="2.2"/>'
        f'<text x="{x}" y="{y+3.5}" text-anchor="middle" font-size="8.5" font-weight="900" class="ink-txt">{lbl}</text>'
        for k, (x, y, lbl) in nodes.items()
      )}
      <text x="12" y="156" font-size="8.2" font-weight="700" class="muted-txt">Solid: Tree T &nbsp;·&nbsp; Dashed Green: Submodular Backup S (≥ 63.2% opt)</text>
    </svg>"""


def svg_celf_scaling() -> str:
    """Real empirical log-log chart from cluster_lab_results.json."""
    w, h = 320, 154
    pad_l, pad_r, pad_t, pad_b = 42, 14, 18, 28
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    pts = [r for r in DATA["scaling"] if r["n"] >= 10]
    lx0, lx1 = math.log10(10), math.log10(5000)
    ly0, ly1 = math.log10(0.05), math.log10(2000)

    def sx(n): return pad_l + (math.log10(n) - lx0) / (lx1 - lx0) * pw
    def sy(ms): return pad_t + ph - (math.log10(max(0.05, ms)) - ly0) / (ly1 - ly0) * ph

    p_naive = " ".join(f"{sx(r['n']):.1f},{sy(r['naive_ms']):.1f}" for r in pts)
    p_celf = " ".join(f"{sx(r['n']):.1f},{sy(r['celf_dsu_ms']):.1f}" for r in pts)

    grid = []
    for yv in (0.1, 1, 10, 100, 1000):
        yy = sy(yv)
        grid.append(f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{w-pad_r}" y2="{yy:.1f}" class="grid-line"/>')
        grid.append(f'<text x="{pad_l-5}" y="{yy+3:.1f}" text-anchor="end" font-size="7.8" class="muted-txt">{yv}</text>')
    for xv in (10, 100, 1000, 5000):
        xx = sx(xv)
        grid.append(f'<text x="{xx:.1f}" y="{h-pad_b+12}" text-anchor="middle" font-size="7.8" class="muted-txt">{xv}</text>')

    dots = []
    for r in pts:
        dots.append(f'<circle cx="{sx(r["n"]):.1f}" cy="{sy(r["naive_ms"]):.1f}" r="2.8" fill="#dc2626"/>')
        dots.append(f'<circle cx="{sx(r["n"]):.1f}" cy="{sy(r["celf_dsu_ms"]):.1f}" r="2.8" fill="#059669"/>')

    return f"""<svg viewBox="0 0 {w} {h}" class="fig-svg" aria-label="CELF plus DSU empirical scaling benchmark">
      <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" class="fig-bg"/>
      {''.join(grid)}
      <line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{h-pad_b}" class="axis-line"/>
      <line x1="{pad_l}" y1="{h-pad_b}" x2="{w-pad_r}" y2="{h-pad_b}" class="axis-line"/>
      <polyline points="{p_naive}" fill="none" stroke="#dc2626" stroke-width="2.2"/>
      <polyline points="{p_celf}" fill="none" stroke="#059669" stroke-width="2.5"/>
      {''.join(dots)}
      <rect x="{pad_l+6}" y="{pad_t+2}" width="166" height="30" rx="5" class="tag-bg"/>
      <line x1="{pad_l+12}" y1="{pad_t+12}" x2="{pad_l+26}" y2="{pad_t+12}" stroke="#dc2626" stroke-width="2.2"/>
      <text x="{pad_l+30}" y="{pad_t+15}" font-size="8" font-weight="800" fill="#dc2626">Naive Greedy ~ n^{DATA['slopes']['naive']}</text>
      <line x1="{pad_l+12}" y1="{pad_t+24}" x2="{pad_l+26}" y2="{pad_t+24}" stroke="#059669" stroke-width="2.4"/>
      <text x="{pad_l+30}" y="{pad_t+27}" font-size="8" font-weight="800" fill="#059669">CELF+DSU ~ n^{DATA['slopes']['celf_dsu']} (6.42×)</text>
      <text x="{w/2+12}" y="{h-4}" text-anchor="middle" font-size="8" font-weight="700" class="muted-txt">Network Size n (log) vs Runtime ms (log)</text>
    </svg>"""


def svg_hardware_arch() -> str:
    """5-Board Heterogeneous 3D-Tower Physical Model Diagram."""
    return """<svg viewBox="0 0 320 176" class="fig-svg" aria-label="5-Board SUPERLINK Physical Hardware Architecture">
      <rect x="0.5" y="0.5" width="319" height="175" rx="8" class="fig-bg"/>
      <!-- Connections -->
      <line x1="160" y1="54" x2="62" y2="104" stroke="#059669" stroke-width="2.2"/>
      <line x1="160" y1="54" x2="160" y2="104" stroke="#059669" stroke-width="2.2"/>
      <line x1="160" y1="54" x2="258" y2="104" stroke="#059669" stroke-width="2.2"/>
      <line x1="94" y1="34" x2="112" y2="34" stroke="#0284c7" stroke-width="2.2" stroke-dasharray="4 2"/>
      <line x1="208" y1="34" x2="226" y2="34" stroke="#7c3aed" stroke-width="2.2" stroke-dasharray="4 2"/>
      <!-- Laptop/Pi HQ -->
      <rect x="10" y="14" width="84" height="40" rx="6" class="box-accent-blue"/>
      <text x="52" y="30" text-anchor="middle" font-size="8.5" font-weight="900" class="ink-txt">Laptop / Pi HQ</text>
      <text x="52" y="42" text-anchor="middle" font-size="7.4" class="muted-txt">C++17 + 48kHz FM</text>
      <!-- NodeMCU HQ -->
      <rect x="112" y="12" width="96" height="44" rx="7" fill="#059669"/>
      <text x="160" y="30" text-anchor="middle" font-size="9" font-weight="900" fill="#ffffff">NodeMCU v3 HQ</text>
      <text x="160" y="43" text-anchor="middle" font-size="7.5" fill="#d1fae5">Captive Portal + UDP</text>
      <!-- Arduino Uno -->
      <rect x="226" y="14" width="84" height="40" rx="6" class="box-accent-purple"/>
      <text x="268" y="30" text-anchor="middle" font-size="8.5" font-weight="900" class="ink-txt">Arduino Uno R3</text>
      <text x="268" y="42" text-anchor="middle" font-size="7.4" class="muted-txt">8-bit AVR · 75 kHz</text>
      <!-- 3x ESP32 3D Towers -->
      <rect x="14" y="104" width="96" height="58" rx="7" class="tower-box"/>
      <text x="62" y="121" text-anchor="middle" font-size="8.6" font-weight="900" class="ink-txt">ESP32-1 · Adyar</text>
      <text x="62" y="134" text-anchor="middle" font-size="7.5" font-weight="700" fill="#059669">84 kHz · 3D Tower</text>
      <text x="62" y="148" text-anchor="middle" font-size="7.2" class="muted-txt">BOOT SOS · Sync LED</text>

      <rect x="112" y="104" width="96" height="58" rx="7" class="tower-box"/>
      <text x="160" y="121" text-anchor="middle" font-size="8.6" font-weight="900" class="ink-txt">ESP32-2 · T. Nagar</text>
      <text x="160" y="134" text-anchor="middle" font-size="7.5" font-weight="700" fill="#0284c7">95 kHz · 3D Tower</text>
      <text x="160" y="148" text-anchor="middle" font-size="7.2" class="muted-txt">BOOT SOS · Piezo</text>

      <rect x="210" y="104" width="96" height="58" rx="7" class="tower-box"/>
      <text x="258" y="121" text-anchor="middle" font-size="8.6" font-weight="900" class="ink-txt">ESP32-3 · Velachery</text>
      <text x="258" y="134" text-anchor="middle" font-size="7.5" font-weight="700" fill="#7c3aed">108 kHz · 3D Tower</text>
      <text x="258" y="148" text-anchor="middle" font-size="7.2" class="muted-txt">BOOT SOS · Tamper</text>

      <rect x="92" y="72" width="136" height="17" rx="8.5" class="tag-bg"/>
      <text x="160" y="83.5" text-anchor="middle" font-size="7.6" font-weight="800" class="ink-txt">Single Header: smartlink_core.h</text>
    </svg>"""


def build_html() -> str:
    qr_svg = extract_wifi_qr_svg()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SUPERLINK — 24th RSBVP 2027 Exhibition Poster (A3 / A2 / A4 Print-Ready)</title>
<style>
  @page {{
    size: A3 landscape;
    margin: 7mm;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: #e2e8f0;
    color: #0f172a;
    padding: 58px 16px 24px;
    transition: background 0.25s;
  }}
  body.dark-page {{
    background: #09090b;
  }}

  /* Floating Controls Toolbar (auto-hidden when printing!) */
  .toolbar {{
    position: fixed; top: 10px; left: 50%; transform: translateX(-50%);
    z-index: 50;
    display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
    background: rgba(15, 23, 42, 0.94); color: #f8fafc;
    padding: 7px 14px; border-radius: 999px;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.28);
    font-size: 12px; font-weight: 700;
    backdrop-filter: blur(8px);
  }}
  .toolbar button {{
    background: #1e293b; color: #f8fafc; border: 1px solid #334155;
    padding: 5px 12px; border-radius: 999px; cursor: pointer;
    font-family: inherit; font-size: 12px; font-weight: 700;
    transition: 0.15s;
  }}
  .toolbar button:hover {{ background: #334155; }}
  .toolbar button.primary {{ background: #059669; border-color: #059669; color: #ffffff; }}
  .toolbar button.primary:hover {{ background: #047857; }}

  /* Poster Sheet — Exact ISO A-series Landscape (sqrt(2) : 1) */
  .poster {{
    --bg: #ffffff;
    --surface: #f8fafc;
    --surface2: #f1f5f9;
    --border: #cbd5e1;
    --ink: #0f172a;
    --muted: #475569;
    --accent: #059669;
    --accent-soft: #ecfdf5;
    --danger: #dc2626;
    --danger-soft: #fef2f2;

    max-width: 1280px;
    margin: 0 auto;
    background: var(--bg);
    color: var(--ink);
    border: 2px solid var(--ink);
    border-radius: 12px;
    padding: 20px 24px 18px;
    box-shadow: 0 20px 55px rgba(15, 23, 42, 0.18);
    display: flex;
    flex-direction: column;
    gap: 13px;
  }}

  .poster.dark {{
    --bg: #0c0d10;
    --surface: #14161c;
    --surface2: #1c1f28;
    --border: #2a2f3d;
    --ink: #f8fafc;
    --muted: #94a3b8;
    --accent: #10b981;
    --accent-soft: rgba(16, 185, 129, 0.14);
    --danger: #f87171;
    --danger-soft: rgba(248, 113, 113, 0.14);
    border-color: #334155;
  }}

  /* SVG semantic classes */
  .fig-svg {{ width: 100%; height: auto; display: block; }}
  .fig-bg {{ fill: var(--surface); stroke: var(--border); stroke-width: 1; }}
  .node-bg {{ fill: var(--bg); }}
  .ink-stroke {{ stroke: var(--ink); }}
  .ink-fill {{ fill: var(--ink); }}
  .ink-txt {{ fill: var(--ink); }}
  .muted-txt {{ fill: var(--muted); }}
  .pill-bg {{ fill: var(--ink); }}
  .pill-txt {{ fill: var(--bg); }}
  .tag-bg {{ fill: var(--bg); stroke: var(--border); stroke-width: 1; }}
  .grid-line {{ stroke: var(--border); stroke-width: 0.7; stroke-opacity: 0.65; }}
  .axis-line {{ stroke: var(--muted); stroke-width: 1.2; }}
  .tower-box {{ fill: var(--bg); stroke: var(--border); stroke-width: 1.4; }}
  .box-accent-blue {{ fill: var(--bg); stroke: #0284c7; stroke-width: 1.5; }}
  .box-accent-purple {{ fill: var(--bg); stroke: #7c3aed; stroke-width: 1.5; }}

  /* Header */
  .header {{
    display: flex; justify-content: space-between; align-items: center; gap: 16px;
    border-bottom: 3px solid var(--ink);
    padding-bottom: 11px;
  }}
  .brand-row {{ display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }}
  .wordmark {{
    font-size: 40px; font-weight: 950; letter-spacing: -1.4px; line-height: 1;
    color: var(--ink);
  }}
  .wordmark span {{ color: var(--accent); }}
  .tagline {{
    font-size: 14.5px; font-weight: 700; color: var(--muted);
    margin-top: 3px;
  }}
  .badges {{ display: flex; flex-direction: column; align-items: flex-end; gap: 5px; }}
  .badge-main {{
    background: var(--ink); color: var(--bg);
    padding: 5px 13px; border-radius: 999px;
    font-size: 11.5px; font-weight: 900; letter-spacing: 0.06em; text-transform: uppercase;
    white-space: nowrap;
  }}
  .badge-sub {{
    font-size: 11.5px; font-weight: 800; color: var(--accent);
    letter-spacing: 0.02em; white-space: nowrap;
  }}

  /* 4 Hero KPI Strip */
  .kpi-strip {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 11px;
  }}
  .kpi {{
    background: var(--surface); border: 1.5px solid var(--border);
    border-top: 4px solid var(--accent);
    border-radius: 9px; padding: 9px 13px;
  }}
  .kpi .val {{
    font-size: 25px; font-weight: 950; letter-spacing: -0.6px; line-height: 1.1;
    color: var(--ink);
  }}
  .kpi .lbl {{
    font-size: 11.5px; font-weight: 800; color: var(--accent);
    margin-top: 2px; text-transform: uppercase; letter-spacing: 0.03em;
  }}
  .kpi .sub {{
    font-size: 11px; color: var(--muted); margin-top: 1px; line-height: 1.25;
  }}

  /* 3 Main Visual Columns */
  .cols {{
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 13px;
    align-items: stretch;
  }}
  .col {{
    background: var(--surface); border: 1.5px solid var(--border);
    border-radius: 10px; padding: 12px 13px;
    display: flex; flex-direction: column; gap: 9px;
  }}
  .sec-hd {{
    display: flex; align-items: center; gap: 8px;
    border-bottom: 1.5px solid var(--border); padding-bottom: 6px;
  }}
  .sec-num {{
    background: var(--ink); color: var(--bg);
    font-size: 10.5px; font-weight: 900; padding: 2px 7px; border-radius: 5px;
  }}
  .sec-title {{
    font-size: 13px; font-weight: 900; letter-spacing: 0.03em; text-transform: uppercase;
    color: var(--ink);
  }}

  /* Problem mini-pills */
  .prob-list {{ display: flex; flex-direction: column; gap: 5px; }}
  .prob-item {{
    display: flex; align-items: flex-start; gap: 7px;
    background: var(--danger-soft); border-left: 3px solid var(--danger);
    padding: 5px 8px; border-radius: 5px; font-size: 11.5px; line-height: 1.3;
  }}
  .prob-item b {{ color: var(--danger); }}

  /* Subcarrier bank chips */
  .freq-row {{
    display: grid; grid-template-columns: repeat(6, 1fr); gap: 4px;
  }}
  .fchip {{
    text-align: center; padding: 4px 2px; border-radius: 5px;
    font-size: 10.5px; font-weight: 900; border: 1.2px solid currentColor;
  }}

  .callout {{
    background: var(--accent-soft); border-left: 3.5px solid var(--accent);
    padding: 6px 9px; border-radius: 5px;
    font-size: 11.3px; line-height: 1.34; color: var(--ink);
  }}
  .callout b {{ color: var(--accent); }}

  /* Security Packet Pipeline */
  .pkt-bar {{
    display: grid; grid-template-columns: 1fr 1.15fr 1fr; gap: 5px;
  }}
  .pkt-seg {{
    border: 1.5px solid var(--border); background: var(--bg);
    border-radius: 7px; padding: 7px 6px; text-align: center;
  }}
  .pkt-seg .pt {{ font-size: 10.5px; font-weight: 900; color: var(--ink); }}
  .pkt-seg .ps {{ font-size: 10px; color: var(--muted); margin-top: 2px; line-height: 1.2; }}
  .pkt-seg.ok {{ border-color: var(--accent); }}
  .pkt-seg.err {{ border-color: var(--danger); }}

  /* Bottom Interactive Strip */
  .footer-strip {{
    background: var(--ink); color: var(--bg);
    border-radius: 10px; padding: 11px 16px;
    display: grid; grid-template-columns: 1fr auto; gap: 16px; align-items: center;
  }}
  .poster.dark .footer-strip {{
    background: #14161c; color: #f8fafc; border: 1.5px solid #10b981;
  }}
  .try-title {{
    font-size: 12px; font-weight: 900; letter-spacing: 0.08em; text-transform: uppercase;
    color: #34d399; margin-bottom: 7px;
  }}
  .steps {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;
  }}
  .step-card {{
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 8px; padding: 7px 9px;
  }}
  .step-card .sn {{ font-size: 10.5px; font-weight: 900; color: #34d399; }}
  .step-card .st {{ font-size: 12px; font-weight: 800; margin-top: 1px; }}
  .step-card .sd {{ font-size: 10.8px; opacity: 0.84; margin-top: 2px; line-height: 1.25; }}

  .qr-panel {{
    display: flex; align-items: center; gap: 10px;
    background: #ffffff; color: #0f172a;
    padding: 7px 11px 7px 7px; border-radius: 8px;
  }}
  .qr-panel svg {{ width: 74px; height: 74px; display: block; flex-shrink: 0; }}
  .qr-meta {{ font-size: 10.5px; line-height: 1.35; }}
  .qr-meta b {{ font-size: 11.5px; display: block; color: #059669; }}
  .qr-meta code {{
    display: inline-block; background: #f1f5f9; padding: 1px 5px;
    border-radius: 4px; font-size: 10px; font-weight: 800; margin-top: 2px;
  }}

  @media (max-width: 960px) {{
    .kpi-strip {{ grid-template-columns: repeat(2, 1fr); }}
    .cols {{ grid-template-columns: 1fr; }}
    .footer-strip {{ grid-template-columns: 1fr; }}
    .steps {{ grid-template-columns: repeat(2, 1fr); }}
  }}

  @media print {{
    body {{ background: #ffffff !important; padding: 0 !important; }}
    .toolbar {{ display: none !important; }}
    .poster {{
      max-width: none !important; width: 100% !important;
      box-shadow: none !important; border-radius: 6px !important;
      padding: 12px 16px !important; gap: 9px !important;
    }}
    .kpi-strip {{ grid-template-columns: repeat(4, 1fr) !important; }}
    .cols {{ grid-template-columns: repeat(3, 1fr) !important; }}
    .footer-strip {{ grid-template-columns: 1fr auto !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .steps {{ grid-template-columns: repeat(4, 1fr) !important; }}
    * {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  }}
</style>
</head>
<body>

<div class="toolbar">
  <span>SUPERLINK Poster Preview</span>
  <button onclick="setTheme('light')">Print White</button>
  <button onclick="setTheme('dark')">Studio Dark</button>
  <button class="primary" onclick="window.print()">Print / Save PDF (A3 Landscape)</button>
</div>

<main id="poster" class="poster">
  <!-- TOP BANNER -->
  <header class="header">
    <div>
      <div class="brand-row">
        <div class="wordmark">SUPER<span>LINK</span></div>
      </div>
      <div class="tagline">Self-Healing, Zero-Internet Disaster Mesh Network Guided by Graph Theory &amp; Submodular Optimization</div>
    </div>
    <div class="badges">
      <div class="badge-main">24th RSBVP 2027 &bull; Exhibit Poster</div>
      <div class="badge-sub">Mathematical Modelling &amp; Computational Thinking</div>
    </div>
  </header>

  <!-- 4 HERO JUDGE-HOOK NUMBERS -->
  <section class="kpi-strip">
    <div class="kpi">
      <div class="val">0.54 &mu;s</div>
      <div class="lbl">O(1) Instant Failover</div>
      <div class="sub">Pre-computed <code>bypass[e]</code> vs 3,747 &mu;s Dijkstra (6,900&times; faster)</div>
    </div>
    <div class="kpi">
      <div class="val">6.42&times;</div>
      <div class="lbl">CELF + DSU Speedup</div>
      <div class="sub">Scales at O(n<sup>1.042</sup>) vs O(n<sup>1.37</sup>) at n = 5,000 stations</div>
    </div>
    <div class="kpi">
      <div class="val">&chi;(&#8477;&sup2;) &le; 7</div>
      <div class="lbl">Hadwiger&ndash;Nelson Proof</div>
      <div class="sub">6 non-interfering FM carriers &bull; &minus;30.6% jammed link loss</div>
    </div>
    <div class="kpi">
      <div class="val">15 / 15</div>
      <div class="lbl">Mid-Air FEC Self-Heal</div>
      <div class="sub">Live Hamming(7,4) + SHA-256 CTR + 128-bit HMAC (401)</div>
    </div>
  </section>

  <!-- 3 VISUAL COLUMNS -->
  <section class="cols">
    <!-- COLUMN 1 -->
    <div class="col">
      <div class="sec-hd">
        <span class="sec-num">01</span>
        <span class="sec-title">Problem &amp; Interference-Free Spectrum</span>
      </div>
      <div class="prob-list">
        <div class="prob-item"><b>Blackout:</b> Cyclones &amp; floods wipe out cellular towers, fibre &amp; grid power simultaneously.</div>
        <div class="prob-item"><b>RF Jamming:</b> Nearby emergency relays drown each other on shared radio frequencies.</div>
      </div>
      {svg_hadwiger_nelson()}
      <div class="freq-row">
        <div class="fchip" style="color:#059669">75 kHz</div>
        <div class="fchip" style="color:#0284c7">84 kHz</div>
        <div class="fchip" style="color:#7c3aed">95 kHz</div>
        <div class="fchip" style="color:#d97706">108 kHz</div>
        <div class="fchip" style="color:#db2777">120 kHz</div>
        <div class="fchip" style="color:#0d9488">135 kHz</div>
      </div>
      <div class="callout">
        <b>List-T-DSATUR + Kempe Recolouring:</b> Prioritizes constrained recovery links, cutting dropped sectors by <b>13.1%&ndash;30.6%</b> under active RF jamming.
      </div>
    </div>

    <!-- COLUMN 2 -->
    <div class="col">
      <div class="sec-hd">
        <span class="sec-num">02</span>
        <span class="sec-title">Submodular Backup Tree &amp; O(1) Cut Recovery</span>
      </div>
      {svg_failover_mesh()}
      {svg_celf_scaling()}
      <div class="callout">
        <b>Why Bridges, Not Cut-Vertices?</b> Claw tree <i>K</i><sub>1,3</sub> proves cut-vertex removal is non-submodular, whereas bridge coverage guarantees <b>(1 &minus; 1/e) &approx; 63.2%</b> optimum &amp; boosts Fiedler <b>&lambda;<sub>2</sub>(L) by 3.6&times;</b>.
      </div>
    </div>

    <!-- COLUMN 3 -->
    <div class="col">
      <div class="sec-hd">
        <span class="sec-num">03</span>
        <span class="sec-title">5-Board 3D-Tower Model &amp; Packet Security</span>
      </div>
      {svg_hardware_arch()}
      <div class="pkt-bar">
        <div class="pkt-seg">
          <div class="pt">SHA-256 CTR</div>
          <div class="ps">Zero-plaintext ciphertext vs wiretaps</div>
        </div>
        <div class="pkt-seg ok">
          <div class="pt" style="color:#059669">Hamming(7,4)</div>
          <div class="ps">Auto-heals 15/15 bit flips mid-air</div>
        </div>
        <div class="pkt-seg err">
          <div class="pt" style="color:#dc2626">HMAC &rarr; 401</div>
          <div class="ps">128-bit hop chain blocks spoofing</div>
        </div>
      </div>
      <div class="callout">
        <b>Zero-Wi-Fi Fallback:</b> Even if all RF spectrum is wiped out, Laptop/Pi HQ flips to a <b>48 kHz acoustic FM FSK modem</b> sending Hamming-protected packets over sound waves.
      </div>
    </div>
  </section>

  <!-- BOTTOM INTERACTIVE JUDGE STRIP -->
  <footer class="footer-strip">
    <div>
      <div class="try-title">&rsaquo; TEST SUPERLINK LIVE ON THIS TABLE (ZERO INTERNET REQUIRED)</div>
      <div class="steps">
        <div class="step-card">
          <div class="sn">STEP 01</div>
          <div class="st">Scan Off-Grid QR</div>
          <div class="sd">Join Captive Portal on any phone &mdash; chat &amp; view live Hacker Wiretap.</div>
        </div>
        <div class="step-card">
          <div class="sn">STEP 02</div>
          <div class="st">Press Tower BOOT</div>
          <div class="sd">Triggers GPIO 0 hardware SOS alert with synced LEDs &amp; piezo tone.</div>
        </div>
        <div class="step-card">
          <div class="sn">STEP 03</div>
          <div class="st">Unplug a 3D Tower</div>
          <div class="sd">Simulate cyclone damage &mdash; watch <code>REROUTED 206</code> in 0.54 &mu;s.</div>
        </div>
        <div class="step-card">
          <div class="sn">STEP 04</div>
          <div class="st">Air-Gap Sound Mode</div>
          <div class="sd">Cut Wi-Fi completely &mdash; send encrypted SOS over 48 kHz FM audio.</div>
        </div>
      </div>
    </div>
    <div class="qr-panel">
      {qr_svg}
      <div class="qr-meta">
        <b>JOIN LIVE MESH</b>
        Off-Grid Captive Portal<br>
        <code>SMART-LINK-HQ</code><br>
        Pass: <code>smartlink123</code>
      </div>
    </div>
  </footer>
</main>

<script>
function setTheme(mode) {{
  const p = document.getElementById('poster');
  if (mode === 'dark') {{
    p.classList.add('dark');
    document.body.classList.add('dark-page');
  }} else {{
    p.classList.remove('dark');
    document.body.classList.remove('dark-page');
  }}
}}
</script>
</body>
</html>
"""


def main():
    out = ROOT / "SUPERLINK-Exhibition-Poster.html"
    out.write_text(build_html(), encoding="utf-8")
    print(f"✔ Built print-ready poster -> {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
