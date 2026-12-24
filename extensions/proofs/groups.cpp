#include <algorithm>
#include <cstdint>
#include <vector>
using namespace std;
using U = uint64_t;
const int K = 132;
struct Bits {
  U missing[K], right[K];
};
struct Opt {
  int lower, cost;
  unsigned m;
  U occ;
  Bits b;
};
struct Group {
  U pos[32][K] = {};
  int n = 0, slot[32], ord[8], floor[9], best;
  long long nodes = 0;
  unsigned mask;
  Bits work[9] = {};
  vector<Opt> opt[8];
  // Runs of available right matches propagate a blocked left separator by
  // carries.
  int minimum(int level, const Bits &old, const Bits &add) {
    auto &out = work[level + 1];
    int sum = 0;
    for (int b = 0; b < n; b++) {
      U x = old.missing[b] | add.missing[b], y = old.right[b] | add.right[b];
      out.missing[b] = x;
      out.right[b] = y;
      U start = x & y;
      sum += __builtin_popcountll((x | ((y + start) ^ y ^ start)) & ~y &
                                  active[level][b]);
    }
    return sum * 15000;
  }
  U active[8][K];
  // Undecided labels break runs. The suffix floor only charges isolated misses.
  void visit(int j, int cost, int loss, U used, unsigned m) {
    if (j == 8) {
      best = cost + loss;
      mask = m;
      return;
    }
    int base = cost + floor[j + 1], next = ord[j];
    for (auto &o : opt[next]) {
      if (base + loss + o.lower >= best)
        break;
      if (o.occ & used)
        continue;
      ++nodes;
      int v = minimum(j, work[j], o.b);
      if (base + o.cost + v < best)
        visit(j + 1, cost + o.cost, v, used | o.occ, m | o.m);
    }
  }
  int solve(const int *p, unsigned ban, int upper) {
    for (int j = 0; j < 8; j++) {
      ord[j] = j;
      auto &v = opt[j];
      v.clear();
      v.reserve(16);
      for (unsigned k = 0; k < 16; k++) {
        unsigned m = k << (j * 4);
        if (ban & m)
          continue;
        int c = 0;
        U s = 0;
        bool ok = true;
        for (unsigned r = m; r; r &= r - 1) {
          int i = __builtin_ctz(r);
          c += p[i];
          U b = 1ULL << slot[i];
          if (s & b)
            ok = false;
          s |= b;
        }
        if (!ok)
          continue;
        v.emplace_back();
        auto &o = v.back();
        o.m = m;
        o.cost = c;
        o.occ = s;
        for (int b = 0; b < n; b++) {
          U x = o.b.missing[b] =
              ((k & 1) ? 0 : pos[j * 4][b]) | ((k & 2) ? 0 : pos[j * 4 + 1][b]);
          U y = o.b.right[b] = ((k & 4) ? pos[j * 4 + 2][b] : 0) |
                               ((k & 8) ? pos[j * 4 + 3][b] : 0);
          c += 15000 * __builtin_popcountll(x & ~y);
        }
        o.lower = c;
      }
      sort(v.begin(), v.end(),
           [](const Opt &a, const Opt &b) { return a.lower < b.lower; });
    }
    auto key = [&](int j) {
      auto &v = opt[j];
      int weight = 0;
      for (const auto &o : v)
        weight += max(0, 3000000 - (o.lower - v[0].lower));
      int count = 0;
      for (int b = 0; b < n; b++)
        count += __builtin_popcountll(pos[4 * j][b] | pos[4 * j + 1][b]);
      return 15000000LL * count / weight;
    };
    sort(ord, ord + 8, [&](int i, int j) { return key(i) > key(j); });
    floor[8] = 0;
    for (int j = 7; j >= 0; j--)
      floor[j] = floor[j + 1] + opt[ord[j]][0].lower;
    for (int j = 0; j < 8; j++)
      for (int b = 0; b < n; b++)
        active[j][b] = (j ? active[j - 1][b] : 0) | pos[4 * ord[j]][b] |
                       pos[4 * ord[j] + 1][b];
    // Optimizing a suffix on its own relaxes conflicts with earlier labels.
    // It gives a tighter floor than the sum of individual label costs.
    for (int j = 4; j >= 1; j--) {
      for (int h = j; h < 8; h++)
        for (int b = 0; b < n; b++)
          active[h][b] &= ~active[j - 1][b];
      work[j] = {};
      best = upper;
      visit(j, 0, 0, 0, 0);
      floor[j] = best;
      for (int h = j; h < 8; h++)
        for (int b = 0; b < n; b++)
          active[h][b] |= active[j - 1][b];
    }
    best = upper;
    mask = 0;
    nodes = 0;
    visit(0, 0, 0, 0, 0);
    return best;
  }
};
Group g[10];
extern "C" void setup(int j, int n, int *s, U *pos) {
  auto &a = g[j];
  a.n = n;
  for (int i = 0; i < 32; i++) {
    a.slot[i] = s[i];
    for (int k = 0; k < n; k++)
      a.pos[i][k] = pos[i * n + k];
  }
}
extern "C" long long solve(int j, int *p, unsigned ban, int upper,
                           unsigned *out) {
  auto &a = g[j];
  int b = a.solve(p, ban, upper);
  out[0] = b;
  out[1] = a.mask;
  return a.nodes;
}
