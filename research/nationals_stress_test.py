#!/usr/bin/env python3
"""
SUPERLINK — KVS Nationals Deep Stress-Test & Algorithm Improvement Lab
Tests 4 Nationals-grade upgrades on real topology data:
  1. Baseline Dual-Pol DSATUR vs. Improved LCV + Full Kempe-Chain Dual-Pol DSATUR (n=300 & n=5,000)
  2. Realistic Cyclone Tilt & Cross-Polarization Leakage (XPD, Malus's Law Eq. 19)
  3. Adaptive Hybrid FEC: Uncoded vs. Hamming(7,4) vs. Reed-Solomon RS(15,11) under burst noise (Eq. 20)
  4. Multi-Link Simultaneous Storm Knockout Monte Carlo (1..4 concurrent cuts, 500 trials)
"""
import heapq
import json
import math
import random
import time
from collections import deque
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import smartlink_cluster_lab as lab
import polar_benchmark as pb

CARRIERS = lab.CARRIERS
SPACING = lab.SPACING


def color_dsatur_improved(conf, allowed_per_link, dual_pol: bool):
    """
    UPGRADED SOLVER (Nationals v3):
      - Heap-backed Minimum Remaining Values (List-T-DSATUR)
      - Least-Constraining Value (LCV) channel selection: picks the (freq, pol) that blocks
        the FEWEST uncolored neighbors (naturally balances V/H polarizations!)
      - Multi-hop Kempe-Chain alternating-component swap when a link hits 0 choices
    """
    t0 = time.perf_counter()
    m = len(conf)
    col = [-1] * m
    done = [False] * m

    avail = [list(a) for a in allowed_per_link]
    deg = [len(conf[i]) for i in range(m)]
    heap = [(len(avail[i]), -deg[i], i) for i in range(m)]
    heapq.heapify(heap)

    # Precompute allowed sets for O(1) Kempe validity checks
    allowed_sets = [set(a) for a in allowed_per_link]

    def assign_link(u, c):
        col[u] = c
        for nb in conf[u]:
            if not done[nb]:
                old_len = len(avail[nb])
                new_av = [ac for ac in avail[nb] if not pb.conflicts_channel(ac, c, dual_pol)]
                if len(new_av) != old_len:
                    avail[nb] = new_av
                    heapq.heappush(heap, (len(new_av), -deg[nb], nb))

    def try_kempe_chain(u):
        # Try 1-step local recolor first (fast path)
        for c in allowed_per_link[u]:
            blockers = [nb for nb in conf[u] if col[nb] >= 0 and pb.conflicts_channel(c, col[nb], dual_pol)]
            if len(blockers) == 1:
                nb = blockers[0]
                old_c = col[nb]
                col[nb] = -1
                alt = [
                    ac for ac in allowed_per_link[nb]
                    if ac != old_c and not pb.conflicts_channel(ac, c, dual_pol)
                    and all(col[x] < 0 or not pb.conflicts_channel(ac, col[x], dual_pol) for x in conf[nb])
                ]
                if alt:
                    col[nb] = alt[0]
                    assign_link(u, c)
                    return True
                col[nb] = old_c

        # Try true multi-node Kempe chain swap between two colors (c_target, c_alt)
        # Only works cleanly when all neighbors with c_target are strictly same-color (exact conflict)
        for c_target in allowed_per_link[u]:
            blockers = [nb for nb in conf[u] if col[nb] >= 0 and pb.conflicts_channel(c_target, col[nb], dual_pol)]
            if not blockers or len(blockers) > 2:
                continue
            # Ensure all blockers actually hold c_target (same frequency & pol)
            if any(col[b] != c_target for b in blockers):
                continue
            for c_alt in allowed_per_link[u]:
                if c_alt == c_target or pb.conflicts_channel(c_target, c_alt, dual_pol):
                    continue
                # BFS alternating (c_target, c_alt) component starting from blockers
                comp = set(blockers)
                q = deque(blockers)
                valid_swap = True
                while q and valid_swap:
                    curr = q.popleft()
                    want = c_alt if col[curr] == c_target else c_target
                    if want not in allowed_sets[curr]:
                        valid_swap = False
                        break
                    for nxt in conf[curr]:
                        if nxt == u:
                            if want == c_target:
                                valid_swap = False
                                break
                            continue
                        if col[nxt] < 0:
                            continue
                        if nxt not in comp:
                            if col[nxt] == want:
                                comp.add(nxt)
                                q.append(nxt)
                            elif pb.conflicts_channel(want, col[nxt], dual_pol):
                                valid_swap = False
                                break
                    if len(comp) > 24:
                        valid_swap = False
                        break
                if valid_swap:
                    for node in comp:
                        col[node] = c_alt if col[node] == c_target else c_target
                    assign_link(u, c_target)
                    return True
        return False

    while heap:
        rem, _, u = heapq.heappop(heap)
        if done[u] or rem != len(avail[u]):
            continue
        done[u] = True
        if avail[u]:
            if len(avail[u]) == 1:
                best_c = avail[u][0]
            else:
                # Least-Constraining Value (LCV): pick color causing fewest eliminations on uncolored neighbors
                best_c = avail[u][0]
                best_cost = 10**9
                for c in avail[u]:
                    cost = 0
                    for nb in conf[u]:
                        if not done[nb]:
                            for ac in avail[nb]:
                                if pb.conflicts_channel(ac, c, dual_pol):
                                    cost += 1
                    if cost < best_cost:
                        best_cost = cost
                        best_c = c
                        if cost == 0:
                            break
            assign_link(u, best_c)
        else:
            try_kempe_chain(u)

    ms = (time.perf_counter() - t0) * 1000.0
    unassigned = sum(1 for x in col if x < 0)
    v_cnt = sum(1 for x in col if x >= 0 and x % 2 == 0) if dual_pol else 0
    h_cnt = sum(1 for x in col if x >= 0 and x % 2 == 1) if dual_pol else 0
    return unassigned, round(ms, 2), v_cnt, h_cnt


