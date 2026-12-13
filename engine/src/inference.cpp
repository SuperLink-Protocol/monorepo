// inference.cpp — implementation of the SMART-LINK engine (paper §Backbone, §Spectrum, §Recovery)
#include "inference.hpp"

#include <algorithm>
#include <cctype>
#include <functional>
#include <queue>

#include "smartlink_core.h"

namespace sl {

bool Engine::alive(uint8_t id) const {
  auto it = nodes.find(id);
  return it != nodes.end() && it->second.online && !it->second.forced_off;
}

std::string Engine::name_of(uint8_t id) const {
  auto it = nodes.find(id);
  return it == nodes.end() || it->second.name.empty() ? "node-" + std::to_string(id) : it->second.name;
}

int Engine::find(const std::string& q) const {
  std::string l = q;
  std::transform(l.begin(), l.end(), l.begin(), [](unsigned char c) { return (char)std::tolower(c); });
  for (auto& kv : nodes) {
    std::string n = kv.second.name;
    std::transform(n.begin(), n.end(), n.begin(), [](unsigned char c) { return (char)std::tolower(c); });
    if (n == l || std::to_string(kv.first) == l) return kv.first;
  }
  return -1;
}

// Candidate graph G0: an edge exists when either endpoint reports hearing the other directly.
std::vector<std::pair<Edge, double>> Engine::candidates() const {
  std::set<Edge> es;
  for (auto& kv : nodes) {
    if (!alive(kv.first)) continue;
    for (uint8_t n : kv.second.nbrs)
      if (n != kv.first && alive(n)) es.insert(mk(kv.first, n));
  }
  std::vector<std::pair<Edge, double>> out;
  for (auto& e : es)
    if (!cut.count(e)) out.push_back({e, 1.0});
  std::sort(out.begin(), out.end(), [](const std::pair<Edge, double>& x, const std::pair<Edge, double>& y) {
    if (x.second != y.second) return x.second < y.second;
    return x.first < y.first;
  });
  return out;
}

void Engine::rebuild(bool keep_recovery) {
  if (!keep_recovery) erec.clear();
  auto cand = candidates();
  links.clear();

  // --- Kruskal MST backbone T
  std::map<uint8_t, uint8_t> par;
  for (auto& kv : nodes) par[kv.first] = kv.first;
  std::function<uint8_t(uint8_t)> fnd = [&](uint8_t x) { while (par[x] != x) x = par[x] = par[par[x]]; return x; };
  std::vector<std::pair<Edge, double>> nontree;
  std::map<uint8_t, std::vector<uint8_t>> tadj;
  for (auto& c : cand) {
    uint8_t a = fnd(c.first.first), b = fnd(c.first.second);
    if (a != b) {
      par[a] = b;
      links.push_back({c.first.first, c.first.second, c.second, 'T', -1});
      tadj[c.first.first].push_back(c.first.second);
      tadj[c.first.second].push_back(c.first.first);
    } else {
      nontree.push_back(c);
    }
  }

  // --- Fundamental cycle of each non-tree edge = tree path between its endpoints
  auto tree_path = [&](uint8_t s, uint8_t d) {
    std::map<uint8_t, uint8_t> prev;
    std::queue<uint8_t> q;
    q.push(s); prev[s] = s;
    while (!q.empty()) {
      uint8_t u = q.front(); q.pop();
      if (u == d) break;
      for (uint8_t v : tadj[u]) if (!prev.count(v)) { prev[v] = u; q.push(v); }
    }
    std::set<Edge> p;
    if (!prev.count(d)) return p;
    for (uint8_t x = d; x != s; x = prev[x]) p.insert(mk(x, prev[x]));
    return p;
  };

  // --- CELF Lazy Submodular Greedy backup selection: max F(S) = |Cov(S)| + O(1) bypass[e] cache
  std::set<Edge> covered;
  bypass.clear();
  std::vector<std::set<Edge>> cyc;
  cyc.reserve(nontree.size());
  for (auto& e : nontree) cyc.push_back(tree_path(e.first.first, e.first.second));

  struct CelfItem {
    size_t gain;
    size_t idx;
    int round;
    bool operator<(const CelfItem& o) const {
      if (gain != o.gain) return gain < o.gain;
      return idx > o.idx;  // deterministic tie-break by lower index
    }
  };
  std::priority_queue<CelfItem> pq;
  for (size_t i = 0; i < nontree.size(); i++) {
    if (!cyc[i].empty()) pq.push({cyc[i].size(), i, -1});
  }

  for (int round = 0; round < budget && !pq.empty(); round++) {
    int best = -1;
    while (!pq.empty()) {
      auto top = pq.top();
      pq.pop();
      if (top.round == round) {
        best = (int)top.idx;
        break;
      }
      size_t g = 0;
      for (auto& te : cyc[top.idx])
        if (!covered.count(te)) g++;
      if (g == 0) continue;
      if (pq.empty() || g > pq.top().gain || (g == pq.top().gain && top.idx < pq.top().idx)) {
        best = (int)top.idx;
        break;
      }
      pq.push({g, top.idx, round});
    }
    if (best < 0) break;
    Edge chord = nontree[best].first;
    for (auto& te : cyc[best]) {
      if (!covered.count(te)) {
        covered.insert(te);
        bypass[te] = chord;  // O(1) pre-computed failover table (Lemma 3.1)
      }
    }
    links.push_back({chord.first, chord.second, nontree[best].second, 'B', -1});
  }
  size_t tree_n = 0;
  for (auto& l : links) if (l.kind == 'T') tree_n++;
  bridges = (int)(tree_n - covered.size());
  coverage = tree_n ? (double)covered.size() / tree_n : 1.0;

  // --- Persisting on-demand recovery links E_rec
  for (auto& e : erec) {
    bool present = false;
    for (auto& l : links) if (mk(l.a, l.b) == e) present = true;
    if (!present && alive(e.first) && alive(e.second) && !cut.count(e))
      links.push_back({e.first, e.second, 1.0, 'R', -1});
  }
  assign_carriers();
}

bool Engine::instant_bypass(Edge cut_edge, Edge& out_chord) const {
  auto it = bypass.find(mk(cut_edge.first, cut_edge.second));
  if (it == bypass.end()) return false;
  Edge chord = it->second;
  if (!alive(chord.first) || !alive(chord.second) || cut.count(chord)) return false;
  out_chord = chord;
  return true;
}

// Conflict graph H_c: Dual-Polarization (V/H) List-T-DSATUR + LCV + 1-Step Kempe Recoloring.
// Each channel is a (carrier_idx, pol) pair: orthogonal V/H (Malus cos^2(90°)=0) may reuse frequency!
void Engine::assign_carriers() {
  size_t m = links.size();
  std::vector<std::vector<size_t>> conf(m);
  for (size_t i = 0; i < m; i++)
    for (size_t j = i + 1; j < m; j++) {
      auto& x = links[i]; auto& y = links[j];
      if (x.a == y.a || x.a == y.b || x.b == y.a || x.b == y.b) { conf[i].push_back(j); conf[j].push_back(i); }
    }
  for (auto& l : links) { l.cidx = -1; l.pol = 'V'; }
  std::vector<bool> done(m, false);

  struct Chan { int c; char p; };
  std::vector<Chan> palette;
  for (int c = 0; c < SL_NUM_CARRIERS; c++) {
    if (jammed.count(c)) continue;
    palette.push_back({c, 'V'});
    if (dual_pol) palette.push_back({c, 'H'});
  }

  auto clashes = [&](Chan a, Chan b) {
    if (dual_pol && a.p != b.p) return false;  // Malus's Law: orthogonal V vs H isolation!
    return std::abs((int)SL_CARRIERS_KHZ[a.c] - (int)SL_CARRIERS_KHZ[b.c]) < 9;
  };

  auto valid_chans = [&](size_t idx) {
    std::vector<Chan> avail;
    for (auto ch : palette) {
      bool ok = true;
      for (size_t n : conf[idx]) {
        if (links[n].cidx >= 0 && clashes(ch, {links[n].cidx, links[n].pol})) { ok = false; break; }
      }
      if (ok) avail.push_back(ch);
    }
    return avail;
  };

  for (size_t step = 0; step < m; step++) {
    int pick = -1;
    bool pick_rec = false;
    size_t best_rem = 9999;
    size_t best_deg = 0;
    std::vector<Chan> pick_avail;

    for (size_t i = 0; i < m; i++) {
      if (done[i]) continue;
      bool is_rec = (links[i].kind == 'R');
      auto avail = valid_chans(i);
      size_t rem = avail.size();
      size_t deg = conf[i].size();
      bool better = false;
      if (pick < 0) better = true;
      else if (is_rec != pick_rec) better = is_rec;
      else if (rem != best_rem) better = (rem < best_rem);
      else if (deg != best_deg) better = (deg > best_deg);
      if (better) {
        pick = (int)i;
        pick_rec = is_rec;
        best_rem = rem;
        best_deg = deg;
        pick_avail = std::move(avail);
      }
    }
    if (pick < 0) break;
    done[pick] = true;
    if (!pick_avail.empty()) {
      // Least-Constraining Value (LCV): pick (freq, pol) blocking fewest uncolored neighbors
      Chan best_ch = pick_avail[0];
      if (pick_avail.size() > 1) {
        size_t best_cost = 999999;
        for (auto ch : pick_avail) {
          size_t cost = 0;
          for (size_t nb : conf[pick]) {
            if (done[nb]) continue;
            for (auto nch : valid_chans(nb))
              if (clashes(ch, nch)) cost++;
          }
          if (cost < best_cost) { best_cost = cost; best_ch = ch; if (cost == 0) break; }
        }
      }
      links[pick].cidx = best_ch.c;
      links[pick].pol = best_ch.p;
    } else {
      // 1-step Kempe local recolor: relocate a single blocking neighbor to free a slot
      for (auto ch : palette) {
        std::vector<size_t> blockers;
        for (size_t nb : conf[pick])
          if (links[nb].cidx >= 0 && clashes(ch, {links[nb].cidx, links[nb].pol})) blockers.push_back(nb);
        if (blockers.size() == 1) {
          size_t nb = blockers[0];
          int old_c = links[nb].cidx; char old_p = links[nb].pol;
          links[nb].cidx = -1;
          bool moved = false;
          for (auto alt : palette) {
            if ((alt.c == old_c && alt.p == old_p) || clashes(alt, ch)) continue;
            bool ok = true;
            for (size_t x : conf[nb])
              if (links[x].cidx >= 0 && clashes(alt, {links[x].cidx, links[x].pol})) { ok = false; break; }
            if (ok) {
              links[nb].cidx = alt.c; links[nb].pol = alt.p;
              links[pick].cidx = ch.c; links[pick].pol = ch.p;
              moved = true;
              break;
            }
          }
          if (moved) break;
          links[nb].cidx = old_c; links[nb].pol = old_p;
        }
      }
    }
  }
}

int Engine::carrier_of(uint8_t a, uint8_t b) const {
  for (auto& l : links) if (mk(l.a, l.b) == mk(a, b)) return l.cidx;
  return -1;
}

bool Engine::shortest(uint8_t s, uint8_t d, bool full, std::vector<uint8_t>& path) const {
  std::map<uint8_t, std::vector<std::pair<uint8_t, double>>> adj;
  if (full) {
    for (auto& c : candidates()) {
      adj[c.first.first].push_back({c.first.second, c.second});
      adj[c.first.second].push_back({c.first.first, c.second});
    }
  } else {
    for (auto& l : links) {
      if (l.cidx < 0) continue;
      adj[l.a].push_back({l.b, l.cost});
      adj[l.b].push_back({l.a, l.cost});
    }
  }
  std::map<uint8_t, double> dist;
  std::map<uint8_t, uint8_t> prev;
  using QE = std::pair<double, uint8_t>;
  std::priority_queue<QE, std::vector<QE>, std::greater<QE>> pq;
  dist[s] = 0; pq.push({0, s});
  while (!pq.empty()) {
    auto [c, u] = pq.top(); pq.pop();
    if (c > dist[u]) continue;
    if (u == d) break;
    for (auto& [v, w] : adj[u]) {
      double nc = c + w;
      if (!dist.count(v) || nc < dist[v]) { dist[v] = nc; prev[v] = u; pq.push({nc, v}); }
    }
  }
  if (!dist.count(d)) return false;
  path.clear();
  for (uint8_t x = d; x != s; x = prev[x]) path.push_back(x);
  path.push_back(s);
  std::reverse(path.begin(), path.end());
  return true;
}

bool Engine::route(uint8_t src, uint8_t dst, Route& out) {
  out = Route{};
  if (!alive(src) || !alive(dst) || src == dst) return false;
  std::vector<uint8_t> p;
  if (!shortest(src, dst, false, p)) {
    // On-demand corridor repair: E_rec = Q0 \ (E_T ∪ S), activated outside budget k
    std::vector<uint8_t> corridor;
    if (!shortest(src, dst, true, corridor)) return false;
    for (size_t i = 0; i + 1 < corridor.size(); i++) {
      Edge e = mk(corridor[i], corridor[i + 1]);
      bool active = false;
      for (auto& l : links) if (mk(l.a, l.b) == e && l.cidx >= 0) active = true;
      if (!active) { erec.insert(e); out.erec.push_back(e); }
    }
    rebuild(true);
    if (!shortest(src, dst, false, p)) return false;
    out.repaired = true;
  }
  out.ids = p;
  for (size_t i = 0; i + 1 < p.size(); i++) out.cidx.push_back((uint8_t)carrier_of(p[i], p[i + 1]));
  return true;
}

}  // namespace sl
