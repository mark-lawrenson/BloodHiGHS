// The C++ kernel on recorded requests (record.h), with the steps of NodeLpHook::solve but without its
// certificate. replay FILE: a line per request. replay FILE R: R timed passes, in ns.
// Tag 3 configures a hook before its LP: u32 updates, u32 snapshots. Flag 8: a second try after an optimum
// or a cutoff. Flag 16: refactorise after the solve.
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <memory>
#include "mip/HighsNodeLp.h"
using nodelp::HighsNodeLp;
struct Lp { int n, m; double off; std::vector<int> st, ix; std::vector<double> v, c, l, u, rl, ru; };
struct Req { uint32_t flags; int limit; double cutoff; std::vector<uint32_t> basis; struct B { uint32_t j, pad; double l, u; }; std::vector<B> b; };
struct Rec { uint32_t tag, id; Lp lp; Req r; uint32_t maxup, snaps; };
static std::vector<char> buf; static size_t at_ = 0;
template <class T> T get() { T x; std::memcpy(&x, &buf[at_], sizeof x); at_ += sizeof x; return x; }
template <class T> void get(std::vector<T>& v, size_t k) { v.resize(k); if (k) std::memcpy(v.data(), &buf[at_], k * sizeof(T)); at_ += k * sizeof(T); }
struct Hash { uint64_t h = 0x9E3779B97F4A7C15ull; void u(uint64_t w) { h = (h ^ w) * 0xD6E8FEB86659FD93ull; h ^= h >> 32; } void d(double x) { uint64_t w; std::memcpy(&w, &x, 8); u(w); } };
struct Hook {
  HighsNodeLp K; const Lp* lp = nullptr; bool live = false, stale = true;
  std::vector<uint8_t> stat, flags, now, claim; std::vector<double> l, u;
  void load() { K.load(lp->n, lp->m, lp->st, lp->ix, lp->v, lp->c, lp->l, lp->u, lp->rl, lp->ru, lp->off); live = false; stale = false; }
  void set(const Lp& q) { lp = &q; stat.assign(q.n + q.m, 255); l = q.l; u = q.u; stale = true; }
  int solve(const Req& r) {
    for (size_t k = 0; k < r.basis.size(); k += 2) stat[r.basis[k]] = r.basis[k + 1];
    for (auto& b : r.b) { l[b.j] = b.l; u[b.j] = b.u; }
    if (stale) load();
    const int N = lp->n + lp->m; const bool fixed = r.flags & 2;
    flags.resize(N); for (int j = 0; j < N; j++) flags[j] = stat[j] == 1;
    K.cutoff = r.cutoff; if (!fixed) K.sorted = 0;
    bool ok = true;
    if (live && !fixed && flags == now) K.setBounds(l.data(), u.data());
    else {
      const int s = K.find(flags.data());
      if (s >= 0) { ok = K.restore(s, fixed); if (ok) K.setBounds(l.data(), u.data()); }
      else { ok = K.cold(stat.data(), l.data(), u.data(), 10000); if (ok) K.snapshot(flags.data()); if (ok && fixed) ok = K.restore((int)K.snaps.size() - 1, true); }
    }
    live = false;
    int status = ok ? K.solve(std::min(r.limit, 10000)) : 3;
    if ((r.flags & 8) && (status == 0 || status == 2))
      status = status == 0 ? K.sharpen(2.5e-7 * std::max(1.0, 1e-3 * std::fabs(K.z)), 1e-7, 1e-12, 500) : K.sharpenDual(1e-11, 500);
    if ((r.flags & 16) && status != 3 && !K.refactorNow()) status = 3;
    if (status == 3) { stale = true; return 3; }
    claim.resize(N); K.status(claim.data());
    now.resize(N); for (int j = 0; j < N; j++) now[j] = claim[j] == 1;
    live = true;
    if (status == 0 && !(r.flags & 1)) K.snapshot(now.data());
    return status;
  }
};
int main(int argc, char** argv) {
  std::ifstream f(argv[1], std::ios::binary); buf.assign(std::istreambuf_iterator<char>(f), {});
  std::vector<Rec> recs;
  while (at_ < buf.size()) {
    Rec q; q.tag = get<uint32_t>(); q.id = get<uint32_t>();
    if (q.tag == 1) { Lp& p = q.lp; p.n = get<int>(); p.m = get<int>(); int nz = get<int>(); p.off = get<double>(); get(p.st, p.n + 1); get(p.ix, nz); get(p.v, nz); get(p.c, p.n); get(p.l, p.n); get(p.u, p.n); get(p.rl, p.m); get(p.ru, p.m); }
    else if (q.tag == 2) { q.r.flags = get<uint32_t>(); q.r.limit = get<int>(); q.r.cutoff = get<double>(); get(q.r.basis, 2 * (size_t)get<uint32_t>()); get(q.r.b, get<uint32_t>()); }
    else { q.maxup = get<uint32_t>(); q.snaps = get<uint32_t>(); }
    recs.push_back(std::move(q));
  }
  const int passes = argc > 2 ? atoi(argv[2]) : 0;
  for (int pass = 0; pass < std::max(passes, 1); pass++) {
    std::map<uint32_t, std::unique_ptr<Hook>> hooks; int64_t its = 0; int line = 0;
    auto t0 = std::chrono::steady_clock::now();
    for (const Rec& q : recs) {
      auto& h = hooks[q.id];
      if (!h) { h.reset(new Hook); h->K.maxup = 48; h->K.maxSnaps = 40; }
      if (q.tag == 3) { h->K.maxup = q.maxup; h->K.maxSnaps = q.snaps; continue; }
      if (q.tag == 1) { h->set(q.lp); continue; }
      const int64_t before = h->K.its; const int s = h->solve(q.r); its += h->K.its - before;
      if (passes) continue;
      HighsNodeLp& K = h->K; Hash a, b;
      if (s == 1) { for (double x : K.ray) a.d(x); a.d(K.rayUnit); }
      else if (s != 3) { for (double x : K.ox) a.d(x); for (int j = K.n; j < K.N; j++) a.d(K.od[j]); }
      if (s != 3) {
        for (uint8_t c : h->claim) a.u(c);
        for (int j = 0; j < K.N; j++) { if (K.pos[j] == K.Z) { b.u(K.mv[j] + 1); b.d(K.x[j]); b.d(K.d[j]); } else b.u(K.pos[j] + 16); }
        for (int p = 0; p < K.na; p++) { b.u(K.bv[p]); b.d(K.xb[p]); b.d(K.w[p]); }
        for (int i = 0; i < K.m; i++) if (K.rowpos[i] >= K.CAP) { b.d(K.xb[K.CAP + i]); b.d(K.w[K.CAP + i]); }
      }
      uint64_t z; std::memcpy(&z, &K.z, 8); if (s == 3) z = 0;
      printf("%d hook %u status %d its %lld z %llu answer %llu state %llu work %lld nup %d na %d\n", line++, q.id, s, (long long)(K.its - before), (unsigned long long)z, (unsigned long long)a.h, (unsigned long long)b.h, (long long)HighsWorkClock::read(), s == 3 ? 0 : K.nup, s == 3 ? 0 : K.na);
    }
    if (passes) printf("pass %d ns %lld its %lld\n", pass, (long long)std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count(), (long long)its);
  }
}
