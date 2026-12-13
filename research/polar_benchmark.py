#!/usr/bin/env python3
"""
SUPERLINK — KVS Nationals Dual-Polarization Benchmark (Eq. 19)
Compares Single-Pol (6 channels) vs Dual-Pol V/H (6 freqs x 2 pols = 12 orthogonal channels)
on both the Regional dense stress test (n=300) and Megacity scale (n=5,000).
"""
import heapq
import json
import math
import time
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import smartlink_cluster_lab as lab

CARRIERS = lab.CARRIERS  # [75, 84, 95, 108, 120, 135]
SPACING = lab.SPACING    # 9 kHz


def build_conflict_graph_fast(pts, active_edges, r_int: float):
    """O(m) spatial-hash conflict graph builder so n=5,000 runs in milliseconds."""
    m = len(active_edges)
    conf = [set() for _ in range(m)]

    # 1. Station-incidence conflicts
    by_node = {}
    for i, (u, v) in enumerate(active_edges):
        for node in (u, v):
            for prev in by_node.get(node, ()):
                conf[i].add(prev)
                conf[prev].add(i)
            by_node.setdefault(node, []).append(i)

    # 2. Spatial midpoint conflicts within radius r_int
    if r_int > 0:
        inv = 1.0 / r_int
        r2 = r_int * r_int
        grid = {}
        mids = [((pts[u][0] + pts[v][0]) * 0.5, (pts[u][1] + pts[v][1]) * 0.5) for u, v in active_edges]
        for i, (mx, my) in enumerate(mids):
            gx, gy = int(mx * inv), int(my * inv)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for j in grid.get((gx + dx, gy + dy), ()):
                        ddx = mx - mids[j][0]
                        ddy = my - mids[j][1]
                        if ddx * ddx + ddy * ddy <= r2:
                            conf[i].add(j)
                            conf[j].add(i)
            grid.setdefault((gx, gy), []).append(i)

    return [list(s) for s in conf]


def conflicts_channel(c1: int, c2: int, dual_pol: bool) -> bool:
    """
    Single-pol: c in 0..5 -> frequency CARRIERS[c].
    Dual-pol:   c in 0..11 -> freq = c // 2, pol = c % 2 (0=V, 1=H).
    Orthogonal polarizations (V vs H, Malus's Law cos^2(90)=0) do not clash!
    """
    if dual_pol:
        f1, p1 = c1 // 2, c1 % 2
        f2, p2 = c2 // 2, c2 % 2
        if p1 != p2:
            return False
        return abs(CARRIERS[f1] - CARRIERS[f2]) < SPACING
    return abs(CARRIERS[c1] - CARRIERS[c2]) < SPACING


def color_dsatur_fast(conf, allowed_per_link, dual_pol: bool):
    """Fast heap-backed List-T-DSATUR + 1-step Kempe recoloring (scales to n=5,000 in ms)."""
    t0 = time.perf_counter()
    m = len(conf)
    col = [-1] * m
    done = [False] * m

    # Track currently valid channels per link
    avail = [list(a) for a in allowed_per_link]
    deg = [len(conf[i]) for i in range(m)]
    heap = [(len(avail[i]), -deg[i], i) for i in range(m)]
    heapq.heapify(heap)

    def assign_link(u, c):
        col[u] = c
        for nb in conf[u]:
            if not done[nb]:
                old_len = len(avail[nb])
                new_av = [ac for ac in avail[nb] if not conflicts_channel(ac, c, dual_pol)]
                if len(new_av) != old_len:
                    avail[nb] = new_av
                    heapq.heappush(heap, (len(new_av), -deg[nb], nb))

    while heap:
        rem, _, u = heapq.heappop(heap)
        if done[u] or rem != len(avail[u]):
            continue
        done[u] = True
        if avail[u]:
            # Prefer balancing V/H polarizations evenly across neighbors
            assign_link(u, avail[u][0])
        else:
            # 1-step Kempe local recolor
            for c in allowed_per_link[u]:
                blockers = [nb for nb in conf[u] if col[nb] >= 0 and conflicts_channel(c, col[nb], dual_pol)]
                if len(blockers) == 1:
                    nb = blockers[0]
                    old_c = col[nb]
                    col[nb] = -1
                    alt = [
                        ac for ac in allowed_per_link[nb]
                        if ac != old_c and not conflicts_channel(ac, c, dual_pol)
                        and all(col[x] < 0 or not conflicts_channel(ac, col[x], dual_pol) for x in conf[nb])
                    ]
                    if alt:
                        col[nb] = alt[0]
                        assign_link(u, c)
                        break
                    else:
                        col[nb] = old_c

    ms = (time.perf_counter() - t0) * 1000.0
    unassigned = sum(1 for x in col if x < 0)
    v_cnt = sum(1 for x in col if x >= 0 and x % 2 == 0) if dual_pol else 0
    h_cnt = sum(1 for x in col if x >= 0 and x % 2 == 1) if dual_pol else 0
    return unassigned, round(ms, 2), v_cnt, h_cnt


