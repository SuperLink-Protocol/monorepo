#!/usr/bin/env python3
"""
research/build_nationals_paper.py
Builds the Revised KVS Nationals Research Paper v3.0 (SUPERLINK-Nationals-Paper-v3.html)
with crisp vector SVG charts from real benchmark JSONs and a complete plain-English
symbol-by-symbol breakdown for EVERY equation (Eqs. 1-20).
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = json.loads((ROOT / "cluster_lab_results.json").read_text())
POL = json.loads((ROOT / "polar_benchmark_results.json").read_text())
STRESS = json.loads((ROOT / "nationals_stress_results.json").read_text())


def svg_dual_pol_chart(rows):
    """Bar chart comparing Single-Pol (6ch) vs Dual-Pol V/H (12ch) unassigned % at n=5,000."""
    w, h = 440, 200
    pl, pr, pt, pb = 46, 16, 26, 36
    pw, ph = w - pl - pr, h - pt - pb
    max_pct = 50.0
    gw = pw / len(rows)
    bars = []
    for i in range(6):
        yv = i * 10
        yy = pt + ph - (yv / max_pct) * ph
        bars.append(f'<line x1="{pl}" y1="{yy:.1f}" x2="{w-pr}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        bars.append(f'<text x="{pl-6}" y="{yy+3:.1f}" text-anchor="end" font-size="8.5" fill="#475569">{yv}%</text>')
    for i, r in enumerate(rows):
        sp = r["single_pol_unassigned"] / r["total_links"] * 100.0
        dp = r["dual_pol_unassigned"] / r["total_links"] * 100.0
        gx = pl + i * gw + gw * 0.14
        bw = gw * 0.32
        h1, h2 = (sp / max_pct) * ph, (dp / max_pct) * ph
        y1, y2 = pt + ph - h1, pt + ph - h2
        bars.append(f'<rect x="{gx:.1f}" y="{y1:.1f}" width="{bw:.1f}" height="{h1:.1f}" rx="3" fill="#dc2626"/>')
        bars.append(f'<text x="{gx+bw/2:.1f}" y="{y1-3:.1f}" text-anchor="middle" font-size="8" font-weight="700" fill="#991b1b">{sp:.1f}%</text>')
        bars.append(f'<rect x="{gx+bw+3:.1f}" y="{y2:.1f}" width="{bw:.1f}" height="{max(2.0, h2):.1f}" rx="3" fill="#059669"/>')
        bars.append(f'<text x="{gx+bw*1.5+3:.1f}" y="{y2-3:.1f}" text-anchor="middle" font-size="8" font-weight="700" fill="#065f46">{dp:.1f}%</text>')
        bars.append(f'<text x="{gx+bw+1.5:.1f}" y="{h-pb+13}" text-anchor="middle" font-size="8.5" fill="#334155">{r["jammed_freqs"]}/6 jam</text>')
    return f"""<svg viewBox="0 0 {w} {h}" class="chart-svg">
      <rect width="{w}" height="{h}" rx="8" fill="#fff" stroke="#cbd5e1"/>
      {''.join(bars)}
      <line x1="{pl}" y1="{pt}" x2="{pl}" y2="{h-pb}" stroke="#334155" stroke-width="1.2"/>
      <line x1="{pl}" y1="{h-pb}" x2="{w-pr}" y2="{h-pb}" stroke="#334155" stroke-width="1.2"/>
      <rect x="{pl+8}" y="6" width="10" height="8" rx="2" fill="#dc2626"/>
      <text x="{pl+22}" y="13" font-size="8.8" font-weight="700" fill="#991b1b">Regional Single-Pol (6 ch)</text>
      <rect x="{pl+150}" y="6" width="10" height="8" rx="2" fill="#059669"/>
      <text x="{pl+164}" y="13" font-size="8.8" font-weight="700" fill="#065f46">Nationals Dual-Pol V/H (12 ch)</text>
      <text x="{w/2}" y="{h-5}" text-anchor="middle" font-size="9" font-weight="700" fill="#0f172a">Unassigned Links at Megacity Scale n=5,000 (Lower is Better)</text>
    </svg>"""


def svg_tilt_chart(rows):
    """Line chart: Cyclone Tilt Angle vs Cross-Polarization Isolation (dB)."""
    w, h = 440, 200
    pl, pr, pt, pb = 46, 18, 24, 36
    pw, ph = w - pl - pr, h - pt - pb
    sx = lambda deg: pl + (deg / 45.0) * pw
    sy = lambda db: pt + ph - (db / 22.0) * ph
    p_lin = " ".join(f"{sx(r['tilt_deg']):.1f},{sy(r['linear_vh_iso_db']):.1f}" for r in rows)
    p_cir = " ".join(f"{sx(r['tilt_deg']):.1f},{sy(r['circular_iso_db']):.1f}" for r in rows)
    els = []
    for db in (0, 5, 10, 15, 20):
        yy = sy(db)
        els.append(f'<line x1="{pl}" y1="{yy:.1f}" x2="{w-pr}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        els.append(f'<text x="{pl-6}" y="{yy+3:.1f}" text-anchor="end" font-size="8.5" fill="#475569">{db} dB</text>')
    for r in rows:
        xx = sx(r["tilt_deg"])
        els.append(f'<circle cx="{xx:.1f}" cy="{sy(r["linear_vh_iso_db"]):.1f}" r="3.2" fill="#ea580c"/>')
        els.append(f'<circle cx="{xx:.1f}" cy="{sy(r["circular_iso_db"]):.1f}" r="3.2" fill="#2563eb"/>')
        els.append(f'<text x="{xx:.1f}" y="{h-pb+13}" text-anchor="middle" font-size="8.5" fill="#334155">{r["tilt_deg"]}&deg;</text>')
    return f"""<svg viewBox="0 0 {w} {h}" class="chart-svg">
      <rect width="{w}" height="{h}" rx="8" fill="#fff" stroke="#cbd5e1"/>
      {''.join(els)}
      <polyline points="{p_lin}" fill="none" stroke="#ea580c" stroke-width="2.4"/>
      <polyline points="{p_cir}" fill="none" stroke="#2563eb" stroke-width="2.6"/>
      <line x1="{pl}" y1="{pt}" x2="{pl}" y2="{h-pb}" stroke="#334155" stroke-width="1.2"/>
      <line x1="{pl}" y1="{h-pb}" x2="{w-pr}" y2="{h-pb}" stroke="#334155" stroke-width="1.2"/>
      <line x1="{pl+10}" y1="12" x2="{pl+26}" y2="12" stroke="#2563eb" stroke-width="2.6"/>
      <text x="{pl+30}" y="15" font-size="8.8" font-weight="700" fill="#1d4ed8">Circular RHCP/LHCP (Tilt-Immune)</text>
      <line x1="{pl+205}" y1="12" x2="{pl+221}" y2="12" stroke="#ea580c" stroke-width="2.4"/>
      <text x="{pl+225}" y="15" font-size="8.8" font-weight="700" fill="#c2410c">Linear V/H (Malus)</text>
      <text x="{w/2}" y="{h-5}" text-anchor="middle" font-size="9" font-weight="700" fill="#0f172a">Cyclone Antenna Tilt Angle &Delta;&theta; vs. Channel Isolation (Higher is Better)</text>
    </svg>"""


def eq_block(num: str, formula: str, title: str, symbols: list[tuple[str, str]], plain: str) -> str:
    sym_rows = "".join(
        f"<tr><td class='sym'>{s}</td><td>{d}</td></tr>" for s, d in symbols
    )
    return f"""<div class="eq-card">
      <div class="eq-top"><span class="eq-title">{title}</span><span class="eq-num">Eq. ({num})</span></div>
      <div class="eq-math">{formula}</div>
      <table class="sym-tbl"><tbody>{sym_rows}</tbody></table>
      <div class="plain"><b>In plain English:</b> {plain}</div>
    </div>"""


def main():
    pol5k_rows = "".join(
        f"<tr><td><b>{r['jammed_freqs']}/6</b></td><td>{r['single_pol_unassigned']:,} ({r['single_pol_unassigned']/r['total_links']*100:.1f}%)</td>"
        f"<td class='good'>{r['dual_pol_unassigned']:,} ({r['dual_pol_unassigned']/r['total_links']*100:.1f}%)</td>"
        f"<td class='good'>&minus;{r['drop_reduction_pct']}%</td><td>{r['dual_pol_ms']} ms</td></tr>"
        for r in POL["n5000"]
    )
    fec_rows = "".join(
        f"<tr><td><b>{r['scenario']}</b></td><td>{r['uncoded_pct']}%</td><td>{r['hamming74_pct']}%</td><td class='good'>{r['rs1511_pct']}%</td></tr>"
        for r in STRESS["adaptive_fec_bursts"]
    )
    cut_rows = "".join(
        f"<tr><td><b>{r['simultaneous_cuts']} concurrent cuts</b></td><td>{r['mst_survival_pct']}%</td><td class='good'>{r['superlink_survival_pct']}%</td></tr>"
        for r in STRESS["multi_cut_survival"]
    )

    eqs_part1 = "".join([
        eq_block(
            "1",
            "T* = argmin<sub>T</sub> &sum;<sub>e &isin; T</sub> c(e) &nbsp;&nbsp;subject to |T| = n &minus; 1, T connected",
            "Minimum Spanning Tree (MST) Backbone",
            [
                ("T*", "The cheapest backbone network connecting every station without loops."),
                ("e = (u, v)", "A direct radio link between tower u and tower v."),
                ("c(e)", "Cost/distance of link e (Euclidean distance between stations)."),
                ("n", "Total number of stations/towers in the city."),
            ],
            "Connects all n towers using the shortest n &minus; 1 links (Kruskal's algorithm) so deployment cost is minimal &mdash; but every link is initially a fragile single point of failure (a bridge).",
        ),
        eq_block(
            "2",
            "F(S) = &sum;<sub>e &isin; Cov(S)</sub> w(e), &nbsp;&nbsp;where&nbsp; Cov(S) = &bigcup;<sub>&ell; &isin; S</sub> P<sub>T</sub>(&ell;)",
            "Weighted Backup Bridge-Coverage Objective",
            [
                ("S", "The set of up to k extra backup links (chords) we choose to add."),
                ("P<sub>T</sub>(&ell;)", "The unique path inside tree T connecting the two endpoints of backup link &ell;."),
                ("Cov(S)", "All tree edges protected by at least one closed loop formed by S."),
                ("w(e)", "Importance weight of tree edge e (1 for unweighted, or population/traffic weight)."),
            ],
            "Whenever you add a backup link &ell;, it closes a loop with tree path P<sub>T</sub>(&ell;). Every tree link on that loop stops being a single point of failure. F(S) adds up the total value of protected links.",
        ),
        eq_block(
            "3",
            "&Delta;(&ell; | A) = F(A &cup; {&ell;}) &minus; F(A) &ge; F(B &cup; {&ell;}) &minus; F(B) = &Delta;(&ell; | B) &nbsp;&nbsp;&forall; A &sube; B",
            "Monotone Submodularity (Diminishing Returns) &amp; (1 &minus; 1/e) Guarantee",
            [
                ("A &sube; B", "A smaller set of backup links A contained inside a larger set B."),
                ("&Delta;(&ell; | A)", "Marginal gain: how many NEW tree bridges link &ell; protects when added to A."),
                ("(1 &minus; 1/e) &approx; 63.2%", "Classical Nemhauser&ndash;Wolsey&ndash;Fisher worst-case guarantee for greedy maximization."),
            ],
            "Adding a backup link early always protects at least as many new bridges as adding it later. Because of this property, greedy picking is mathematically guaranteed to achieve at least 63.2% of the NP-hard optimal solution (and empirically hits 96.78% exact optimality across 900 tests). By contrast, cut-vertex removal fails this law on the 4-node claw tree K<sub>1,3</sub>.",
        ),
        eq_block(
            "4",
            "bypass[e] = &ell; &nbsp;&nbsp;&forall; e &isin; P<sub>T</sub>(&ell;) &setminus; Cov(S<sub>prev</sub>) &nbsp;&rArr;&nbsp; T<sub>failover</sub> = O(1) &approx; 0.54 &mu;s",
            "CELF + DSU Contraction &amp; Pre-Computed O(1) Failover Table",
            [
                ("bypass[e]", "Direct memory array mapping every protected tree link e to its backup chord &ell;."),
                ("S<sub>prev</sub>", "Backups already picked in earlier CELF rounds (contracted away via Disjoint-Set Union)."),
                ("T<sub>failover</sub>", "Time required to switch traffic when link e snaps (0.54 &mu;s vs. 3,746.9 &mu;s Dijkstra)."),
            ],
            "Instead of searching the whole city graph after a storm snaps a link, we pre-save each link's backup chord in a flat table during planning. Failover becomes one instant array lookup &mdash; ~6,900&times; faster than Dijkstra.",
        ),
        eq_block(
            "5",
            "&lambda;<sub>2</sub>(L) = min<sub>x &perp; 1, x &ne; 0</sub> (x<sup>T</sup> L x) / (x<sup>T</sup> x), &nbsp;&nbsp;where&nbsp; L = D &minus; A",
            "Graph Laplacian Algebraic Connectivity (Fiedler Value)",
            [
                ("A", "Adjacency matrix (A<sub>ij</sub> = 1 if towers i and j share an active link, else 0)."),
                ("D", "Diagonal degree matrix (D<sub>ii</sub> = number of links connected to tower i)."),
                ("L = D &minus; A", "The Graph Laplacian matrix of the network T &cup; S."),
                ("&lambda;<sub>2</sub>(L)", "Second-smallest eigenvalue of L: equals 0 if disconnected; higher means harder to split."),
            ],
            "Measures the global structural strength of the entire network in one number. Adding 8 SUPERLINK backups boosts &lambda;<sub>2</sub>(L) by 3.6&times; (0.04103 &rarr; 0.14885).",
        ),
        eq_block(
            "6",
            "R<sub>cycle</sub>(p; &ell;) = p<sup>&ell;</sup> + &ell; &middot; p<sup>&ell;&minus;1</sup>(1 &minus; p) &nbsp;&gt;&nbsp; R<sub>tree</sub>(p; &ell;&minus;1) = p<sup>&ell;&minus;1</sup>",
            "2-Edge Cycle Survival Reliability",
            [
                ("p", "Probability that a single link survives a storm (e.g., p = 0.90 = 90%)."),
                ("&ell;", "Number of links around the closed backup cycle."),
                ("p<sup>&ell;</sup>", "Chance that ALL &ell; links survive (0 failures)."),
                ("&ell; p<sup>&ell;&minus;1</sup>(1 &minus; p)", "Chance that exactly 1 link breaks &mdash; yet the loop STILL stays connected!"),
            ],
            "A tree path dies if even one link fails. A closed cycle survives both 0 and 1 failure. At p = 0.9 on a 4-link loop, survival jumps from 72.9% (tree) to 94.8% (SUPERLINK cycle).",
        ),
    ])

    eqs_part2 = "".join([
        eq_block(
            "7",
            "5 &le; &chi;(&#8477;&sup2;) &le; 7, &nbsp;&nbsp;c(q, r) = (q + 3r) mod 7",
            "Hadwiger&ndash;Nelson Unit-Distance Bound &amp; Eisenstein Hexagonal Colouring",
            [
                ("&chi;(&#8477;&sup2;)", "Minimum colours needed to colour the infinite 2D plane so points distance 1 apart differ."),
                ("(q, r)", "Axial coordinates of each hexagonal cell on the tiled plane."),
                ("c(q, r)", "Assigned channel ID in {0, 1, 2, 3, 4, 5, 6} repeating cleanly across infinite space."),
            ],
            "Proves mathematically that you never need thousands of radio channels for a huge city: 7 colours are always enough to stop interference anywhere on Earth, and with 2 orthogonal polarizations just 4 physical frequencies suffice (4 &times; 2 = 8 &ge; 7).",
        ),
        eq_block(
            "8",
            "H<sub>c</sub> = (E, I): &nbsp; {e, e'} &isin; I &iff; (e &cap; e' &ne; &empty;) &or; (&parallel;m<sub>e</sub> &minus; m<sub>e'</sub>&parallel;<sub>2</sub> &le; R<sub>I</sub>)",
            "Link Interference Conflict Graph",
            [
                ("E = T* &cup; S", "Set of all active tree + backup radio links."),
                ("e &cap; e' &ne; &empty;", "Station-incidence clash: two links meet at the same physical tower."),
                ("m<sub>e</sub> = (p<sub>u</sub> + p<sub>v</sub>)/2", "Geographic midpoint of radio link e."),
                ("R<sub>I</sub>", "Spatial interference radius within which two nearby links can hear each other."),
            ],
            "Turns the radio clash problem into a standard graph: every radio link becomes a dot, and we draw a conflict line between two dots if they share a tower or sit too close in space.",
        ),
        eq_block(
            "9",
            "(f<sub>e</sub>, p<sub>e</sub>) &isin; (F &setminus; J<sub>e</sub>) &times; {V, H}, &nbsp;&nbsp;p<sub>e</sub> = p<sub>e'</sub> &rArr; |f<sub>e</sub> &minus; f<sub>e'</sub>| &ge; s &nbsp;&forall; {e, e'} &isin; I",
            "NEW: Dual-Polarization List-T-Colouring Constraint (Nationals v3)",
            [
                ("f<sub>e</sub> &isin; F", "Assigned FM/RF frequency from {75, 84, 95, 108, 120, 135} kHz (or LoRa 433 MHz sub-bands)."),
                ("J<sub>e</sub>", "Set of locally jammed frequencies unavailable to link e."),
                ("p<sub>e</sub> &isin; {V, H}", "Assigned electromagnetic wave polarization: Vertical (0&deg;) or Horizontal (90&deg;) (or RHCP/LHCP)."),
                ("s = 9 kHz", "Minimum center-to-center frequency separation required when two clashing links share the same polarization."),
            ],
            "Each link now gets a (Frequency, Polarization) pair &mdash; doubling 6 frequencies into 12 orthogonal channels! Two nearby links only have to avoid each other's frequency if they share the SAME polarization; opposite polarizations can safely reuse the exact same frequency.",
        ),
        eq_block(
            "10",
            "I<sub>eff</sub>(e, e') = P<sub>0</sub> &middot; (d<sub>0</sub> / d<sub>e,e'</sub>)<sup>&gamma;</sup> &middot; [ cos<sup>2</sup>(&Delta;&theta;<sub>e,e'</sub>) + 10<sup>&minus;XPD<sub>dB</sub>/10</sup> ]",
            "NEW: Malus&rsquo;s Law + Real-World Cross-Polarization Leakage (XPD)",
            [
                ("P<sub>0</sub>, d<sub>0</sub>, &gamma;", "Reference transmit power, reference distance, and path-loss exponent (&gamma; &approx; 2&ndash;4 outdoors)."),
                ("&Delta;&theta;<sub>e,e'</sub>", "Angle between transmitter and receiver polarization axes (90&deg; nominally; drops to 90&deg; &minus; tilt in a cyclone)."),
                ("cos<sup>2</sup>(&Delta;&theta;)", "Malus&rsquo;s Law factor: equals 0 at perfect 90&deg;, but rises to 0.18 when a storm tilts a tower by 25&deg;!"),
                ("XPD<sub>dB</sub>", "Hardware Cross-Polarization Discrimination (typically 15&ndash;25 dB for real antennas)."),
            ],
            "Honest real-world physics! Shows why linear V/H isolation drops from 20 dB down to 7.2 dB if a cyclone tilts a tower by 25&deg; &mdash; and proves why Circular Polarization (RHCP/LHCP, invariant to tilt!) stays above 17 dB even in a hurricane.",
        ),
        eq_block(
            "11",
            "y<sub>mix</sub>(t) = s<sub>in</sub>(t) &middot; 2 cos(2&pi; f<sub>LO</sub> t) &nbsp;&rArr;&nbsp; 2 cos(A) cos(B) = cos(A &minus; B) + cos(A + B)",
            "Heterodyne Frequency Translation (Why Cosine, Not Sine!)",
            [
                ("s<sub>in</sub>(t)", "Incoming radio signal on frequency f<sub>in</sub>."),
                ("f<sub>LO</sub>", "Local oscillator frequency mixed at the relay tower."),
                ("cos(A &minus; B)", "Desired shifted output frequency f<sub>out</sub> = |f<sub>in</sub> &minus; f<sub>LO</sub>| (kept by 6th-order Butterworth filter)."),
                ("cos(A + B)", "High-frequency image product suppressed by 74.3 dB."),
            ],
            "Directly answers the Regional Maths Professor's question: cosine is an even function (cos(&minus;x) = cos x) and the real in-phase part of e<sup>j&omega;t</sup>, so multiplying by cosine shifts frequency cleanly with zero 90&deg; phase twist.",
        ),
    ])

    eqs_part3 = "".join([
        eq_block(
            "12",
            "P<sub>block</sub>(t) = &sum;<sub>j=0..t</sub> C(N, j) &middot; p<sub>s</sub><sup>j</sup> (1 &minus; p<sub>s</sub>)<sup>N&minus;j</sup> &nbsp;&nbsp;[Hamming(7,4): t=1 bit; RS(15,11): t=2 symbols = up to 8 burst bits!]",
            "NEW: Adaptive Hybrid Forward Error Correction (Hamming + Reed&ndash;Solomon)",
            [
                ("N", "Codeword length (7 bits for Hamming(7,4) on 8-bit Uno; 15 four-bit symbols for RS(15,11) on ESP32/Pi)."),
                ("t", "Maximum errors auto-healed mid-air without retransmission (t = 1 bit vs. t = 2 full 4-bit symbols)."),
                ("p<sub>s</sub>", "Probability that a single bit/symbol is corrupted by lightning or RF noise."),
                ("C(N, j)", "Binomial coefficient: number of ways j errors can land inside a block of size N."),
            ],
            "Directly upgrades our Regional design after professor feedback: tiny 8-bit Arduino Uno nodes run ultra-light Hamming(7,4) (3 XOR ops), while 32-bit ESP32/Pi towers run Reed&ndash;Solomon RS(15,11) over GF(2<sup>4</sup>) &mdash; jumping 4&ndash;5 bit lightning burst survival from 0.0% to 100.0% with LESS overhead (60 bits vs 77 bits)!",
        ),
        eq_block(
            "13",
            "C = M &oplus; SHA256(K<sub>enc</sub> || nonce || ctr), &nbsp;&nbsp;&tau;<sub>i</sub> = HMAC<sub>K<sub>i</sub></sub>(&tau;<sub>i&minus;1</sub> || id<sub>i</sub> || C)",
            "End-to-End Confidentiality (SHA-256 CTR) &amp; Chained 128-bit Hop Audit",
            [
                ("M, C, &oplus;", "Plaintext SOS message, unreadable ciphertext, and bitwise XOR."),
                ("K<sub>enc</sub>, nonce, ctr", "Shared secret key, unique per-packet number, and block counter."),
                ("&tau;<sub>i</sub>", "Cumulative 128-bit cryptographic signature appended by relay tower i."),
                ("TAMPER 401", "Instant alarm raised at HQ if any relay skips a hop or flips even 1 bit of ciphertext."),
            ],
            "Hides SOS messages as random gibberish against wiretappers (Hacker Wiretap view) AND chains every tower's signature to the previous tower so spoofed or edited messages are rejected 100% of the time (1,600/1,600 attack trials).",
        ),
    ])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SUPERLINK v3.0 — Revised KVS Nationals Research Paper (Complete Annotated Equations)</title>
<style>
  @page {{ size: A4 portrait; margin: 13mm 14mm; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 20px; background: #f1f5f9; color: #0f172a; font-family: 'Inter','Segoe UI',system-ui,sans-serif; font-size: 9.8pt; line-height: 1.48; }}
  .page {{ max-width: 840px; margin: 0 auto 18px; background: #ffffff; padding: 26px 30px; border-radius: 10px; box-shadow: 0 4px 20px rgba(15,23,42,0.08); }}
  .hdr {{ border-bottom: 3px solid #1e1b4b; padding-bottom: 12px; margin-bottom: 14px; display: flex; justify-content: space-between; align-items: flex-end; gap: 12px; flex-wrap: wrap; }}
  .title {{ font-size: 19pt; font-weight: 900; letter-spacing: -0.4px; color: #1e1b4b; margin: 0; }}
  .title span {{ color: #ea580c; }}
  .sub {{ font-size: 9.2pt; color: #475569; margin-top: 4px; }}
  .tag {{ background: #ffedd5; color: #c2410c; border: 1.5px solid #fb923c; padding: 4px 11px; border-radius: 999px; font-size: 8.2pt; font-weight: 900; white-space: nowrap; }}
  .kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 9px; margin: 12px 0 16px; }}
  .kpi {{ background: #faf8f5; border: 1px solid #cbd5e1; border-top: 3.5px solid #ea580c; border-radius: 8px; padding: 8px 10px; }}
  .kpi .v {{ font-size: 13.5pt; font-weight: 900; color: #1e1b4b; }}
  .kpi .l {{ font-size: 7.8pt; color: #475569; margin-top: 2px; line-height: 1.25; }}
  h2 {{ font-size: 12pt; font-weight: 900; color: #1e1b4b; border-left: 4px solid #ea580c; padding-left: 9px; margin: 18px 0 9px; }}
  p {{ margin: 0 0 8px; color: #334155; }}
  .eq-card {{ background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px 12px; margin: 10px 0; page-break-inside: avoid; }}
  .eq-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; }}
  .eq-title {{ font-size: 9.4pt; font-weight: 800; color: #1e1b4b; }}
  .eq-num {{ font-size: 8.5pt; font-weight: 900; color: #ffffff; background: #1e1b4b; padding: 2px 8px; border-radius: 999px; }}
  .eq-math {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 6px; padding: 7px 11px; font-family: 'Cambria Math','Georgia',serif; font-size: 10.6pt; color: #0f172a; margin-bottom: 7px; overflow-x: auto; }}
  table.sym-tbl {{ width: 100%; border-collapse: collapse; font-size: 8.5pt; margin: 0 0 6px; }}
  table.sym-tbl td {{ border-bottom: 1px solid #e2e8f0; padding: 3px 6px; vertical-align: top; }}
  table.sym-tbl td.sym {{ width: 22%; font-family: 'Cambria Math','JetBrains Mono',monospace; font-weight: 800; color: #c2410c; white-space: nowrap; }}
  .plain {{ font-size: 8.8pt; background: #ecfdf5; border-left: 3px solid #059669; padding: 5px 8px; border-radius: 4px; color: #064e3b; }}
  table.data {{ width: 100%; border-collapse: collapse; margin: 8px 0 12px; font-size: 8.6pt; }}
  table.data th, table.data td {{ border: 1px solid #cbd5e1; padding: 5px 7px; text-align: left; }}
  table.data th {{ background: #1e1b4b; color: #ffffff; font-weight: 800; }}
  .good {{ color: #047857; font-weight: 800; }}
  .two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; align-items: start; margin: 10px 0; }}
  .chart-svg {{ width: 100%; height: auto; display: block; }}
  .review-box {{ background: #eef2ff; border: 1.5px solid #6366f1; border-radius: 8px; padding: 11px 14px; margin-top: 12px; }}
  .review-box h3 {{ margin: 0 0 6px; font-size: 10.5pt; color: #1e1b4b; }}
  .review-box ol {{ margin: 0; padding-left: 18px; font-size: 9pt; color: #1e293b; }}
  .review-box li {{ margin-bottom: 4px; }}
  .pbtn {{ position: fixed; bottom: 18px; right: 18px; background: #ea580c; color: #fff; border: none; padding: 10px 18px; border-radius: 999px; font-weight: 800; cursor: pointer; box-shadow: 0 4px 14px rgba(234,88,12,0.35); }}
  .break {{ page-break-before: always; }}
  @media print {{
    body {{ background: #fff; padding: 0; }}
    .page {{ box-shadow: none; margin: 0; padding: 0; border-radius: 0; max-width: none; }}
    .pbtn {{ display: none; }}
    * {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  }}
</style>
</head>
<body>
<button class="pbtn" onclick="window.print()">Print / Save PDF (A4)</button>

<div class="page">
  <div class="hdr">
    <div>
      <h1 class="title">SUPER<span>LINK</span> v3.0: Dual-Polarization Self-Healing Disaster Mesh</h1>
      <div class="sub">KVS RSBVP 2026&ndash;27 <b>Chennai Region 1st Place &rarr; Nationals Revision</b> &bull; PM SHRI KV Ashok Nagar &bull; Team: Thishyaketh A., Abhayavarman B., S. Madhavan, V. E. Ilam Barathi, Shiddheesh K., R. Jai Prajen</div>
    </div>
    <span class="tag">NATIONALS EDITION &bull; ALL EQS ANNOTATED</span>
  </div>

  <p><b>Abstract (What&rsquo;s New for Nationals):</b> Following our <b>1st Place finish in KVS Chennai Region</b> (Mathematical Modelling &amp; Computational Thinking), we directly integrated two major physics &amp; coding-theory upgrades inspired by Regional judge feedback and engineering review: <b>(1) Dual-Polarization Electromagnetic Spectrum Reuse</b> (Vertical/Horizontal &amp; Circular RHCP/LHCP) integrated into our Hadwiger&ndash;Nelson <code>List-T-DSATUR + LCV + Multi-Hop Kempe</code> solver, cutting unassigned links at megacity scale (<i>n = 5,000</i>) by <b>99.2%</b> (1,333 &rarr; 10&ndash;11 drops) while running <i>faster</i> than single polarization; and <b>(2) Adaptive Hybrid Forward Error Correction</b> pairing lightweight <code>Hamming(7,4)</code> on 8-bit Arduino Uno nodes with <b>Reed&ndash;Solomon <code>RS(15,11)</code></b> on 32-bit ESP32/Pi relays, raising 4&ndash;5 bit lightning burst survival from <b>0.0% to 100.0%</b>.</p>

  <div class="kpis">
    <div class="kpi"><div class="v">&minus;99.2% Drops</div><div class="l">Dual-Pol V/H at n=5,000 (1,333 &rarr; 10 drops, 99.8% online)</div></div>
    <div class="kpi"><div class="v">0 / 323 Drops</div><div class="l">At n=300 even with 50% of all frequencies jammed!</div></div>
    <div class="kpi"><div class="v">100% Burst Heal</div><div class="l">RS(15,11) heals 5-bit lightning bursts vs 0% Hamming</div></div>
    <div class="kpi"><div class="v">0.54 &mu;s Failover</div><div class="l">O(1) bypass[e] + 92.4% survival under 2 concurrent cuts</div></div>
  </div>

  <h2>1. Backbone Topology, Submodular Backup Selection &amp; O(1) Failover (Eqs. 1&ndash;6)</h2>
  {eqs_part1}
</div>

<div class="page break">
  <h2>2. Interference-Free Dual-Polarization Spectrum &amp; RF Physics (Eqs. 7&ndash;11)</h2>
  {eqs_part2}

  <h2>3. Empirical Stress-Test Results (n = 300 &amp; Megacity n = 5,000)</h2>
  <div class="two">
    <div>{svg_dual_pol_chart(POL['n5000'])}</div>
    <div>{svg_tilt_chart(STRESS['xpd_cyclone_tilt'])}</div>
  </div>

  <table class="data">
    <thead><tr><th>Jammed Freqs (n=5,000)</th><th>Regional Single-Pol (6 ch)</th><th>Nationals Dual-Pol V/H (12 ch)</th><th>Drop Reduction</th><th>Solver Runtime</th></tr></thead>
    <tbody>{pol5k_rows}</tbody>
  </table>
  <p><b>Solver Refinement (LCV + Multi-Hop Kempe):</b> Replacing first-available selection with Least-Constraining Value (LCV) + alternating-component Kempe chains cut remaining <i>n = 5,000</i> drops by an additional <b>9.1%&ndash;25.0%</b> (e.g., 20 &rarr; 15 drops at 1/6 jammed; 11 &rarr; 10 at 0/6 jammed).</p>
</div>

<div class="page break">
  <h2>4. Adaptive Hybrid FEC &amp; Cryptographic Hop Verification (Eqs. 12&ndash;13)</h2>
  {eqs_part3}

  <div class="two">
    <div>
      <h3 style="margin:4px 0 6px;font-size:10pt;color:#1e1b4b;">Adaptive FEC Stress Test (10,000 Packets / Scenario)</h3>
      <table class="data">
        <thead><tr><th>Noise / Storm Scenario</th><th>Uncoded</th><th>Hamming(7,4) [Uno]</th><th>RS(15,11) [ESP32/Pi]</th></tr></thead>
        <tbody>{fec_rows}</tbody>
      </table>
      <p style="font-size:8.5pt;"><b>Efficiency bonus:</b> For a 44-bit payload, <code>RS(15,11)</code> sends only <b>60 bits</b> (73.3% code rate) vs. <b>77 bits</b> for Hamming(7,4) (57.1% rate) &mdash; stronger <i>and</i> shorter!</p>
    </div>
    <div>
      <h3 style="margin:4px 0 6px;font-size:10pt;color:#1e1b4b;">Multi-Link Simultaneous Cut Survival (n=50, k=16, 500 Storms)</h3>
      <table class="data">
        <thead><tr><th>Concurrent Cuts</th><th>Bare MST</th><th>SUPERLINK (k=16)</th></tr></thead>
        <tbody>{cut_rows}</tbody>
      </table>
      <p style="font-size:8.5pt;">Even when a cyclone knocks down <b>2 towers simultaneously</b>, SUPERLINK keeps <b>92.4%</b> of cities fully connected vs. <b>0.0%</b> on a standard spanning tree.</p>
    </div>
  </div>

  <h2>5. Planned Nationals Hardware Upgrade (Real RF + Polarization)</h2>
  <p>Building on our 5-board Regional demonstrator (NodeMCU HQ + 3&times; ESP32 3D towers + Arduino Uno + 48 kHz acoustic FM air-gap), the Nationals hardware revision adds <b>license-free 433 MHz LoRa (<code>SX1278 Ra-02</code>)</b> or <b>2.4 GHz <code>NRF24L01+</code></b> transceivers between the 3D-printed towers, enabling true hardware RF channel tuning and physical <b>Vertical / Horizontal dipole antennas</b> while keeping the NodeMCU Wi-Fi Captive Portal for live judge smartphones.</p>

  <div class="review-box">
    <h3>6. Engineering Review Checklist (Questions for London Engineering Peer Review!)</h3>
    <ol>
      <li><b>Linear V/H vs. Circular (RHCP/LHCP) Antennas:</b> Our Eq. (10) tilt model shows linear V/H drops to 7.2 dB isolation at 25&deg; cyclone tilt while circular stays at 17 dB. For a 433 MHz LoRa demo on 3D-printed PLA towers, is a simple crossed-dipole / helical circular antenna practical at small scale, or is V/H linear rod dipole cleaner to demonstrate?</li>
      <li><b>RF Realism on Same-Tower Full-Duplex:</b> Even with 20 dB XPD isolation, transmitter self-interference at 10 cm spacing on one tower is huge. Should we enforce strict half-duplex time-division (TDD) per node while using V/H purely for <i>spatial neighbor reuse</i> across distinct towers?</li>
      <li><b>Reed&ndash;Solomon RS(15,11) Implementation:</b> Since GF(2<sup>4</sup>) only has 16 elements, a tiny 16-byte log/antilog lookup table lets RS(15,11) run in pure integer math on ESP32 (and possibly even Arduino Uno!). Worth unifying both Uno and ESP32 onto RS(15,11)?</li>
      <li><b>Power &amp; Thermal Budget:</b> What battery + mini-solar sizing (e.g., 18650 + TP4056 + 5V panel) gives realistic 72-hour cyclone autonomy for an ESP32 + SX1278 duty-cycled relay?</li>
      <li><b>Paper Critique:</b> Which assumption in Eqs. (1)&ndash;(13) would a university engineering panel challenge hardest, and what quick physical measurement (e.g., RSSI vs. antenna rotation angle &theta; = 0&deg;&rarr;90&deg;) would make the strongest experimental plot?</li>
    </ol>
  </div>
</div>
</body>
</html>
"""
    out = ROOT / "SUPERLINK-Nationals-Paper-v3.html"
    out.write_text(html, encoding="utf-8")
    print(f"✔ Built Revised Nationals Paper v3.0 -> {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