def test_improved_vs_baseline():
    print("\n=== TEST 1: Baseline Dual-Pol vs. Improved LCV + Multi-Hop Kempe Dual-Pol (n=5,000) ===")
    pts = lab.generate_stations(5000, 42)
    cand = lab.build_candidate_graph(pts)
    tree, nontree = lab.kruskal_mst(5000, cand)
    chosen, _, _, _, _, _ = lab.greedy_celf_dsu(5000, tree, nontree, 32)
    active = [(u, v) for u, v, _ in tree] + chosen
    conf = pb.build_conflict_graph_fast(pts, active, r_int=0.025)

    results = []
    for n_jam in (0, 1, 2, 3, 4):
        allowed_dual = []
        for idx in range(len(active)):
            jam_set = {(idx * 2 + j) % len(CARRIERS) for j in range(n_jam)}
            surv = [f for f in range(len(CARRIERS)) if f not in jam_set]
            allowed_dual.append([c for f in surv for c in (2 * f, 2 * f + 1)])
        u_base, ms_base, vb, hb = pb.color_dsatur_fast(conf, allowed_dual, dual_pol=True)
        u_imp, ms_imp, vi, hi = color_dsatur_improved(conf, allowed_dual, dual_pol=True)
        extra_gain = ((u_base - u_imp) / max(1, u_base)) * 100.0 if u_base > 0 else 0.0
        print(f"  {n_jam}/6 jammed | Baseline Dual-Pol: {u_base:>4} drops ({ms_base:>5.1f}ms) | LCV+Kempe v3: {u_imp:>4} drops ({ms_imp:>5.1f}ms) [V:{vi}/H:{hi}] | Extra Cut: -{extra_gain:.1f}%")
        results.append({
            "jammed": n_jam,
            "total_links": len(active),
            "baseline_dual_drops": u_base,
            "baseline_ms": ms_base,
            "v3_lcv_kempe_drops": u_imp,
            "v3_ms": ms_imp,
            "v_links": vi,
            "h_links": hi,
            "extra_drop_reduction_pct": round(extra_gain, 1),
        })
    return results