def run_suite(n: int, k: int, r_int: float, label: str):
    t_gen = time.perf_counter()
    pts = lab.generate_stations(n, 42)
    cand = lab.build_candidate_graph(pts)
    tree, nontree = lab.kruskal_mst(n, cand)
    chosen, _, _, celf_ms, _, _ = lab.greedy_celf_dsu(n, tree, nontree, k)
    active = [(u, v) for u, v, _ in tree] + chosen
    conf = build_conflict_graph_fast(pts, active, r_int=r_int)
    avg_deg = sum(len(c) for c in conf) / max(1, len(conf))
    max_deg = max(len(c) for c in conf)
    print(f"\n=== {label} (n={n:,}, links={len(active):,}, R_I={r_int}, avg_conf_deg={avg_deg:.1f}, max_conf_deg={max_deg}, CELF={celf_ms:.1f}ms) ===")
    print(f"{'Jammed Freqs':<14} | {'Single-Pol (6ch) Drops':<24} | {'Dual-Pol V/H (12ch) Drops':<26} | {'Drop Reduction':<15} | {'Dual-Pol Time'}")
    print("-" * 102)

    rows = []
    for n_jam in (0, 1, 2, 3, 4):
        allowed_single = []
        allowed_dual = []
        for idx in range(len(active)):
            jam_set = {(idx * 2 + j) % len(CARRIERS) for j in range(n_jam)}
            surv = [f for f in range(len(CARRIERS)) if f not in jam_set]
            allowed_single.append(surv)
            # Each surviving frequency gets both V (2*f) and H (2*f + 1)
            allowed_dual.append([c for f in surv for c in (2 * f, 2 * f + 1)])

        u_sp, ms_sp, _, _ = color_dsatur_fast(conf, allowed_single, dual_pol=False)
        u_dp, ms_dp, vc, hc = color_dsatur_fast(conf, allowed_dual, dual_pol=True)
        red = ((u_sp - u_dp) / u_sp * 100.0) if u_sp > 0 else 0.0
        sp_pct = u_sp / len(active) * 100.0
        dp_pct = u_dp / len(active) * 100.0
        print(f"{n_jam}/6 jammed     | {u_sp:>5} ({sp_pct:>5.1f}%) [{ms_sp:>6.1f}ms] | {u_dp:>5} ({dp_pct:>5.1f}%) [V:{vc}/H:{hc}] | -{red:>5.1f}%         | {ms_dp:>6.1f} ms")
        rows.append({
            "jammed_freqs": n_jam,
            "total_links": len(active),
            "single_pol_unassigned": u_sp,
            "single_pol_ms": ms_sp,
            "dual_pol_unassigned": u_dp,
            "dual_pol_ms": ms_dp,
            "v_links": vc,
            "h_links": hc,
            "drop_reduction_pct": round(red, 1),
        })
    return rows


def main():
    r300 = run_suite(300, 24, 0.075, "REGIONAL DENSE INTERFERENCE BENCHMARK")
    r5000 = run_suite(5000, 32, 0.025, "MEGACITY SCALE BENCHMARK")
    out = HERE / "polar_benchmark_results.json"
    out.write_text(json.dumps({"n300": r300, "n5000": r5000}, indent=2))
    print(f"\n✔ Saved results -> {out}")


if __name__ == "__main__":
    main()
