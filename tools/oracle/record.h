// Writes what NodeLpHook::solve is asked, for replay by kernels alone.
// Little-endian. Each record: u32 tag, u32 hook id, then
//  1 LP: i32 n, m, nz; double offset; i32 start[n+1], index[nz]; double value[nz],
//        cost[n], cl[n], cu[n], rl[m], ru[m]
//  2 request: u32 flags (1 branching, 2 fixed, 4 second try), i32 limit, double cutoff,
//        u32 nb; {u32 var, u32 status} x nb   changes of the basis since the last request
//        u32 nc; {u32 col, u32 pad, double l, u} x nc   and of the bounds
// Both changes are against all statuses 255 and the bounds of the LP after an LP record.
#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
struct NodeLpRecorder {
  std::vector<uint8_t> basis;
  std::vector<double> l, u;
  uint32_t id = 0;
  static FILE* file() {
    static FILE* f = [] {
      const char* p = std::getenv("NODE_LP_RECORD");
      return p ? std::fopen(p, "wb") : nullptr;
    }();
    return f;
  }
  static size_t& left() {
    static size_t bytes = std::getenv("NODE_LP_BYTES") ? std::atoll(std::getenv("NODE_LP_BYTES")) : size_t{40} << 20;
    return bytes;
  }
  static uint32_t next() { static uint32_t n = 0; return ++n; }
  template <class T> static void put(std::vector<char>& b, const T* p, size_t k) {
    const char* q = (const char*)p;
    b.insert(b.end(), q, q + k * sizeof(T));
  }
  template <class T> static void one(std::vector<char>& b, T x) { put(b, &x, 1); }
  static bool flush(const std::vector<char>& b) {
    if (b.size() > left()) { left() = 0; return false; }
    left() -= b.size();
    std::fwrite(b.data(), 1, b.size(), file());
    std::fflush(file());
    return true;
  }
  void lp(const HighsLp& lp) {
    if (!file() || !left()) return;
    if (!id) id = next();
    std::vector<char> b;
    const int n = lp.num_col_, m = lp.num_row_, nz = lp.a_matrix_.start_[n];
    one<uint32_t>(b, 1); one(b, id); one(b, n); one(b, m); one(b, nz); one(b, lp.offset_);
    put(b, lp.a_matrix_.start_.data(), n + 1); put(b, lp.a_matrix_.index_.data(), nz);
    put(b, lp.a_matrix_.value_.data(), nz); put(b, lp.col_cost_.data(), n);
    put(b, lp.col_lower_.data(), n); put(b, lp.col_upper_.data(), n);
    put(b, lp.row_lower_.data(), m); put(b, lp.row_upper_.data(), m);
    flush(b);
    basis.assign(n + m, 255); l = lp.col_lower_; u = lp.col_upper_;
  }
  void request(const HighsLp& lp, const HighsBasis& bs, double cutoff, int limit, uint32_t flags) {
    if (!file() || !left() || !id) return;
    std::vector<char> b, c;
    const int n = lp.num_col_, m = lp.num_row_;
    one<uint32_t>(b, 2); one(b, id); one(b, flags); one(b, limit); one(b, cutoff);
    uint32_t k = 0;
    for (int j = 0; j < n + m; j++) {
      const uint8_t s = (uint8_t)(j < n ? bs.col_status[j] : bs.row_status[j - n]);
      if (s != basis[j]) { basis[j] = s; one<uint32_t>(c, j); one<uint32_t>(c, s); k++; }
    }
    one(b, k); put(b, c.data(), c.size()); c.clear(); k = 0;
    for (int j = 0; j < n; j++)
      if (std::memcmp(&l[j], &lp.col_lower_[j], 8) || std::memcmp(&u[j], &lp.col_upper_[j], 8)) {
        l[j] = lp.col_lower_[j]; u[j] = lp.col_upper_[j];
        one<uint32_t>(c, j); one<uint32_t>(c, 0); one(c, l[j]); one(c, u[j]); k++;
      }
    one(b, k); put(b, c.data(), c.size());
    flush(b);
  }
};