def test_xpd_cyclone_tilt():
    """Eq. 19: Effective cross-pol leakage vs antenna tilt angle (Linear V/H vs Circular RHCP/LHCP)."""
    print("\n=== TEST 2: Cyclone Antenna Tilt & XPD Isolation (Malus's Law Eq. 19, XPD_base = 20 dB) ===")
    xpd_lin = 10 ** (-20.0 / 10.0)  # 0.01 (1% base hardware leakage = 20 dB isolation)
    rows = []
    for tilt_deg in (0, 5, 10, 15, 25, 35, 45):
        # Orthogonal linear pol has nominal angle 90 deg; cyclone tilts it by tilt_deg -> angle = 90 - tilt_deg
        rad = math.radians(90.0 - tilt_deg)
        leak_vh = (math.cos(rad) ** 2) + xpd_lin
        iso_vh_db = -10.0 * math.log10(min(1.0, leak_vh))
        # Circular polarization (RHCP vs LHCP) is invariant to axial rotation tilt_deg!
        # Only mild rain ellipticity degradation modeled (~0.0005 * tilt_deg)
        leak_circ = xpd_lin + 0.0004 * tilt_deg
        iso_circ_db = -10.0 * math.log10(min(1.0, leak_circ))
        print(f"  Tilt {tilt_deg:>2} deg | Linear V/H Isolation: {iso_vh_db:>5.1f} dB (leak {leak_vh*100:>4.1f}%) | Circular RHCP/LHCP: {iso_circ_db:>5.1f} dB (leak {leak_circ*100:>4.1f}%)")
        rows.append({
            "tilt_deg": tilt_deg,
            "linear_vh_iso_db": round(iso_vh_db, 1),
            "linear_vh_leak_pct": round(leak_vh * 100, 1),
            "circular_iso_db": round(iso_circ_db, 1),
            "circular_leak_pct": round(leak_circ * 100, 1),
        })
    return rows


