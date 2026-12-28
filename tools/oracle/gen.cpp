// Random sessions for the kernels: gen SEED HOOKS STEPS SIZE > FILE. Runs the C++ kernel to know the bases that
// a search would start from.
#define main replay_main
#include "replay.cpp"
#undef main
#include <random>
static void put(const void* p, size_t k) { fwrite(p, 1, k, stdout); }
template <class T> void one(T x) { put(&x, sizeof x); }
template <class T> void all(const std::vector<T>& v) { put(v.data(), v.size() * sizeof(T)); }
int main(int argc, char** argv) {
  std::mt19937_64 rnd(atoll(argv[1])); const int hooks = atoi(argv[2]), steps = atoi(argv[3]), size = atoi(argv[4]);
  auto below = [&](int k) { return (int)(rnd() % k); };
  for (int id = 1; id <= hooks; id++) {
    Lp p; const int kind = below(6); p.n = 2 + below(size); p.m = 1 + below(std::max(1, size * 3 / 4)); p.off = below(3) ? 0 : below(100) - 50;
    const int fill = 1 + below(kind == 5 ? 12 : 5);
    p.st = {0}; std::vector<double> x0(p.n);
    for (int j = 0; j < p.n; j++) {
      std::vector<char> used(p.m);
      for (int e = below(fill + 1) + (p.m > 3); e > 0; e--) used[below(p.m)] = 1;
      for (int i = 0; i < p.m; i++) if (used[i]) {
        p.ix.push_back(i);
        double v = kind == 0 ? 1 : kind == 1 ? (1 + below(9)) * (below(2) ? 0.5 : -1) : kind == 2 ? std::ldexp(1 + below(8) / 8.0, below(13) - 6) * (below(3) ? 1 : -1) : (below(2) ? 1 : -1) * (1 + below(20));
        p.v.push_back(v);
      }
      p.st.push_back(p.ix.size());
      p.c.push_back(kind == 0 && below(2) ? 1 : below(5) ? below(41) - 20 : 0);
      p.l.push_back(below(12) ? 0 : -(double)below(5)); p.u.push_back(below(3) ? 1 + below(3) : below(4) ? 10 : nodelp::INF);
      if (p.c[j] < 0 && p.u[j] == nodelp::INF && below(3)) p.u[j] = 7;
      if (below(25) == 0) { p.l[j] = -nodelp::INF; if (below(2)) p.u[j] = nodelp::INF; }
      const double lo = p.l[j] == -nodelp::INF ? -3 : p.l[j], hi = p.u[j] == nodelp::INF ? lo + 5 : p.u[j];
      x0[j] = lo + (hi - lo) * below(5) / 4;
    }
    std::vector<double> act(p.m);
    for (int j = 0; j < p.n; j++) for (int e = p.st[j]; e < p.st[j + 1]; e++) act[p.ix[e]] += p.v[e] * x0[j];
    for (int i = 0; i < p.m; i++) {
      const int t = below(8); const double s = below(3);
      p.rl.push_back(t < 3 ? -nodelp::INF : t == 7 ? act[i] : act[i] - s); p.ru.push_back(t >= 3 && t < 6 ? nodelp::INF : t == 7 ? act[i] : act[i] + s);
    }
    Hook h; h.K.maxup = below(3) ? 4 + below(12) : 48; h.K.maxSnaps = below(3) ? 40 : 3;
    one<uint32_t>(3); one<uint32_t>(id); one<uint32_t>(h.K.maxup); one<uint32_t>(h.K.maxSnaps);
    auto lp = [&] { one<uint32_t>(1); one<uint32_t>(id); one(p.n); one(p.m); one<int>(p.ix.size()); one(p.off); all(p.st); all(p.ix); all(p.v); all(p.c); all(p.l); all(p.u); all(p.rl); all(p.ru); h.set(p); };
    lp();
    const int N = p.n + p.m; std::vector<uint8_t> slack(N, 0), stat(N, 255), want; for (int i = p.n; i < N; i++) slack[i] = 1;
    std::vector<std::vector<uint8_t>> bases = {slack}; std::vector<double> l = p.l, u = p.u;
    for (int s = 0; s < steps; s++) {
      if (s && below(40) == 0) { for (double& c : p.c) if (below(2)) c += below(5) - 2; lp(); stat.assign(N, 255); l = p.l; u = p.u; }
      want = below(3) ? bases.back() : bases[below(bases.size())];
      Req r; r.flags = below(4) | (below(6) ? 0 : 8) | (below(15) ? 0 : 16); r.limit = below(12) ? 100000 : below(6);
      r.cutoff = below(3) || s == 0 ? nodelp::INF : h.K.z + below(30) - 5;
      for (int j = 0; j < N; j++) if (want[j] != stat[j]) { stat[j] = want[j]; r.basis.push_back(j); r.basis.push_back(want[j]); }
      for (int k = below(5); k > 0; k--) {
        const int j = below(p.n); double lo = p.l[j], hi = p.u[j];
        if (below(3)) { const double mid = std::floor((lo == -nodelp::INF ? -3 : lo) + below(4)); if (below(2)) lo = std::min(mid, hi); else hi = std::max(mid, lo); }
        l[j] = lo; u[j] = hi; bool had = false; for (auto& b : r.b) if ((int)b.j == j) { b.l = lo; b.u = hi; had = true; }
        if (!had) r.b.push_back({(uint32_t)j, 0, lo, hi});
      }
      one<uint32_t>(2); one<uint32_t>(id); one(r.flags); one(r.limit); one(r.cutoff); one<uint32_t>(r.basis.size() / 2); all(r.basis); one<uint32_t>(r.b.size()); all(r.b);
      const int status = h.solve(r);
      if (status == 3) bases = {slack}; else bases.push_back(h.claim);
      if (bases.size() > 30) bases.erase(bases.begin());
    }
  }
}
