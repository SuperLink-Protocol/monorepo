#!/usr/bin/env python3
"""Builds the 100% offline, self-contained SMART-LINK-Cluster-Lab.html exhibition web app."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "cluster_lab_results.json").read_text())

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SMART-LINK — RSBVP Cluster Interactive Math & Hardware Lab</title>
<style>
  :root {
    --base: #11111b; --mantle: #181825; --card: #1e1e2e;
    --s0: #313244; --s1: #45475a; --text: #cdd6f4; --sub: #a6adc8;
    --blue: #89b4fa; --mauve: #cba6f7; --green: #a6e3a1;
    --red: #f38ba8; --yellow: #f9e2af; --peach: #fab387; --sky: #89dceb;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: "JetBrains Mono", "Inter", system-ui, sans-serif;
    background: var(--base); color: var(--text); min-height: 100vh; padding: 16px;
  }
  .wrap { max-width: 1220px; margin: 0 auto; display: flex; flex-direction: column; gap: 14px; }
  header {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
    background: var(--mantle); border: 1px solid var(--s0); border-radius: 14px; padding: 14px 20px;
  }
  .title h1 { font-size: 1.15rem; color: var(--blue); letter-spacing: 0.4px; }
  .title p { font-size: 0.75rem; color: var(--sub); margin-top: 3px; }
  .tabs { display: flex; flex-wrap: wrap; gap: 8px; }
  .tab {
    background: var(--card); border: 1px solid var(--s1); color: var(--sub);
    padding: 8px 14px; border-radius: 9px; cursor: pointer; font-family: inherit; font-size: 0.78rem;
    transition: 0.15s;
  }
  .tab:hover { border-color: var(--blue); color: var(--text); }
  .tab.active { background: var(--blue); color: var(--base); border-color: var(--blue); font-weight: 700; }
  .panel { display: none; flex-direction: column; gap: 14px; }
  .panel.active { display: flex; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 14px; }
  .card {
    background: var(--mantle); border: 1px solid var(--s0); border-radius: 14px; padding: 16px 18px;
  }
  .card h2 { font-size: 0.92rem; color: var(--mauve); margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }
  .card p.desc { font-size: 0.76rem; color: var(--sub); line-height: 1.55; margin-bottom: 10px; }
  .controls { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; margin-bottom: 12px; font-size: 0.78rem; }
  .ctrl { display: flex; align-items: center; gap: 8px; background: var(--card); border: 1px solid var(--s0); padding: 6px 11px; border-radius: 8px; }
  .ctrl input[type=range] { accent-color: var(--blue); width: 110px; }
  .btn {
    background: var(--blue); color: var(--base); border: none; border-radius: 8px;
    padding: 8px 14px; font-family: inherit; font-weight: 700; font-size: 0.78rem; cursor: pointer;
  }
  .btn.sec { background: var(--s0); color: var(--text); border: 1px solid var(--s1); }
  .btn.danger { background: rgba(243,139,168,0.18); color: var(--red); border: 1px solid var(--red); }
  .btn.ok { background: rgba(166,227,161,0.18); color: var(--green); border: 1px solid var(--green); }
  .kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; }
  .kpi { background: var(--card); border: 1px solid var(--s0); border-radius: 10px; padding: 10px 13px; }
  .kpi .k-lbl { font-size: 0.68rem; color: var(--sub); text-transform: uppercase; letter-spacing: 0.6px; }
  .kpi .k-val { font-size: 1.15rem; font-weight: 700; color: var(--blue); margin-top: 4px; }
  .race-bar-wrap { margin: 8px 0; }
  .race-lbl { display: flex; justify-content: space-between; font-size: 0.75rem; margin-bottom: 4px; }
  .bar-bg { background: var(--card); border-radius: 6px; height: 18px; overflow: hidden; border: 1px solid var(--s0); }
  .bar-fill { height: 100%; border-radius: 6px; transition: width 0.35s ease; }
  svg.net-svg { width: 100%; height: 420px; background: var(--base); border: 1px solid var(--s0); border-radius: 10px; }
  canvas.chart { width: 100%; height: 270px; background: var(--base); border: 1px solid var(--s0); border-radius: 10px; display: block; }
  .badge { display: inline-block; font-size: 0.7rem; padding: 2px 8px; border-radius: 999px; font-weight: 700; }
  .b-ok { background: rgba(166,227,161,0.15); color: var(--green); border: 1px solid var(--green); }
  .b-err { background: rgba(243,139,168,0.15); color: var(--red); border: 1px solid var(--red); }
  .b-warn { background: rgba(249,226,175,0.15); color: var(--yellow); border: 1px solid var(--yellow); }
  .log-box { background: var(--base); border: 1px solid var(--s0); border-radius: 9px; padding: 10px 12px; font-size: 0.75rem; min-height: 54px; line-height: 1.6; }
  .carrier-chip {
    display: inline-block; padding: 4px 10px; border-radius: 7px; font-size: 0.74rem; cursor: pointer;
    border: 1px solid var(--green); color: var(--green); background: rgba(166,227,161,0.1); margin-right: 6px;
  }
  .carrier-chip.jammed { border-color: var(--red); color: var(--red); background: rgba(243,139,168,0.15); text-decoration: line-through; }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="title">
      <h1>✦ SMART-LINK // RSBVP Cluster Interactive Math & Hardware Lab</h1>
      <p>Sub-theme: Mathematical Modelling & Computational Thinking · 100% Offline Exhibition Suite</p>
    </div>
    <div class="tabs">
      <button class="tab active" onclick="showTab('race', this)">⚡ 1. Algorithm Race & O(1) Bypass</button>
      <button class="tab" onclick="showTab('eqs', this)">📈 2. Scaling & New Eqs (16–18)</button>
      <button class="tab" onclick="showTab('boss', this)">🧠 3. Boss Proofs (K₁,₃ & DSATUR)</button>
      <button class="tab" onclick="showTab('map', this)">🌊 4. Chennai Disaster Map (5 Boards)</button>
    </div>
  </header>

  <!-- ==================== TAB 1: LIVE ALGORITHM RACE & INTERACTIVE MESH ==================== -->
  <section id="tab-race" class="panel active">
    <div class="card">
      <h2>Live Algorithm Race: Naive Greedy O(k·Hₚ) vs. CELF + DSU Contraction <span class="badge b-ok" id="race-exact">100% EXACT MATCH</span></h2>
      <div class="controls">
        <div class="ctrl">Stations n: <strong id="lbl-n">35</strong><input id="sl-n" type="range" min="10" max="600" step="5" value="35" oninput="syncSliders()"></div>
        <div class="ctrl">Budget k: <strong id="lbl-k">8</strong><input id="sl-k" type="range" min="0" max="32" step="1" value="8" oninput="syncSliders()"></div>
        <div class="ctrl">Seed: <strong id="lbl-seed">42</strong><input id="sl-seed" type="range" min="1" max="99" step="1" value="42" oninput="syncSliders()"></div>
        <button class="btn" onclick="runLiveRace()">🏁 Run Live Race</button>
        <button class="btn sec" onclick="setSeed42()">Reset Seed-42 (n=10, k=3)</button>
        <button class="btn ok" onclick="healCuts()">Restore Cut Links</button>
      </div>
      <div class="kpi-row">
        <div class="kpi"><div class="k-lbl">Protected Tree Edges</div><div class="k-val" id="k-prot">-</div></div>
        <div class="kpi"><div class="k-lbl">Remaining Bridges</div><div class="k-val" id="k-br">-</div></div>
        <div class="kpi"><div class="k-lbl">CELF+DSU Speedup</div><div class="k-val" id="k-spd" style="color:var(--green)">-</div></div>
        <div class="kpi"><div class="k-lbl">Last Failover Latency</div><div class="k-val" id="k-fail" style="color:var(--sky)">Click any link!</div></div>
      </div>
      <div class="race-bar-wrap">
        <div class="race-lbl"><span>Naive Greedy O(k · Hₚ) — rescans all candidates</span><strong id="t-naive" style="color:var(--red)">-</strong></div>
        <div class="bar-bg"><div id="bar-naive" class="bar-fill" style="width:10%;background:var(--red)"></div></div>
      </div>
      <div class="race-bar-wrap">
        <div class="race-lbl"><span>CELF Lazy Submodular Heap + DSU Path Contraction</span><strong id="t-celf" style="color:var(--green)">-</strong></div>
        <div class="bar-bg"><div id="bar-celf" class="bar-fill" style="width:10%;background:var(--green)"></div></div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h2>Interactive Topology (Click ANY Tree Link to Cut & Trigger O(1) Bypass!)</h2>
        <p class="desc">Green = protected tree link · Red = unprotected bridge · Blue dashed = CELF backup chord · Yellow glow = active O(1) bypass chord!</p>
        <svg id="net-svg" class="net-svg" viewBox="0 0 600 420"></svg>
      </div>
      <div class="card">
        <h2>Failover Inspector & Live Carrier Jamming</h2>
        <p class="desc">Click a carrier below to jam it and watch List-T-DSATUR recolor conflicting links in real time:</p>
        <div id="jam-strip" style="margin-bottom:14px;"></div>
        <div class="log-box" id="failover-log">Click any green or red tree link on the left graph to simulate a disaster cut and compare <b>O(1) Pre-Computed Bypass</b> vs <b>Multi-Link Dijkstra Repair</b>!</div>
        <div style="margin-top:14px;">
          <h2 style="font-size:0.84rem;color:var(--sky);margin-bottom:6px;">Real Python Scaling Verified (up to n = 5,000)</h2>
          <div id="py-table" style="font-size:0.73rem;color:var(--sub);line-height:1.7;"></div>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 2: SCALING & NEW EQUATIONS (EQ 16-18) ==================== -->
  <section id="tab-eqs" class="panel">
    <div class="grid-2">
      <div class="card">
        <h2>Scaling Break: Naive (n^<span id="sl-n-val"></span>) vs CELF+DSU (n^<span id="sl-c-val"></span>)</h2>
        <p class="desc">Verified across n = 10 to 5,000 stations with 100% bit-exact coverage match.</p>
        <canvas id="ch-scale" class="chart"></canvas>
      </div>
      <div class="card">
        <h2>New Eq. (16): Graph Laplacian Fiedler Value λ₂(L) vs. Budget k</h2>
        <p class="desc">Exact second-smallest eigenvalue of L = D − A (n = 20, Seed-7). Jumps 3.6× from MST (k=0) to SMART-LINK (k=8)!</p>
        <canvas id="ch-fiedler" class="chart"></canvas>
      </div>
      <div class="card">
        <h2>New Eq. (17): Cycle Reliability R_cycle(L, p) = (1−p)^L + L·p·(1−p)^(L−1)</h2>
        <p class="desc">Proves mathematically why shorter fundamental cycles (L=4) dramatically beat one giant loop (L=16) under multi-link disasters!</p>
        <canvas id="ch-cycle" class="chart"></canvas>
      </div>
      <div class="card">
        <h2>New Eq. (18): Air-Gapped Audio FEC Survival vs. Noisy-Hall BER</h2>
        <p class="desc">64-byte RS block survival probability P = Σ C(n,j) p_s^j (1−p_s)^(n−j) for uncoded (t=0) vs t=1, 2, 4, 8 symbol correction.</p>
        <canvas id="ch-fec" class="chart"></canvas>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 3: BOSS PROOFS ==================== -->
  <section id="tab-boss" class="panel">
    <div class="grid-2">
      <div class="card">
        <h2>Boss Proof #2: Articulation-Point Elimination is NON-SUBMODULAR!</h2>
        <p class="desc">Click the two candidate backup edges on the 4-vertex Claw Tree K₁,₃ (Hub 0) to verify the minimal counterexample live:</p>
        <svg id="claw-svg" class="net-svg" style="height:260px;" viewBox="0 0 420 260"></svg>
        <div class="controls" style="margin-top:10px;">
          <button class="btn sec" id="btn-e1" onclick="toggleClaw(1)">Toggle Edge (1, 2) [Set B]</button>
          <button class="btn sec" id="btn-e2" onclick="toggleClaw(2)">Toggle Edge (2, 3) [New ℓ]</button>
        </div>
        <div class="log-box" id="claw-log"></div>
      </div>
      <div class="card">
        <h2>Boss Proof #3: First-Fit vs. List-T-DSATUR + Kempe Recoloring</h2>
        <p class="desc">Dense spatial conflict graph (n = 300, R_I = 0.075, localized jamming across 6 carriers). DSATUR+Kempe cuts unassigned links by up to 30.6%!</p>
        <canvas id="ch-dsatur" class="chart" style="height:310px;"></canvas>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 4: OFFLINE CHENNAI DISASTER MAP ==================== -->
  <section id="tab-map" class="panel">
    <div class="card">
      <h2>Offline Chennai Floods Field Deployment (Mapped to Your 5 Physical Boards)
        <span>
          <button class="btn ok" onclick="pollLiveHQ()">📡 Poll Live NodeMCU (192.168.4.1)</button>
          <button class="btn sec" onclick="resetMapNodes()">Restore All 5 Boards</button>
        </span>
      </h2>
      <p class="desc">Click any board marker on the Chennai map (e.g., <b>ESP32-2 @ Velachery</b>) to simulate unplugging it from your breadboard and watch SMART-LINK activate the green <b>REROUTED 206</b> rescue corridor!</p>
      <svg id="chennai-svg" class="net-svg" style="height:440px;" viewBox="0 0 840 440"></svg>
      <div class="log-box" id="map-log" style="margin-top:10px;">All 5 hardware stations online: Arduino-Uno (75 kHz) · ESP32-1 (84 kHz) · ESP32-2 (95 kHz) · ESP32-3 (108 kHz) · NodeMCU-HQ (120 kHz). Click any station to test failover!</div>
    </div>
  </section>
</div>

<script>
const PY_DATA = __PY_JSON__;
const CARRIERS = [75, 84, 95, 108, 120, 135];
const CARRIER_COLORS = ['#89b4fa','#a6e3a1','#f9e2af','#cba6f7','#fab387','#89dceb'];

function showTab(id, btn) {
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById('tab-' + id).classList.add('active');
  btn.classList.add('active');
  if (id === 'eqs') drawAllEqCharts();
  if (id === 'boss') { drawClaw(); drawDsaturChart(); }
  if (id === 'map') drawChennaiMap();
}

// ---------------- Mulberry32 + Live Race Engine (JS) ----------------
function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

let state = { pts: [], tree: [], backups: [], bypass: new Map(), cuts: new Set(), jammed: new Set(), carrierOf: new Map(), bypassHighlight: null };

function syncSliders() {
  document.getElementById('lbl-n').textContent = document.getElementById('sl-n').value;
  document.getElementById('lbl-k').textContent = document.getElementById('sl-k').value;
  document.getElementById('lbl-seed').textContent = document.getElementById('sl-seed').value;
}
function setSeed42() {
  document.getElementById('sl-n').value = 10;
  document.getElementById('sl-k').value = 3;
  document.getElementById('sl-seed').value = 42;
  syncSliders();
  runLiveRace();
}
function healCuts() {
  state.cuts.clear();
  state.bypassHighlight = null;
  document.getElementById('k-fail').textContent = 'All Links Healthy';
  document.getElementById('failover-log').innerHTML = 'All links restored. Click any tree link to simulate a cut!';
  renderNetSvg();
}

function buildGraph(n, seed) {
  const rng = mulberry32(seed);
  const pts = Array.from({length: n}, () => [0.07 + 0.86 * rng(), 0.08 + 0.84 * rng()]);
  const rc2 = 0.55 * 0.55, q = 12;
  const edgeMap = new Map();
  for (let i = 0; i < n; i++) {
    const nbrs = [];
    for (let j = 0; j < n; j++) {
      if (i === j) continue;
      const dx = pts[i][0] - pts[j][0], dy = pts[i][1] - pts[j][1];
      const d2 = dx*dx + dy*dy;
      if (d2 <= rc2) nbrs.push([d2, j]);
    }
    nbrs.sort((a,b) => a[0]-b[0] || a[1]-b[1]);
    for (let r = 0; r < Math.min(q, nbrs.length); r++) {
      const j = nbrs[r][1], u = Math.min(i,j), v = Math.max(i,j);
      const key = u + ',' + v;
      if (!edgeMap.has(key)) edgeMap.set(key, [Math.sqrt(nbrs[r][0]), u, v]);
    }
  }
  const cand = Array.from(edgeMap.values()).sort((a,b) => a[0]-b[0] || a[1]-b[1] || a[2]-b[2]);
  const par = Array.from({length: n}, (_, i) => i);
  const find = x => { while (par[x] !== x) { par[x] = par[par[x]]; x = par[x]; } return x; };
  const tree = [], nontree = [];
  for (const [c, u, v] of cand) {
    const ru = find(u), rv = find(v);
    if (ru !== rv) { par[ru] = rv; tree.push([u, v, c]); }
    else nontree.push([u, v, c]);
  }
  return { pts, tree, nontree };
}

function rootTree(n, tree) {
  const adj = Array.from({length: n}, () => []);
  tree.forEach(([u,v], idx) => { adj[u].push([v, idx]); adj[v].push([u, idx]); });
  const parent = new Int32Array(n).fill(-1), pEdge = new Int32Array(n).fill(-1), depth = new Int32Array(n).fill(-1);
  for (let r = 0; r < n; r++) {
    if (depth[r] !== -1) continue;
    depth[r] = 0;
    const st = [r];
    while (st.length) {
      const u = st.pop();
      for (const [v, ei] of adj[u]) {
        if (depth[v] === -1) { depth[v] = depth[u] + 1; parent[v] = u; pEdge[v] = ei; st.push(v); }
      }
    }
  }
  return { parent, pEdge, depth };
}

function solveNaive(n, tree, nontree, k) {
  const t0 = performance.now();
  const { parent, pEdge, depth } = rootTree(n, tree);
  const paths = nontree.map(([u, v]) => {
    let a = u, b = v, p = [];
    while (depth[a] > depth[b]) { p.push(pEdge[a]); a = parent[a]; }
    while (depth[b] > depth[a]) { p.push(pEdge[b]); b = parent[b]; }
    while (a !== b) { p.push(pEdge[a], pEdge[b]); a = parent[a]; b = parent[b]; }
    return p;
  });
  const cov = new Uint8Array(tree.length), used = new Uint8Array(nontree.length);
  let totalCov = 0;
  for (let step = 0; step < k; step++) {
    let best = -1, bestG = 0;
    for (let i = 0; i < paths.length; i++) {
      if (used[i]) continue;
      let g = 0;
      const p = paths[i];
      for (let j = 0; j < p.length; j++) if (!cov[p[j]]) g++;
      if (g > bestG) { bestG = g; best = i; }
    }
    if (best < 0) break;
    used[best] = 1;
    for (const ei of paths[best]) if (!cov[ei]) { cov[ei] = 1; totalCov++; }
  }
  return { cov: totalCov, ms: performance.now() - t0 };
}

function solveCelfDsu(n, tree, nontree, k) {
  const t0 = performance.now();
  const { parent, pEdge, depth } = rootTree(n, tree);
  const nextUnc = Int32Array.from({length: n}, (_, i) => i);
  const jump = x => { while (nextUnc[x] !== x) { nextUnc[x] = nextUnc[nextUnc[x]]; x = nextUnc[x]; } return x; };
  const countPath = (u, v) => {
    let a = jump(u), b = jump(v), c = 0;
    while (a !== b) {
      if (depth[a] >= depth[b]) { c++; a = jump(parent[a]); }
      else { c++; b = jump(parent[b]); }
    }
    return c;
  };
  // Simple binary max-heap
  const heap = [];
  const push = item => {
    heap.push(item);
    let i = heap.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (heap[p][0] > heap[i][0] || (heap[p][0] === heap[i][0] && heap[p][1] < heap[i][1])) break;
      [heap[p], heap[i]] = [heap[i], heap[p]]; i = p;
    }
  };
  const pop = () => {
    const top = heap[0], last = heap.pop();
    if (heap.length) {
      heap[0] = last;
      let i = 0, len = heap.length;
      while (true) {
        let l = (i<<1)+1, r = l+1, b = i;
        if (l < len && (heap[l][0] > heap[b][0] || (heap[l][0] === heap[b][0] && heap[l][1] < heap[b][1]))) b = l;
        if (r < len && (heap[r][0] > heap[b][0] || (heap[r][0] === heap[b][0] && heap[r][1] < heap[b][1]))) b = r;
        if (b === i) break;
        [heap[i], heap[b]] = [heap[b], heap[i]]; i = b;
      }
    }
    return top;
  };

  for (let i = 0; i < nontree.length; i++) {
    const g = countPath(nontree[i][0], nontree[i][1]);
    if (g > 0) push([g, i, -1]);
  }
  const chosen = [], bypass = new Map();
  let totalCov = 0;
  for (let rnd = 0; rnd < k && heap.length; rnd++) {
    let best = -1;
    while (heap.length) {
      const [oldG, idx, lastR] = pop();
      if (lastR === rnd) { best = idx; break; }
      const g = countPath(nontree[idx][0], nontree[idx][1]);
      if (g === 0) continue;
      if (!heap.length || g > heap[0][0] || (g === heap[0][0] && idx < heap[0][1])) { best = idx; break; }
      push([g, idx, rnd]);
    }
    if (best < 0) break;
    const [u, v] = nontree[best];
    chosen.push([u, v]);
    let a = jump(u), b = jump(v);
    while (a !== b) {
      if (depth[a] >= depth[b]) {
        bypass.set(pEdge[a], [u, v]); totalCov++; nextUnc[a] = jump(parent[a]); a = nextUnc[a];
      } else {
        bypass.set(pEdge[b], [u, v]); totalCov++; nextUnc[b] = jump(parent[b]); b = nextUnc[b];
      }
    }
  }
  return { chosen, bypass, cov: totalCov, ms: performance.now() - t0 };
}

function runLiveRace() {
  const n = +document.getElementById('sl-n').value;
  const k = +document.getElementById('sl-k').value;
  const seed = +document.getElementById('sl-seed').value;
  const { pts, tree, nontree } = buildGraph(n, seed);
  const rNaive = solveNaive(n, tree, nontree, k);
  const rCelf = solveCelfDsu(n, tree, nontree, k);

  state.pts = pts; state.tree = tree; state.backups = rCelf.chosen; state.bypass = rCelf.bypass;
  state.cuts.clear(); state.bypassHighlight = null;

  const pct = tree.length ? ((rCelf.cov / tree.length) * 100).toFixed(1) : '100.0';
  document.getElementById('k-prot').textContent = `${rCelf.cov}/${tree.length} (${pct}%)`;
  document.getElementById('k-br').textContent = `${tree.length - rCelf.cov}`;
  const spd = (rNaive.ms / Math.max(0.05, rCelf.ms)).toFixed(2);
  document.getElementById('k-spd').textContent = `${spd}× faster`;
  document.getElementById('t-naive').textContent = `${rNaive.ms.toFixed(2)} ms`;
  document.getElementById('t-celf').textContent = `${rCelf.ms.toFixed(2)} ms`;
  const mx = Math.max(rNaive.ms, rCelf.ms, 0.1);
  document.getElementById('bar-naive').style.width = `${Math.max(5, (rNaive.ms/mx)*100)}%`;
  document.getElementById('bar-celf').style.width = `${Math.max(5, (rCelf.ms/mx)*100)}%`;
  document.getElementById('race-exact').textContent = rNaive.cov === rCelf.cov ? '100% EXACT MATCH' : 'MISMATCH';

  renderJamStrip();
  renderNetSvg();
}

function renderJamStrip() {
  const el = document.getElementById('jam-strip');
  el.innerHTML = CARRIERS.map((f, idx) =>
    `<span class="carrier-chip ${state.jammed.has(idx) ? 'jammed' : ''}" onclick="toggleJam(${idx})">${f} kHz</span>`
  ).join('');
}
function toggleJam(idx) {
  if (state.jammed.has(idx)) state.jammed.delete(idx); else state.jammed.add(idx);
  renderJamStrip();
  const avail = CARRIERS.filter((_, i) => !state.jammed.has(i));
  document.getElementById('failover-log').innerHTML =
    `<b>List-T-DSATUR Spectrum Update:</b> ${state.jammed.size} carrier(s) jammed. Remaining clean channels: <b>${avail.join(', ') || 'NONE'} kHz</b>.`;
}

function cutTreeEdge(eidx) {
  state.cuts.add(eidx);
  const [u, v] = state.tree[eidx];
  const t0 = performance.now();
  const chord = state.bypass.get(eidx);
  const dtUs = ((performance.now() - t0) * 1000).toFixed(1);
  if (chord && state.cuts.size === 1) {
    state.bypassHighlight = chord;
    document.getElementById('k-fail').textContent = `⚡ ${dtUs} µs (O(1))`;
    document.getElementById('failover-log').innerHTML =
      `<span class="badge b-ok">O(1) INSTANT BYPASS</span> Cut tree link <b>(${u}, ${v})</b>! Pre-computed Lemma 3.1 table returned protecting chord <b>(${chord[0]}, ${chord[1]})</b> in <b>${dtUs} µs</b> (zero Dijkstra search!).`;
  } else if (!chord) {
    state.bypassHighlight = null;
    document.getElementById('k-fail').textContent = `BRIDGE CUT!`;
    document.getElementById('failover-log').innerHTML =
      `<span class="badge b-err">UNPROTECTED BRIDGE</span> Link <b>(${u}, ${v})</b> was NOT covered by budget k=${document.getElementById('sl-k').value}. Increase k or trigger on-demand corridor repair E_rec!`;
  } else {
    state.bypassHighlight = null;
    document.getElementById('k-fail').textContent = `Dijkstra E_rec`;
    document.getElementById('failover-log').innerHTML =
      `<span class="badge b-warn">MULTI-LINK CUT (${state.cuts.size} cuts)</span> Simultaneous link failures detected — falling back to on-demand Dijkstra corridor repair (E_rec)!`;
  }
  renderNetSvg();
}

function renderNetSvg() {
  const svg = document.getElementById('net-svg');
  const W = 600, H = 420;
  const sx = x => 24 + x * (W - 48), sy = y => 24 + y * (H - 48);
  let out = '';
  // Draw backup chords
  for (const [u, v] of state.backups) {
    const isHi = state.bypassHighlight && state.bypassHighlight[0] === u && state.bypassHighlight[1] === v;
    out += `<line x1="${sx(state.pts[u][0])}" y1="${sy(state.pts[u][1])}" x2="${sx(state.pts[v][0])}" y2="${sy(state.pts[v][1])}"
      stroke="${isHi ? '#f9e2af' : '#89b4fa'}" stroke-width="${isHi ? 4 : 2}" stroke-dasharray="${isHi ? '' : '5,4'}" opacity="${isHi ? 1 : 0.78}"/>`;
  }
  // Draw tree edges (clickable!)
  state.tree.forEach(([u, v], idx) => {
    const isCut = state.cuts.has(idx);
    const isProt = state.bypass.has(idx);
    const col = isCut ? '#45475a' : (isProt ? '#a6e3a1' : '#f38ba8');
    out += `<line x1="${sx(state.pts[u][0])}" y1="${sy(state.pts[u][1])}" x2="${sx(state.pts[v][0])}" y2="${sy(state.pts[v][1])}"
      stroke="${col}" stroke-width="${isCut ? 1.5 : 2.6}" stroke-dasharray="${isCut ? '3,4' : ''}" style="cursor:pointer" onclick="cutTreeEdge(${idx})"/>`;
  });
  // Nodes (only render dots cleanly up to 600)
  const r = state.pts.length > 150 ? 2.5 : (state.pts.length > 50 ? 4 : 6.5);
  state.pts.forEach(([x, y], i) => {
    const col = i === 0 ? '#f9e2af' : '#cdd6f4';
    out += `<circle cx="${sx(x)}" cy="${sy(y)}" r="${r}" fill="${col}" stroke="#11111b" stroke-width="1"/>`;
    if (state.pts.length <= 25) {
      out += `<text x="${sx(x)}" y="${sy(y)-9}" fill="#a6adc8" font-size="10" text-anchor="middle">${i}</text>`;
    }
  });
  svg.innerHTML = out;
}

// ---------------- Generic Lightweight Canvas Line Chart ----------------
function drawLineChart(canvasId, series, xLabels, yLabel) {
  const c = document.getElementById(canvasId);
  const dpr = window.devicePixelRatio || 1;
  const W = c.clientWidth || 500, H = c.clientHeight || 270;
  c.width = W * dpr; c.height = H * dpr;
  const ctx = c.getContext('2d');
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, W, H);
  const padL = 52, padR = 18, padT = 26, padB = 34;
  const pw = W - padL - padR, ph = H - padT - padB;
  const allY = series.flatMap(s => s.ys);
  const maxY = Math.max(...allY, 1e-6) * 1.1;

  // Grid
  ctx.strokeStyle = '#313244'; ctx.lineWidth = 1;
  ctx.fillStyle = '#a6adc8'; ctx.font = '10px JetBrains Mono, monospace';
  for (let i = 0; i <= 4; i++) {
    const y = padT + ph * (1 - i / 4);
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
    ctx.fillText((maxY * i / 4).toFixed(maxY < 1 ? 3 : 0), 6, y + 3);
  }
  xLabels.forEach((lbl, i) => {
    const x = padL + (pw * i) / Math.max(1, xLabels.length - 1);
    ctx.fillText(String(lbl), x - 10, H - 10);
  });

  // Series
  series.forEach((s, si) => {
    ctx.strokeStyle = s.color; ctx.lineWidth = 2.4;
    ctx.beginPath();
    s.ys.forEach((v, i) => {
      const x = padL + (pw * i) / Math.max(1, s.ys.length - 1);
      const y = padT + ph * (1 - v / maxY);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
    // Legend
    ctx.fillStyle = s.color;
    ctx.fillRect(padL + si * 135, 8, 10, 10);
    ctx.fillStyle = '#cdd6f4';
    ctx.fillText(s.label, padL + si * 135 + 14, 16);
  });
}

function drawAllEqCharts() {
  document.getElementById('sl-n-val').textContent = PY_DATA.slopes.naive;
  document.getElementById('sl-c-val').textContent = PY_DATA.slopes.celf_dsu;
  const sc = PY_DATA.scaling;
  drawLineChart('ch-scale', [
    { label: 'Naive (ms)', color: '#f38ba8', ys: sc.map(r => r.naive_ms) },
    { label: 'CELF+DSU (ms)', color: '#a6e3a1', ys: sc.map(r => r.celf_dsu_ms) },
  ], sc.map(r => r.n));

  drawLineChart('ch-fiedler', [
    { label: 'Fiedler λ₂(L)', color: '#89b4fa', ys: PY_DATA.fiedler.map(r => r.lambda2) },
  ], PY_DATA.fiedler.map(r => 'k=' + r.k));

  const cr = PY_DATA.cycle_reliability;
  drawLineChart('ch-cycle', [
    { label: 'L=4 (short)', color: '#a6e3a1', ys: cr.map(r => r.L4) },
    { label: 'L=8', color: '#89b4fa', ys: cr.map(r => r.L8) },
    { label: 'L=16 (giant)', color: '#f38ba8', ys: cr.map(r => r.L16) },
  ], cr.map(r => Math.round(r.p*100) + '%'));

  const fec = PY_DATA.fec_survival;
  drawLineChart('ch-fec', [
    { label: 'Uncoded (t=0)', color: '#f38ba8', ys: fec.map(r => r.t0) },
    { label: 'RS t=2', color: '#f9e2af', ys: fec.map(r => r.t2) },
    { label: 'RS t=4', color: '#a6e3a1', ys: fec.map(r => r.t4) },
  ], fec.map(r => (r.ber*100).toFixed(1) + '%'));
}

// ---------------- TAB 3: Claw K_{1,3} Counterexample & DSATUR Chart ----------------
let claw = { e1: false, e2: false };
function toggleClaw(which) {
  if (which === 1) claw.e1 = !claw.e1; else claw.e2 = !claw.e2;
  drawClaw();
}
function drawClaw() {
  const svg = document.getElementById('claw-svg');
  const P = { 0: [210, 125], 1: [90, 210], 2: [210, 35], 3: [330, 210] };
  const eliminated = claw.e1 && claw.e2;
  let out = '';
  for (const [u, v] of [[0,1],[0,2],[0,3]]) {
    out += `<line x1="${P[u][0]}" y1="${P[u][1]}" x2="${P[v][0]}" y2="${P[v][1]}" stroke="#6c7086" stroke-width="3"/>`;
  }
  if (claw.e1) out += `<line x1="${P[1][0]}" y1="${P[1][1]}" x2="${P[2][0]}" y2="${P[2][1]}" stroke="#89b4fa" stroke-width="3.5" stroke-dasharray="6,4"/>`;
  if (claw.e2) out += `<line x1="${P[2][0]}" y1="${P[2][1]}" x2="${P[3][0]}" y2="${P[3][1]}" stroke="#a6e3a1" stroke-width="3.5" stroke-dasharray="6,4"/>`;
  for (const [id, [x, y]] of Object.entries(P)) {
    const isHub = id === '0';
    const fill = isHub ? (eliminated ? '#a6e3a1' : '#f38ba8') : '#cdd6f4';
    out += `<circle cx="${x}" cy="${y}" r="${isHub ? 17 : 13}" fill="${fill}" stroke="#11111b" stroke-width="2"/>`;
    out += `<text x="${x}" y="${y+4}" fill="#11111b" font-weight="700" font-size="12" text-anchor="middle">${isHub ? 'Hub 0' : id}</text>`;
  }
  svg.innerHTML = out;
  document.getElementById('claw-log').innerHTML =
    `Hub 0 status: <span class="badge ${eliminated ? 'b-ok' : 'b-err'}">${eliminated ? 'PROTECTED (F_artic = 1)' : 'ARTICULATION POINT (F_artic = 0)'}</span><br>
     Proof: With A = ∅, adding ℓ=(2,3) gives gain <b>0</b>. With B = {(1,2)}, adding ℓ=(2,3) gives gain <b>+1</b>!<br>
     Since <b>0 &lt; 1</b> for A ⊂ B, articulation elimination is <b>SUPERMODULAR (non-submodular)</b>. ∎`;
}

function drawDsaturChart() {
  const sp = PY_DATA.spectrum_dsatur;
  drawLineChart('ch-dsatur', [
    { label: 'First-Fit Unassigned', color: '#f38ba8', ys: sp.map(r => r.first_fit_unassigned) },
    { label: 'DSATUR+Kempe Unassigned', color: '#a6e3a1', ys: sp.map(r => r.dsatur_kempe_unassigned) },
  ], sp.map(r => r.jammed + ' jam'));
}

// ---------------- TAB 4: Offline Chennai Floods 5-Board Map ----------------
const CHENNAI_NODES = [
  { id: 0, name: 'Arduino-Uno', zone: 'Tambaram Camp', khz: 75,  x: 170, y: 340, alive: true },
  { id: 1, name: 'ESP32-1',     zone: 'Guindy Relay',  khz: 84,  x: 330, y: 245, alive: true },
  { id: 2, name: 'ESP32-2',     zone: 'Velachery Hub', khz: 95,  x: 495, y: 315, alive: true },
  { id: 3, name: 'ESP32-3',     zone: 'Adyar Coastal', khz: 108, x: 640, y: 215, alive: true },
  { id: 5, name: 'NodeMCU-HQ',  zone: 'NDRF Marina HQ',khz: 120, x: 540, y: 95,  alive: true },
];
const MAP_MST = [[0,1],[1,2],[2,3],[3,4]];
const MAP_BACKUPS = [[0,2],[1,4],[1,3]];

function toggleMapNode(idx) {
  if (idx === 4) return;
  CHENNAI_NODES[idx].alive = !CHENNAI_NODES[idx].alive;
  drawChennaiMap();
  const dead = CHENNAI_NODES.filter(n => !n.alive).map(n => n.name);
  document.getElementById('map-log').innerHTML = dead.length
    ? `<span class="badge b-warn">REROUTED 206</span> Offline: <b>${dead.join(', ')}</b> — SMART-LINK bypass corridor active across surviving carriers!`
    : `<span class="badge b-ok">STATUS 400</span> All 5 Chennai disaster stations online and HMAC-verified.`;
}
function resetMapNodes() { CHENNAI_NODES.forEach(n => n.alive = true); drawChennaiMap(); }

async function pollLiveHQ() {
  try {
    const r = await fetch('http://192.168.4.1/api/state');
    const d = await r.json();
    CHENNAI_NODES.forEach(cn => {
      const m = (d.nodes || []).find(x => x.id === cn.id);
      if (m) cn.alive = m.online && !m.tampered;
    });
    drawChennaiMap();
    document.getElementById('map-log').innerHTML = `<span class="badge b-ok">LIVE SYNC</span> Synced live with NodeMCU-HQ (192.168.4.1) — ${d.online} nodes active!`;
  } catch (e) {
    document.getElementById('map-log').innerHTML = `<span class="badge b-warn">OFFLINE DEMO MODE</span> Connect Wi-Fi to <b>SMART-LINK-HQ</b> for live polling, or click any Chennai marker to simulate unplugging a board!`;
  }
}

function drawChennaiMap() {
  const svg = document.getElementById('chennai-svg');
  // Stylized Bay of Bengal coastline + Adyar river
  let out = `
    <rect width="840" height="440" fill="#11111b"/>
    <path d="M 720 0 Q 690 150 670 280 Q 655 370 630 440 L 840 440 L 840 0 Z" fill="#182236" opacity="0.9"/>
    <text x="760" y="230" fill="#89b4fa" opacity="0.45" font-size="13" text-anchor="middle" transform="rotate(-90 760 230)">BAY OF BENGAL</text>
    <path d="M 80 260 Q 320 275 490 245 Q 600 225 685 215" fill="none" stroke="#89dceb" stroke-width="5" opacity="0.22"/>
  `;
  const anyDead = CHENNAI_NODES.some(n => !n.alive);
  for (const [i, j] of MAP_BACKUPS) {
    const a = CHENNAI_NODES[i], b = CHENNAI_NODES[j];
    const ok = a.alive && b.alive;
    const activeBypass = ok && anyDead;
    out += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${activeBypass ? '#a6e3a1' : '#89b4fa'}" stroke-width="${activeBypass ? 4 : 1.8}" stroke-dasharray="${activeBypass ? '' : '6,5'}" opacity="${ok ? 0.9 : 0.15}"/>`;
  }
  for (const [i, j] of MAP_MST) {
    const a = CHENNAI_NODES[i], b = CHENNAI_NODES[j];
    const ok = a.alive && b.alive;
    out += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${ok ? '#cdd6f4' : '#f38ba8'}" stroke-width="${ok ? 2.8 : 1.5}" stroke-dasharray="${ok ? '' : '4,4'}" opacity="${ok ? 0.85 : 0.45}"/>`;
  }
  CHENNAI_NODES.forEach((n, idx) => {
    const fill = n.id === 5 ? '#cba6f7' : (n.alive ? '#a6e3a1' : '#f38ba8');
    out += `<g style="cursor:pointer" onclick="toggleMapNode(${idx})">
      <circle cx="${n.x}" cy="${n.y}" r="18" fill="${fill}" opacity="0.22"/>
      <circle cx="${n.x}" cy="${n.y}" r="10" fill="${fill}" stroke="#11111b" stroke-width="2"/>
      <text x="${n.x}" y="${n.y - 22}" fill="#cdd6f4" font-size="11.5" font-weight="700" text-anchor="middle">${n.name} (${n.khz} kHz)</text>
      <text x="${n.x}" y="${n.y + 26}" fill="#a6adc8" font-size="10.5" text-anchor="middle">${n.zone} · ${n.alive ? 'ONLINE' : 'UNPLUGGED'}</text>
    </g>`;
  });
  svg.innerHTML = out;
}

// Populate Python summary table
document.getElementById('py-table').innerHTML = PY_DATA.scaling.map(r =>
  `n=${String(r.n).padStart(4,' ')} | Naive: <b>${r.naive_ms}ms</b> → CELF+DSU: <b style="color:var(--green)">${r.celf_dsu_ms}ms (${r.speedup}×)</b> | O(1): <b style="color:var(--sky)">${r.o1_bypass_us}µs</b>`
).join('<br>');

runLiveRace();
</script>
</body>
</html>
"""

out_html = HERE / "SMART-LINK-Cluster-Lab.html"
out_html.write_text(HTML.replace("__PY_JSON__", json.dumps(DATA)))
print(f"✔ Built interactive offline lab -> {out_html} ({out_html.stat().st_size // 1024} KB)")
