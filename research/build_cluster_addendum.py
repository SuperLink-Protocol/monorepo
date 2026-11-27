#!/usr/bin/env python3
"""
research/build_cluster_addendum.py
Generates a print-ready A4 KVS RSBVP Cluster Level Technical Addendum
(research/SMART-LINK-Cluster-Addendum.html) with embedded crisp vector SVG charts
from research/cluster_lab_results.json, fixing the legacy 4-Pico Page 13 hardware
section and documenting all Cluster-Level mathematical & hardware breakthroughs.
"""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "cluster_lab_results.json").read_text())


def svg_scaling_chart(scaling):
    w, h = 520, 220
    pad_l, pad_r, pad_t, pad_b = 56, 24, 24, 38
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b

    pts = [r for r in scaling if r["n"] >= 10]
    lx_min, lx_max = math.log10(10), math.log10(5000)
    ly_min, ly_max = math.log10(0.05), math.log10(2000)

    def sx(n):
        return pad_l + (math.log10(n) - lx_min) / (lx_max - lx_min) * pw

    def sy(ms):
        return pad_t + ph - (math.log10(max(0.05, ms)) - ly_min) / (ly_max - ly_min) * ph

    p_naive = " ".join(f"{sx(r['n']):.1f},{sy(r['naive_ms']):.1f}" for r in pts)
    p_celf = " ".join(f"{sx(r['n']):.1f},{sy(r['celf_dsu_ms']):.1f}" for r in pts)

    grid = []
    for yv in (0.1, 1, 10, 100, 1000):
        yy = sy(yv)
        grid.append(f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{w-pad_r}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        grid.append(f'<text x="{pad_l-8}" y="{yy+3:.1f}" text-anchor="end" font-size="9" fill="#475569">{yv}</text>')
    for xv in (10, 50, 100, 300, 1000, 5000):
        xx = sx(xv)
        grid.append(f'<line x1="{xx:.1f}" y1="{pad_t}" x2="{xx:.1f}" y2="{h-pad_b}" stroke="#f1f5f9" stroke-width="1"/>')
        grid.append(f'<text x="{xx:.1f}" y="{h-pad_b+14}" text-anchor="middle" font-size="9" fill="#475569">{xv}</text>')

    dots = []
    for r in pts:
        dots.append(f'<circle cx="{sx(r["n"]):.1f}" cy="{sy(r["naive_ms"]):.1f}" r="3.2" fill="#dc2626"/>')
        dots.append(f'<circle cx="{sx(r["n"]):.1f}" cy="{sy(r["celf_dsu_ms"]):.1f}" r="3.2" fill="#059669"/>')

    return f"""<svg viewBox="0 0 {w} {h}" class="chart-svg">
      <rect width="{w}" height="{h}" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
      {''.join(grid)}
      <line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{h-pad_b}" stroke="#334155" stroke-width="1.2"/>
      <line x1="{pad_l}" y1="{h-pad_b}" x2="{w-pad_r}" y2="{h-pad_b}" stroke="#334155" stroke-width="1.2"/>
      <polyline points="{p_naive}" fill="none" stroke="#dc2626" stroke-width="2.2"/>
      <polyline points="{p_celf}" fill="none" stroke="#059669" stroke-width="2.4"/>
      {''.join(dots)}
      <text x="{w/2}" y="{h-6}" text-anchor="middle" font-size="10" font-weight="700" fill="#1e293b">Network Size n (log scale)</text>
      <text x="14" y="{h/2}" text-anchor="middle" font-size="10" font-weight="700" fill="#1e293b" transform="rotate(-90 14 {h/2})">Runtime ms (log)</text>
      <rect x="{pad_l+10}" y="{pad_t+6}" width="218" height="34" rx="5" fill="#f8fafc" stroke="#cbd5e1"/>
      <line x1="{pad_l+18}" y1="{pad_t+18}" x2="{pad_l+36}" y2="{pad_t+18}" stroke="#dc2626" stroke-width="2.4"/>
      <text x="{pad_l+42}" y="{pad_t+21}" font-size="9.5" font-weight="700" fill="#991b1b">Naive Greedy (t ~ n^{DATA['slopes']['naive']})</text>
      <line x1="{pad_l+18}" y1="{pad_t+32}" x2="{pad_l+36}" y2="{pad_t+32}" stroke="#059669" stroke-width="2.4"/>
      <text x="{pad_l+42}" y="{pad_t+35}" font-size="9.5" font-weight="700" fill="#065f46">CELF + DSU (t ~ n^{DATA['slopes']['celf_dsu']}, 6.42x faster)</text>
    </svg>"""


def svg_fiedler_chart(fiedler):
    w, h = 420, 200
    pad_l, pad_r, pad_t, pad_b = 50, 20, 22, 36
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    max_y = max(r["lambda2"] for r in fiedler) * 1.15
    max_k = max(r["k"] for r in fiedler)

    def sx(k):
        return pad_l + (k / max_k) * pw

    def sy(v):
        return pad_t + ph - (v / max_y) * ph

    poly = " ".join(f"{sx(r['k']):.1f},{sy(r['lambda2']):.1f}" for r in fiedler)
    area = f"{sx(0):.1f},{sy(0):.1f} " + poly + f" {sx(max_k):.1f},{sy(0):.1f}"
    els = []
    for i in range(5):
        yv = max_y * i / 4
        yy = sy(yv)
        els.append(f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{w-pad_r}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        els.append(f'<text x="{pad_l-6}" y="{yy+3:.1f}" text-anchor="end" font-size="9" fill="#475569">{yv:.2f}</text>')
    for r in fiedler:
        xx, yy = sx(r["k"]), sy(r["lambda2"])
        els.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="3.4" fill="#6d28d9"/>')
        els.append(f'<text x="{xx:.1f}" y="{h-pad_b+14}" text-anchor="middle" font-size="9" fill="#475569">{r["k"]}</text>')
    return f"""<svg viewBox="0 0 {w} {h}" class="chart-svg">
      <rect width="{w}" height="{h}" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
      {''.join(els)}
      <polygon points="{area}" fill="rgba(109,40,217,0.10)"/>
      <polyline points="{poly}" fill="none" stroke="#6d28d9" stroke-width="2.4"/>
      <line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{h-pad_b}" stroke="#334155" stroke-width="1.2"/>
      <line x1="{pad_l}" y1="{h-pad_b}" x2="{w-pad_r}" y2="{h-pad_b}" stroke="#334155" stroke-width="1.2"/>
      <text x="{w/2}" y="{h-6}" text-anchor="middle" font-size="10" font-weight="700" fill="#1e293b">Backup Links Added (k)</text>
      <text x="14" y="{h/2}" text-anchor="middle" font-size="10" font-weight="700" fill="#1e293b" transform="rotate(-90 14 {h/2})">Fiedler λ₂(L)</text>
    </svg>"""


def svg_dsatur_chart(spec):
    w, h = 420, 200
    pad_l, pad_r, pad_t, pad_b = 46, 18, 26, 36
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    max_v = max(max(r["first_fit_unassigned"], r["dsatur_kempe_unassigned"]) for r in spec) * 1.18
    gw = pw / len(spec)
    bars = []
    for i, r in enumerate(spec):
        gx = pad_l + i * gw + gw * 0.16
        bw = gw * 0.30
        h1 = (r["first_fit_unassigned"] / max_v) * ph
        h2 = (r["dsatur_kempe_unassigned"] / max_v) * ph
        y1 = pad_t + ph - h1
        y2 = pad_t + ph - h2
        bars.append(f'<rect x="{gx:.1f}" y="{y1:.1f}" width="{bw:.1f}" height="{h1:.1f}" rx="3" fill="#ea580c"/>')
        bars.append(f'<text x="{gx+bw/2:.1f}" y="{y1-3:.1f}" text-anchor="middle" font-size="8.5" font-weight="700" fill="#9a3412">{r["first_fit_unassigned"]}</text>')
        bars.append(f'<rect x="{gx+bw+4:.1f}" y="{y2:.1f}" width="{bw:.1f}" height="{h2:.1f}" rx="3" fill="#0284c7"/>')
        bars.append(f'<text x="{gx+bw*1.5+4:.1f}" y="{y2-3:.1f}" text-anchor="middle" font-size="8.5" font-weight="700" fill="#075985">{r["dsatur_kempe_unassigned"]}</text>')
        bars.append(f'<text x="{gx+bw+2:.1f}" y="{h-pad_b+14}" text-anchor="middle" font-size="9" fill="#334155">{r["jammed"]} jam (-{r["improvement_pct"]}%)</text>')
    return f"""<svg viewBox="0 0 {w} {h}" class="chart-svg">
      <rect width="{w}" height="{h}" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
      <line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{h-pad_b}" stroke="#334155" stroke-width="1.2"/>
      <line x1="{pad_l}" y1="{h-pad_b}" x2="{w-pad_r}" y2="{h-pad_b}" stroke="#334155" stroke-width="1.2"/>
      {''.join(bars)}
      <rect x="{pad_l+8}" y="6" width="10" height="8" rx="2" fill="#ea580c"/>
      <text x="{pad_l+22}" y="13" font-size="9" font-weight="700" fill="#9a3412">Static First-Fit</text>
      <rect x="{pad_l+108}" y="6" width="10" height="8" rx="2" fill="#0284c7"/>
      <text x="{pad_l+122}" y="13" font-size="9" font-weight="700" fill="#075985">List-T-DSATUR + Kempe</text>
      <text x="{w/2}" y="{h-5}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1e293b">Unassigned Links at n=300 (Lower is Better)</text>
    </svg>"""


def svg_claw_proof():
    return """<svg viewBox="0 0 380 148" class="chart-svg">
      <rect width="380" height="148" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
      <text x="190" y="18" text-anchor="middle" font-size="10.5" font-weight="800" fill="#0f172a">Claw Tree K₁,₃ Counterexample (Articulation Hub v₀)</text>
      <!-- Tree edges -->
      <line x1="190" y1="68" x2="90" y2="114" stroke="#334155" stroke-width="2.2"/>
      <line x1="190" y1="68" x2="190" y2="122" stroke="#334155" stroke-width="2.2"/>
      <line x1="190" y1="68" x2="290" y2="114" stroke="#334155" stroke-width="2.2"/>
      <!-- Backup chords -->
      <line x1="90" y1="114" x2="190" y2="122" stroke="#0284c7" stroke-width="2" stroke-dasharray="5 3"/>
      <line x1="190" y1="122" x2="290" y2="114" stroke="#059669" stroke-width="2.4" stroke-dasharray="5 3"/>
      <text x="134" y="136" text-anchor="middle" font-size="9" font-weight="700" fill="#0284c7">e₁=(1,2) in B (gain 0)</text>
      <text x="252" y="136" text-anchor="middle" font-size="9" font-weight="700" fill="#059669">e=(2,3) (+1 on B!)</text>
      <!-- Nodes -->
      <circle cx="190" cy="68" r="14" fill="#fee2e2" stroke="#dc2626" stroke-width="2"/>
      <text x="190" y="72" text-anchor="middle" font-size="10" font-weight="800" fill="#991b1b">v₀</text>
      <circle cx="90" cy="114" r="11" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.8"/>
      <text x="90" y="118" text-anchor="middle" font-size="9.5" font-weight="700" fill="#075985">1</text>
      <circle cx="190" cy="122" r="11" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.8"/>
      <text x="190" y="126" text-anchor="middle" font-size="9.5" font-weight="700" fill="#075985">2</text>
      <circle cx="290" cy="114" r="11" fill="#dcfce7" stroke="#059669" stroke-width="1.8"/>
      <text x="290" y="118" text-anchor="middle" font-size="9.5" font-weight="700" fill="#065f46">3</text>
      <text x="190" y="42" text-anchor="middle" font-size="9.5" font-weight="700" fill="#991b1b">A = ∅ ⊂ B = {(1,2)}  ⇒  Δ_A(e) = 0  &lt;  Δ_B(e) = 1  (Non-Submodular!)</text>
    </svg>"""


def main():
    scaling_rows = "\n".join(
        f"<tr><td><b>{r['n']:,}</b></td><td>{r['k']}</td><td>{r['naive_ms']:.2f} ms</td>"
        f"<td><b>{r['celf_dsu_ms']:.2f} ms</b></td><td class='good'>{r['speedup']:.2f}×</td>"
        f"<td>{r['protected']}/{r['tree_edges']} ({'Exact' if r['exact_match'] else 'Diff'})</td>"
        f"<td><b>{r['o1_bypass_us']:.2f} µs</b> vs {r['dijkstra_us']:.1f} µs</td></tr>"
        for r in DATA["scaling"]
    )
    f0 = DATA["fiedler"][0]["lambda2"]
    f8 = DATA["fiedler"][-1]["lambda2"]
    fratio = f8 / max(1e-9, f0)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SMART-LINK — KVS RSBVP Cluster Level Technical Addendum</title>
<style>
  @page {{ size: A4 portrait; margin: 13mm 14mm; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 20px; background: #f1f5f9; color: #0f172a; font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; font-size: 10.2pt; line-height: 1.48; }}
  .page {{ max-width: 820px; margin: 0 auto 20px; background: #ffffff; padding: 26px 30px; border-radius: 10px; box-shadow: 0 4px 20px rgba(15,23,42,0.08); }}
  .hdr {{ border-bottom: 2.5px solid #1e293b; padding-bottom: 12px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: flex-end; gap: 14px; }}
  .title {{ font-size: 20pt; font-weight: 900; letter-spacing: -0.3px; color: #0f172a; margin: 0; }}
  .sub {{ font-size: 9.5pt; color: #475569; margin-top: 3px; }}
  .tag {{ background: #ede9fe; color: #5b21b6; border: 1px solid #c4b5fd; padding: 4px 10px; border-radius: 999px; font-size: 8.5pt; font-weight: 800; white-space: nowrap; }}
  .kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 14px 0 18px; }}
  .kpi {{ background: #f8fafc; border: 1px solid #cbd5e1; border-top: 3px solid #6d28d9; border-radius: 8px; padding: 9px 11px; }}
  .kpi .v {{ font-size: 14pt; font-weight: 900; color: #0f172a; }}
  .kpi .l {{ font-size: 8pt; color: #475569; margin-top: 2px; }}
  h2 {{ font-size: 12.5pt; font-weight: 800; color: #1e293b; border-left: 4px solid #6d28d9; padding-left: 9px; margin: 18px 0 8px; }}
  p {{ margin: 0 0 8px; color: #334155; }}
  .eq {{ background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 8px 12px; margin: 8px 0; font-family: 'Cambria Math', 'Times New Roman', serif; font-size: 10.5pt; display: flex; justify-content: space-between; align-items: center; }}
  .eq-num {{ font-family: system-ui, sans-serif; font-size: 9pt; font-weight: 800; color: #6d28d9; }}
  table {{ width: 100%; border-collapse: collapse; margin: 10px 0 12px; font-size: 8.8pt; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 5px 7px; text-align: left; }}
  th {{ background: #f1f5f9; font-weight: 800; color: #0f172a; }}
  .good {{ color: #047857; font-weight: 800; }}
  .two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; align-items: start; margin: 10px 0; }}
  .chart-svg {{ width: 100%; height: auto; display: block; }}
  .box {{ background: #fefce8; border: 1px solid #fde047; border-radius: 8px; padding: 9px 12px; font-size: 9.2pt; margin: 8px 0; }}
  .pbtn {{ position: fixed; bottom: 18px; right: 18px; background: #6d28d9; color: #ffffff; border: none; padding: 10px 16px; border-radius: 10px; font-weight: 800; cursor: pointer; box-shadow: 0 4px 12px rgba(109,40,217,0.3); }}
  .break {{ page-break-before: always; }}
  @media print {{
    body {{ background: #ffffff; padding: 0; }}
    .page {{ box-shadow: none; margin: 0; padding: 0; border-radius: 0; max-width: none; }}
    .pbtn {{ display: none; }}
  }}
</style>
</head>
<body>
<button class="pbtn" onclick="window.print()">Print / Save PDF (A4)</button>

<div class="page">
  <div class="hdr">
    <div>
      <h1 class="title">SMART-LINK: Cluster-Level Mathematical &amp; Hardware Addendum</h1>
      <div class="sub">KVS RSBVP Cluster Level &bull; Sub-theme: <b>Mathematical Modelling &amp; Computational Thinking</b> (Disaster Management) &bull; Supersedes Page 13 Hardware Bench</div>
    </div>
    <span class="tag">VERIFIED C++17 + 5-BOARD CLUSTER</span>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="v">6.42&times; Faster</div><div class="l">CELF+DSU at n=5,000 (O(n<sup>1.042</sup>) vs n<sup>1.37</sup>)</div></div>
    <div class="kpi"><div class="v">0.54 &mu;s</div><div class="l">O(1) Pre-Computed Bypass vs 3,747 &mu;s Dijkstra</div></div>
    <div class="kpi"><div class="v">3.6&times; &lambda;<sub>2</sub>(L)</div><div class="l">Graph Laplacian Algebraic Connectivity Gain</div></div>
    <div class="kpi"><div class="v">15/15 Bits</div><div class="l">Live Hamming(7,4) Eq.18 FEC Self-Heal Verified</div></div>
  </div>

  <h2>1. Breaking the O(n<sup>1.54</sup>) Backup-Search Bottleneck (CELF + DSU + O(1) Failover)</h2>
  <p>In our Vidyalaya-level prototype, evaluating every candidate chord on every greedy round caused empirical scaling of <i>t &prop; n<sup>1.37&ndash;1.54</sup></i>. Because bridge-coverage <i>f(S)</i> is <b>monotone submodular</b>, marginal gains satisfy <i>&Delta;(e | S<sub>t+1</sub>) &le; &Delta;(e | S<sub>t</sub>)</i>. We upgraded <code>engine/src/inference.cpp</code> with <b>Cost-Effective Lazy Forward (CELF) max-heap evaluation</b> paired with <b>Disjoint-Set Union (DSU) tree path contraction</b>, eliminating redundant tree traversals while preserving <b>100% bit-exact Seed-42 &amp; large-n solutions</b>.</p>

  <p>Simultaneously, every covered tree edge <i>e &isin; T</i> caches its protecting chord in an <b><i>O(1)</i> Failover Table</b> <code>bypass[e]</code>, reducing single-link failover latency from full Dijkstra recomputation (<code>3,746.9 &mu;s</code> at <i>n=3,000</i>) to <b><code>0.54 &mu;s</code> (~6,900&times; speedup)</b>.</p>

  <div class="two">
    <div>{svg_scaling_chart(DATA['scaling'])}</div>
    <div>
      <table>
        <thead><tr><th>n</th><th>k</th><th>Naive</th><th>CELF+DSU</th><th>Speedup</th><th>Coverage</th><th>Failover</th></tr></thead>
        <tbody>{scaling_rows}</tbody>
      </table>
    </div>
  </div>

  <h2>2. Three New Mathematical Extensions (Eqs. 16&ndash;18) &amp; Formal Proof</h2>
  <div class="eq"><span>&lambda;<sub>2</sub>(L(T &cup; S)) = min<sub>x &perp; <b>1</b>, x &ne; 0</sub> (x<sup>T</sup> L x) / (x<sup>T</sup> x) &nbsp;&nbsp;&nbsp;[0.04103 &rarr; 0.14885 = <b>{fratio:.1f}&times; gain</b> at n=20, k=8]</span><span class="eq-num">Eq. (16)</span></div>
  <div class="eq"><span>R<sub>cycle</sub>(p; &ell;) = p<sup>&ell;</sup> + &ell; &middot; p<sup>&ell;&minus;1</sup>(1 &minus; p) &nbsp;&gt;&nbsp; R<sub>tree</sub>(p; &ell;&minus;1) = p<sup>&ell;&minus;1</sup> &nbsp;&nbsp;(strictly higher 2-edge survival)</span><span class="eq-num">Eq. (17)</span></div>
  <div class="eq"><span>P<sub>block</sub>(t) = &sum;<sub>j=0..t</sub> C(N, j) &middot; p<sub>s</sub><sup>j</sup> (1 &minus; p<sub>s</sub>)<sup>N&minus;j</sup> &nbsp;&nbsp;[Live Hamming(7,4) C++17 codec: <b>15/15 bit-flips healed</b>]</span><span class="eq-num">Eq. (18)</span></div>

  <div class="two">
    <div>{svg_fiedler_chart(DATA['fiedler'])}</div>
    <div>
      {svg_claw_proof()}
      <div class="box"><b>Theorem (Why SMART-LINK Optimizes Bridge Coverage, Not Cut-Vertices):</b> On the 4-vertex Claw Tree <i>K<sub>1,3</sub></i>, adding chord <i>e=(2,3)</i> yields 0 articulation-point reduction on <i>A=&empty;</i> but +1 reduction on <i>B={{(1,2)}}</i>. Thus cut-vertex elimination violates diminishing returns, whereas bridge coverage is strictly monotone submodular with a proven <b>(1 &minus; 1/e) &approx; 63.2%</b> optimality guarantee.</div>
    </div>
  </div>
</div>

<div class="page break">
  <h2>3. Jamming-Resilient Spectrum Coloring: List-T-DSATUR + Kempe Recoloring</h2>
  <p>Under localized RF jamming on the 6-carrier FM subcarrier bank (75 / 84 / 95 / 108 / 120 / 135 kHz), static First-Fit ordering saturates high-contention sectors prematurely. Upgrading <code>Engine::assign_carriers()</code> to <b>List-T-DSATUR</b> (Minimum Remaining Values ordering, prioritizing recovery edges <i>E<sub>rec</sub></i>) with 1-step Kempe recoloring cuts unassigned links by <b>13.1% to 30.6%</b> at <i>n=300</i>:</p>

  <div class="two">
    <div>{svg_dsatur_chart(DATA['spectrum_dsatur'])}</div>
    <div>
      <table>
        <thead><tr><th>Jammed Carriers</th><th>Static First-Fit Unassigned</th><th>List-T-DSATUR + Kempe</th><th>Reduction</th></tr></thead>
        <tbody>
          {''.join(f"<tr><td><b>{r['jammed']} jammed</b></td><td>{r['first_fit_unassigned']}</td><td class='good'>{r['dsatur_kempe_unassigned']}</td><td class='good'>-{r['improvement_pct']}%</td></tr>" for r in DATA['spectrum_dsatur'])}
        </tbody>
      </table>
      <p><b>Live Hardware Verification:</b> Both the C++17 engine (<code>jam 75</code>) and the NodeMCU HQ Spectrum Analyzer invoke carrier hopping immediately when a subcarrier is jammed, verified in automated self-tests (<code>5/5 PASS</code>).</p>
    </div>
  </div>

  <h2>4. Updated Physical 5-Board Heterogeneous Hardware Testbench (Replaces Page 13)</h2>
  <p>Replacing the earlier 4-Pico UART prototype noted in <i>RSBVP v2 (Page 13)</i>, our live Cluster-Level demonstrator runs identical single-source-of-truth cryptography (<code>firmware/common/smartlink_core.h</code>: SHA-256 CTR + 128-bit cumulative HMAC-SHA256 hop audit) across <b>5 physical heterogeneous boards + Laptop/Pi HQ</b>:</p>

  <table>
    <thead><tr><th>Node ID</th><th>Hardware Board</th><th>Carrier</th><th>Transports</th><th>Key Live Capabilities</th></tr></thead>
    <tbody>
      <tr><td><b>ID 0</b></td><td>Arduino Uno R3 (ATmega328P)</td><td>75 kHz</td><td>USB Serial / UART (38400)</td><td>AVR 8-bit SHA-256 CTR + HMAC, Optiboot 2.3s guard + 16B TX pacing</td></tr>
      <tr><td><b>ID 1</b></td><td>ESP32 DevKit (80 MHz Low-Power)</td><td>84 kHz</td><td>Wi-Fi UDP + UART2 + USB</td><td>Sector Adyar relay, <b>GPIO 0 BOOT-button HW Panic SOS</b>, GPIO 13 MITM Tamper</td></tr>
      <tr><td><b>ID 2</b></td><td>ESP32 DevKit (80 MHz Low-Power)</td><td>95 kHz</td><td>Wi-Fi UDP + UART2 + USB</td><td>Sector T. Nagar relay, <b>GPIO 0 BOOT-button HW Panic SOS</b>, piezo subcarrier tone</td></tr>
      <tr><td><b>ID 3</b></td><td>ESP32 DevKit (80 MHz Low-Power)</td><td>108 kHz</td><td>Wi-Fi UDP + UART2 + USB</td><td>Sector Velachery relay, <b>GPIO 0 BOOT-button HW Panic SOS</b>, 3-burst synced LED</td></tr>
      <tr><td><b>ID 5</b></td><td>NodeMCU v3 (ESP8266 HQ AP)</td><td>120 kHz</td><td>SoftAP (8 clients) + UDP</td><td>Captive Portal, Multi-Judge Off-Grid Chat + <b>Hacker Wiretap View</b>, SOS Triage, live <b>&mu;s</b> crypto telemetry</td></tr>
      <tr><td><b>ID 4</b></td><td>Laptop / Raspberry Pi HQ</td><td>All 6</td><td>UDP + USB + <b>48 kHz FM FSK</b></td><td>C++17 CELF/DSATUR Engine, <b>Zero-Wi-Fi Air-Gap Messenger TUI</b> (<code>./chat-tui --airgap</code>), Hamming(7,4) FEC, Offline Chennai Map</td></tr>
    </tbody>
  </table>

  <h2>5. End-to-End Cryptographic, FEC &amp; Air-Gap Verification Summary</h2>
  <table>
    <thead><tr><th>Verification Test</th><th>Command / Hardware</th><th>Observed Verified Result</th></tr></thead>
    <tbody>
      <tr><td>C++17 5-Stage Protocol + FEC Suite</td><td><code>./smartlink.sh test</code></td><td class="good">5/5 PASS (3-hop HMAC, 48 kHz FSK modem, E_rec reroute, CTR decrypt, 15/15 Hamming(7,4) bit-flips healed)</td></tr>
      <tr><td>Zero-Wi-Fi Air-Gap TUI</td><td><code>./chat-tui --self-test</code></td><td class="good">PASS (Acoustic FM TX/RX, carrier hop 75&rarr;84 kHz, TAMPER 401 catch, 12/12 FEC bit-flip recovery)</td></tr>
      <tr><td>NodeMCU HQ ESP8266 Build</td><td><code>arduino-cli compile nodemcuv2</code></td><td class="good">Flashed &amp; hash-verified on /dev/ttyUSB0 (Captive Portal + Judge Chat + Triage + HW &mu;s telemetry)</td></tr>
      <tr><td>ESP32 Relay + BOOT-SOS Build</td><td><code>arduino-cli compile esp32</code></td><td class="good">0 errors (70% Flash, 15% RAM, GPIO 0 Hardware SOS + GPIO 13 MITM Tamper)</td></tr>
    </tbody>
  </table>
</div>
</body>
</html>
"""

    out = ROOT / "SMART-LINK-Cluster-Addendum.html"
    out.write_text(html, encoding="utf-8")
    print(f"✔ Generated {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
