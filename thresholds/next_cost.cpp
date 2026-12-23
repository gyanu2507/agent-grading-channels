// Find the least attainable fitting loss at or above a specified integer bound.
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>
#if defined(__ARM_NEON) && !defined(SCALAR)
#include <arm_neon.h>
#endif

using Vector = std::array<int8_t, 16>;
using Samples = std::array<Vector, 3>;
using Waves = std::array<Vector, 8>;

int read(int lo, int hi) {
    int v;
    if (!(std::cin >> v) || v < lo || v > hi) throw std::runtime_error("Invalid input");
    return v;
}

int loss(const Vector &a, const Vector &b, const Samples &samples) {
#if defined(__ARM_NEON) && !defined(SCALAR)
    // Eight waves of magnitude at most ten. Each unsigned difference fits one byte.
    auto prediction = vaddq_s8(vld1q_s8(a.data()), vld1q_s8(b.data()));
    auto sum = vpaddlq_u8(vabdq_s8(prediction, vld1q_s8(samples[0].data())));
    for (int m = 1; m < 3; ++m) {
        sum = vpadalq_u8(sum, vabdq_s8(prediction, vld1q_s8(samples[m].data())));
    }
    return vaddvq_u16(sum);
#else
    int total = 0;
    for (const auto &row : samples)
        for (int t = 0; t < 16; ++t) total += std::abs(a[t] + b[t] - row[t]);
    return total;
#endif
}

int main() {
    int side = read(1, 16), bound = read(0, 10000), alternate = read(0, 1);
    Waves waves{};
    Samples samples{};
    for (auto &row : waves) for (auto &v : row) v = read(-10, 10);
    for (auto &row : samples) for (auto &v : row) v = read(-128, 127);
    int n = side * side * side * side;
    std::vector<Vector> half[2] = {std::vector<Vector>(n), std::vector<Vector>(n)};
    auto index = [alternate](int group, int k) { return alternate ? 2*k+group : 4*group+k; };
    for (int g = 0; g < 2; ++g) {
        for (int i = 0; i < n; ++i) {
            int digits = i;
            for (int k = 0; k < 4; ++k, digits /= side) {
                const auto &wave = waves[index(g,k)];
                for (int t = 0; t < 16; ++t) half[g][i][t] += wave[(16+t-digits%side)%16];
            }
        }
    }
    int best = std::numeric_limits<int>::max();
    int match[2] = {};
    uint64_t examined = 0;
    for (int i = 0; i < n && best != bound; ++i) {
        for (int j = 0; j < n; ++j) {
            int cost = loss(half[0][i], half[1][j], samples);
            ++examined;
            if (cost >= bound && cost < best) {
                best = cost;
                match[0] = i;
                match[1] = j;
                if (best == bound) break;
            }
        }
    }
    if (best == std::numeric_limits<int>::max()) {
        std::cout << "-1 " << examined << "\n";
        return 0;
    }
    std::array<int, 8> shifts{};
    for (int g = 0; g < 2; ++g) {
        for (int k = 0; k < 4; ++k, match[g] /= side) shifts[index(g,k)] = match[g] % side;
    }
    std::cout << best << " " << examined;
    for (int shift : shifts) std::cout << " " << shift;
    std::cout << "\n";
}
