#!/usr/bin/env python3
"""
research/render_broll_mp4.py — Pure-Python 3Blue1Brown-Style 1080p MP4 B-Roll Renderer
======================================================================================
Uses installed `rsvg-convert` + `ffmpeg` (zero pip/LaTeX bloat!) to render a crisp
1920x1080 H.264 MP4 animation clip (`SMART-LINK_Math_Broll_1080p.mp4`) showing:
  - 0.0–3.5s : Kruskal MST backbone growing across 10 flood stations + red Bridges
  - 3.5–7.5s : CELF Lazy Submodular backup chords sweeping in (6.42x faster, 100% protected)
  - 7.5–12.0s: Live link cut -> instant 0.54 us O(1) bypass reroute + streaming encrypted packet!

Ready to drop directly into CapCut, DaVinci Resolve, Kdenlive, or Premiere Pro!
"""

import concurrent.futures
import math
import os
import subprocess
import tempfile
from pathlib import Path

OUT_MP4 = Path(__file__).resolve().parent / "SMART-LINK_Math_Broll_1080p.mp4"
W, H = 1920, 1080
FPS = 30
DURATION = 12.0
TOTAL_FRAMES = int(FPS * DURATION)

PTS = [
    (290, 650, "N0 Uno"), (460, 380, "N1 Adyar"), (690, 290, "N2"),
    (660, 540, "N3 T.Nagar"), (880, 740, "N4 HQ"), (1050, 350, "N5"),
    (1200, 660, "N6 Velachery"), (1370, 420, "N7"), (1520, 690, "N8"),
    (430, 820, "N9 Camp"),
]
MST = [(0, 1), (1, 2), (1, 3), (3, 4), (2, 5), (4, 6), (5, 7), (6, 8), (0, 9)]
CHORDS = [
    (3, 5, [1, 2, 3, 4]),
    (6, 7, [4, 5, 6]),
    (9, 4, [0, 2, 3, 8]),
    (8, 7, [7]),
]


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def frame_svg(t: float) -> str:
    els = []
    # Subtle monochrome coordinate grid
    for gx in range(0, W + 1, 60):
        els.append(f'<line x1="{gx}" y1="0" x2="{gx}" y2="{H}" stroke="#ffffff" stroke-opacity="0.04"/>')
    for gy in range(0, H + 1, 60):
        els.append(f'<line x1="0" y1="{gy}" x2="{W}" y2="{gy}" stroke="#ffffff" stroke-opacity="0.04"/>')

    # Phase title & equation badge (concise titles -> zero badge collision!)
    if t < 3.5:
        title = "01 // KRUSKAL MST &amp; BRIDGE VULNERABILITY"
        sub = "Minimum-cost spanning tree connects all stations — every edge is a single-point-of-failure Bridge"
        badge = "T = MST(G₀) • 9/9 BRIDGES"
        bcol = "#ef4444"
    elif t < 7.5:
        title = "02 // CELF LAZY SUBMODULAR BACKUPS (6.42×)"
        sub = "Diminishing returns cuts scaling from O(n^1.37) → O(n^1.042) with 100% exact coverage"
        badge = "CELF + DSU • 100% PROTECTED"
        bcol = "#ffffff"
    else:
        title = "03 // O(1) PRE-COMPUTED BYPASS (0.54 µs)"
        sub = "Link (N1↔N3) severed mid-flight → packet snaps onto bypass chord 6,900× faster than Dijkstra"
        badge = "0.54 µs vs 3,747 µs DIJKSTRA"
        bcol = "#ffffff"

    k_show = 0 if t < 3.5 else min(len(CHORDS), int((t - 3.5) / 0.85) + 1)
    protected = set()
    for c in range(k_show):
        protected.update(CHORDS[c][2])

    cut_active = t >= 7.8
    cut_idx = 2

    mst_shown = min(len(MST), int(t * 3.4) + 1)
    for i, (u, v) in enumerate(MST):
        if i >= mst_shown:
            continue
        p = ease(t * 3.4 - i)
        x1, y1, _ = PTS[u]
        x2, y2, _ = PTS[v]
        px, py = x1 + (x2 - x1) * p, y1 + (y2 - y1) * p
        if cut_active and i == cut_idx:
            els.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#ef4444" stroke-opacity="0.45" stroke-width="4" stroke-dasharray="10 10"/>')
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            els.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="24" fill="#ef4444"/>')
            els.append(f'<text x="{mx:.1f}" y="{my+9:.1f}" text-anchor="middle" font-size="26" font-weight="900" fill="#ffffff">✕</text>')
        else:
            col = "#ffffff" if i in protected else ("#ef4444" if t > 2.6 else "#d4d4d8")
            els.append(f'<line x1="{x1}" y1="{y1}" x2="{px:.1f}" y2="{py:.1f}" stroke="{col}" stroke-width="5" filter="url(#glow)"/>')

    for c in range(k_show):
        u, v, cov = CHORDS[c]
        p = ease((t - (3.5 + c * 0.85)) / 0.65)
        x1, y1, _ = PTS[u]
        x2, y2, _ = PTS[v]
        px, py = x1 + (x2 - x1) * p, y1 + (y2 - y1) * p
        is_bypass = cut_active and (cut_idx in cov)
        col = "#ffffff" if is_bypass else "#a1a1aa"
        sw = 7.0 if is_bypass else 4.0
        els.append(f'<line x1="{x1}" y1="{y1}" x2="{px:.1f}" y2="{py:.1f}" stroke="{col}" stroke-width="{sw}" stroke-dasharray="14 9" filter="url(#glow)"/>')

    if t >= 5.0:
        route = [0, 1, 2, 5, 3, 4, 6] if cut_active else [0, 1, 3, 4, 6]
        seg = ((t - 5.0) * 1.45) % (len(route) - 1)
        si = int(seg)
        sf = seg - si
        xa, ya, _ = PTS[route[si]]
        xb, yb, _ = PTS[route[si + 1]]
        ox, oy = xa + (xb - xa) * sf, ya + (yb - ya) * sf
        els.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="16" fill="#ffffff" filter="url(#glow)"/>')

    for idx, (x, y, lbl) in enumerate(PTS):
        els.append(f'<circle cx="{x}" cy="{y}" r="25" fill="#0d0d10" stroke="#ffffff" stroke-width="4"/>')
        els.append(f'<circle cx="{x}" cy="{y}" r="6.5" fill="#ffffff"/>')
        els.append(f'<text x="{x}" y="{y+50}" text-anchor="middle" font-size="20" font-weight="700" fill="#e4e4e7">{lbl}</text>')

    els.append('<rect x="70" y="950" width="1780" height="82" rx="14" fill="#0e0e11" stroke="#27272c" stroke-width="2"/>')
    bar_txt = (
        f"PROTECTED TREE EDGES: {len(protected)}/9   |   ACTIVE BACKUP CHORDS: {k_show}   |   "
        + ("BYPASS[e] ACTIVATED IN 0.54 µs → STATUS: SUCCESS 400" if cut_active else "SMART-LINK C++17 INFERENCE ENGINE (KVS RSBVP CLUSTER)")
    )
    els.append(f'<text x="960" y="1000" text-anchor="middle" font-size="24" font-weight="800" fill="{bcol}" font-family="monospace">{bar_txt}</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <defs>
    <radialGradient id="bg" cx="50%" cy="50%" r="70%">
      <stop offset="0%" stop-color="#121215"/>
      <stop offset="100%" stop-color="#050506"/>
    </radialGradient>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="4" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  <text x="70" y="92" font-size="38" font-weight="900" fill="#ffffff" font-family="sans-serif">{title}</text>
  <text x="70" y="132" font-size="22" font-weight="600" fill="#8e8e98" font-family="sans-serif">{sub}</text>
  <line x1="70" y1="154" x2="1850" y2="154" stroke="#27272c" stroke-width="1.5"/>
  <rect x="1420" y="52" width="430" height="52" rx="26" fill="#141418" stroke="#27272c" stroke-width="2"/>
  <text x="1635" y="86" text-anchor="middle" font-size="20" font-weight="800" fill="{bcol}" font-family="monospace">{badge}</text>
  {''.join(els)}
</svg>"""


def main():
    print(f"Rendering {TOTAL_FRAMES} frames @ {W}x{H} {FPS}fps -> {OUT_MP4} ...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        def render_one(i: int):
            svg_p = tmp_dir / f"f_{i:04d}.svg"
            png_p = tmp_dir / f"f_{i:04d}.png"
            svg_p.write_text(frame_svg(i / FPS), encoding="utf-8")
            subprocess.run(
                ["rsvg-convert", "-w", str(W), "-h", str(H), str(svg_p), "-o", str(png_p)],
                check=True,
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
            for done_idx, _ in enumerate(ex.map(render_one, range(TOTAL_FRAMES)), 1):
                if done_idx % 60 == 0:
                    print(f"  rendered {done_idx}/{TOTAL_FRAMES} frames...")

        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-framerate", str(FPS),
                "-i", str(tmp_dir / "f_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart",
                str(OUT_MP4),
            ],
            check=True,
        )
    print(f"✔ Rendered crisp 1080p MP4 B-Roll -> {OUT_MP4} ({OUT_MP4.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
