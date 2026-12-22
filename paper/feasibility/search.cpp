// Integer verification of an eight-wave absolute-error fit, independent of SciPy.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <vector>
#if defined(__ARM_NEON) && !defined(SCALAR)
#include <arm_neon.h>
#endif

using Signal = std::array<int8_t, 16>;
using Shifts = std::array<int, 8>;
using Waves = std::array<std::array<Signal, 16>, 8>;
using Observations = std::array<Signal, 3>;

int loss(const Signal& a, const Signal& b, const Observations& data) {
#if defined(__ARM_NEON) && !defined(SCALAR)
    // Partial sums are in [-40,40]. Each byte difference is unsigned.
    int8x16_t p = vaddq_s8(vld1q_s8(a.data()), vld1q_s8(b.data()));
    uint16x8_t s = vpaddlq_u8(vabdq_s8(p,vld1q_s8(data[0].data())));
    for (int j=1; j<3; ++j)
        s = vpadalq_u8(s,vabdq_s8(p,vld1q_s8(data[j].data())));
    return vaddvq_u16(s);
#else
    int sum = 0;
    for (int x=0; x<16; ++x)
        for (auto& row : data) sum += std::abs(a[x]+b[x]-row[x]);
    return sum;
#endif
}

Signal predict(const Waves& w, const Shifts& p, int omit=-1) {
    Signal a{};
    for (int k=0; k<8; ++k)
        if (k != omit)
            for (int x=0; x<16; ++x) a[x] += w[k][p[k]][x];
    return a;
}

struct Result {
    int best = std::numeric_limits<int>::max();
    Shifts shifts{};
    uint64_t examined = 0;
};

Result search(const Waves& w, const Observations& data, int side, int cutoff, bool reverse) {
    Result r;
    // A successful witness can save a full enumeration. Only enumeration can certify failure.
    if (cutoff >= 0) {
        std::mt19937 rng(87311);
        for (int start=0; start<48; ++start) {
            Shifts p;
            for (int& i : p) i = rng()%side;
            for (int pass=0; pass<6; ++pass) {
                Shifts previous = p;
                for (int k=0; k<8; ++k) {
                    Signal rest = predict(w,p,k);
                    int current = std::numeric_limits<int>::max();
                    for (int j=0; j<side; ++j) {
                        int value = loss(rest, w[k][j], data);
                        if (value < current) { current = value; p[k] = j; }
                    }
                    if (current <= cutoff) return Result{current,p,0};
                }
                if (previous == p) break;
            }
        }
    }
    Shifts order = reverse ? Shifts{7,5,3,1,6,4,2,0} : Shifts{0,1,2,3,4,5,6,7};
    int n = side*side*side*side;
    std::vector<Signal> left(n), right(n);
    for (int i=0; i<n; ++i) {
        int q = i;
        for (int j=0; j<4; ++j, q/=side) {
            for (int x=0; x<16; ++x) {
                left[i][x] += w[order[j]][q%side][x];
                right[i][x] += w[order[j+4]][q%side][x];
            }
        }
    }
    for (int i=0; i<n; ++i) {
        for (int j=0; j<n; ++j) {
            int value = loss(left[i],right[j],data);
            if (value < r.best) {
                r.best = value;
                int a=i, b=j;
                for (int k=0; k<4; ++k, a/=side, b/=side) {
                    r.shifts[order[k]] = a%side;
                    r.shifts[order[k+4]] = b%side;
                }
                if (value <= cutoff) {
                    r.examined = uint64_t(i)*n+j+1;
                    return r;
                }
            }
        }
    }
    r.examined = uint64_t(n)*n;
    return r;
}

int number(int low, int high) {
    int x;
    if (!(std::cin >> x) || x<low || x>high) throw std::runtime_error("Bad input");
    return x;
}

int main() {
    int side=number(1,16), cutoff=number(-1,10000), reverse=number(0,1);
    Waves w{};
    Observations data{};
    for (auto& row : w) {
        for (auto& x : row[0]) x=number(-10,10);
        for (int j=1; j<16; ++j)
            for (int x=0; x<16; ++x) row[j][x]=row[0][(x+16-j)%16];
    }
    for (auto& row : data) for (auto& y : row) y=number(-128,127);
    Result r=search(w,data,side,cutoff,reverse);
    std::cout << r.best << " " << r.examined;
    for (int v : r.shifts) std::cout << " " << v;
    std::cout << "\n";
}