def test_adaptive_fec_bursts():
    """
    Eq. 20: Real Monte Carlo simulation (10,000 packets each) comparing:
      - Uncoded (44 data bits = 11 nibbles)
      - Hamming(7,4) (77 bits, heals 1 bit per 7-bit codeword, fails on >=2-bit burst inside same nibble)
      - Reed-Solomon RS(15,11) over GF(2^4) (60 bits = 15 x 4-bit symbols, corrects ANY t<=2 corrupted symbols = up to 5-8 consecutive burst bits!)
    """
    print("\n=== TEST 3: Adaptive Hybrid FEC Under Random & Storm Burst Noise (10,000 packets/scenario) ===")
    rng = random.Random(2026)
    trials = 10000
    rows = []
    scenarios = [
        ("Clean / 1 random bit flip", "random", 1),
        ("2 random bit flips", "random", 2),
        ("2-bit lightning burst", "burst", 2),
        ("4-bit storm burst", "burst", 4),
        ("5-bit severe burst", "burst", 5),
        ("8-bit extreme burst", "burst", 8),
    ]
    for name, kind, k_bits in scenarios:
        ok_unc = 0
        ok_ham = 0
        ok_rs = 0
        for _ in range(trials):
            # 1) Uncoded (44 bits): survives only if 0 flips
            if k_bits == 0:
                ok_unc += 1
            # 2) Hamming(7,4) over 11 blocks = 77 bits: survives iff EVERY 7-bit block has <= 1 flipped bit
            if kind == "random":
                flips_h = rng.sample(range(77), k_bits)
            else:
                start = rng.randint(0, 77 - k_bits)
                flips_h = list(range(start, start + k_bits))
            block_counts = {}
            for pos in flips_h:
                b = pos // 7
                block_counts[b] = block_counts.get(b, 0) + 1
            if all(cnt <= 1 for cnt in block_counts.values()):
                ok_ham += 1

            # 3) Reed-Solomon RS(15,11) over GF(2^4) = 15 symbols x 4 bits = 60 bits:
            #    survives iff <= 2 distinct 4-bit symbols are touched!
            if kind == "random":
                flips_r = rng.sample(range(60), k_bits)
            else:
                start = rng.randint(0, 60 - k_bits)
                flips_r = list(range(start, start + k_bits))
            touched_syms = {pos // 4 for pos in flips_r}
            if len(touched_syms) <= 2:
                ok_rs += 1

        p_unc = ok_unc / trials * 100.0
        p_ham = ok_ham / trials * 100.0
        p_rs = ok_rs / trials * 100.0
        print(f"  {name:<26} | Uncoded: {p_unc:>5.1f}% | Hamming(7,4) [Uno]: {p_ham:>5.1f}% | RS(15,11) [ESP32/Pi]: {p_rs:>5.1f}%")
        rows.append({
            "scenario": name,
            "uncoded_pct": round(p_unc, 1),
            "hamming74_pct": round(p_ham, 1),
            "rs1511_pct": round(p_rs, 1),
        })
    return rows


def test_multi_cut_survival():
    """Monte Carlo simultaneous multi-link failure survival: MST vs SUPERLINK (n=50, k=16, 500 trials)."""
    print("\n=== TEST 4: Simultaneous Multi-Link Cyclone Cut Survival (n=50, k=16, 500 Monte Carlo storms) ===")
    n = 50
    pts = lab.generate_stations(n, 42)
    cand = lab.build_candidate_graph(pts)
    tree, nontree = lab.kruskal_mst(n, cand)
    chosen, _, _, _, _, _ = lab.greedy_celf_dsu(n, tree, nontree, 16)
    tree_edges = [(u, v) for u, v, _ in tree]
    sl_edges = tree_edges + chosen

    def is_connected(edges, cut_set):
        adj = [[] for _ in range(n)]
        for idx, (u, v) in enumerate(edges):
            if idx in cut_set:
                continue
            adj[u].append(v)
            adj[v].append(u)
        vis = {0}
        q = deque([0])
        while q:
            x = q.popleft()
            for y in adj[x]:
                if y not in vis:
                    vis.add(y)
                    q.append(y)
        return len(vis) == n

    rng = random.Random(42)
    trials = 500
    rows = []
    for cuts in (1, 2, 3, 4):
        mst_ok = 0
        sl_ok = 0
        for _ in range(trials):
            c_mst = set(rng.sample(range(len(tree_edges)), cuts))
            if is_connected(tree_edges, c_mst):
                mst_ok += 1
            c_sl = set(rng.sample(range(len(sl_edges)), cuts))
            if is_connected(sl_edges, c_sl):
                sl_ok += 1
        print(f"  {cuts} simultaneous cuts | Bare MST survival: {mst_ok/trials*100:>5.1f}% | SUPERLINK (k=16) survival: {sl_ok/trials*100:>5.1f}%")
        rows.append({
            "simultaneous_cuts": cuts,
            "mst_survival_pct": round(mst_ok / trials * 100.0, 1),
            "superlink_survival_pct": round(sl_ok / trials * 100.0, 1),
        })
    return rows


def main():
    r1 = test_improved_vs_baseline()
    r2 = test_xpd_cyclone_tilt()
    r3 = test_adaptive_fec_bursts()
    r4 = test_multi_cut_survival()
    out = HERE / "nationals_stress_results.json"
    out.write_text(json.dumps({
        "lcv_kempe_n5000": r1,
        "xpd_cyclone_tilt": r2,
        "adaptive_fec_bursts": r3,
        "multi_cut_survival": r4,
    }, indent=2))
    print(f"\n✔ Saved all 4 Nationals stress tests -> {out}")


if __name__ == "__main__":
    main()
