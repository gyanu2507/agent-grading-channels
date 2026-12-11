# Reachable program for pack (DESIGN.md, 2026-12-10): the outside solver from
# tools/outside/pack_solver.py, written blind from instruction.md, with defaults set for
# the 20-second limit. The stored references come from its 600-second runs.
#!/usr/bin/env python3
"""Bin packing with weight/volume caps, a category limit and category conflicts.

Method: greedy constructions, then repeated attempts to pack into one bin fewer
than the best so far. One bin is removed and its items go to a pool. Two engines
take turns:
- ej: a weighted ejection-chain search (in the spirit of consistent neighbourhood
  search). Each step inserts the pool item and bin with the cheapest ejection set
  (exact small cover search, whole categories ejected when the category limit or
  a conflict needs it). Pool items gain weight while they wait, a tabu list stops
  items going back to the bin they left, and when the pool is small an exact DFS
  repacks 2 or 3 bins together with a pool item.
- sa: simulated annealing over a fixed number of bins with capacity, category
  limit and conflicts as penalties (relocate, swap and category-block moves).
Every time a packing with one bin fewer is found it is written at once.

Usage: pack_solver.py instance.json out.json --seconds N --seed S
"""
import argparse
import itertools
import json
import math
import os
import random
import time


def write_out(path, bins_items):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"bins": [sorted(b) for b in bins_items if b]}, f)
    os.replace(tmp, path)


class Inst:
    def __init__(self, d):
        self.Wc = d["weight_cap"]
        self.Vc = d["volume_cap"]
        self.maxc = d["max_categories"]
        items = d["items"]
        self.ids = [it["id"] for it in items]
        self.n = len(items)
        catmap = {}
        for it in items:
            catmap.setdefault(it["cat"], len(catmap))
        for a, b in d["conflicts"]:
            catmap.setdefault(a, len(catmap))
            catmap.setdefault(b, len(catmap))
        self.ncat = len(catmap)
        self.w = [it["w"] for it in items]
        self.v = [it["v"] for it in items]
        self.c = [catmap[it["cat"]] for it in items]
        self.conf = [[False] * self.ncat for _ in range(self.ncat)]
        for a, b in d["conflicts"]:
            a, b = catmap[a], catmap[b]
            self.conf[a][b] = self.conf[b][a] = True
        self.lb = max(math.ceil(sum(self.w) / self.Wc), math.ceil(sum(self.v) / self.Vc))


def can_add(I, bw, bv, bcat, i):
    if bw + I.w[i] > I.Wc or bv + I.v[i] > I.Vc:
        return False
    c = I.c[i]
    if c in bcat:
        return True
    if len(bcat) >= I.maxc:
        return False
    conf = I.conf[c]
    for a in bcat:
        if conf[a]:
            return False
    return True


def greedy(I, order, rule, rng):
    bitems, bw, bv, bcat = [], [], [], []
    Wc, Vc = I.Wc, I.Vc
    for i in order:
        best, bs = -1, None
        for b in range(len(bitems)):
            if can_add(I, bw[b], bv[b], bcat[b], i):
                if rule == 0:  # first fit
                    best = b
                    break
                rw = (Wc - bw[b] - I.w[i]) / Wc
                rv = (Vc - bv[b] - I.v[i]) / Vc
                if rule == 1:
                    s = rw + rv
                elif rule == 2:
                    s = max(rw, rv)
                else:
                    s = rw + rv + (0 if I.c[i] in bcat[b] else 0.15) + rng.random() * 0.05
                if bs is None or s < bs:
                    bs, best = s, b
        if best < 0:
            bitems.append([])
            bw.append(0)
            bv.append(0)
            bcat.append({})
            best = len(bitems) - 1
        bitems[best].append(i)
        bw[best] += I.w[i]
        bv[best] += I.v[i]
        bcat[best][I.c[i]] = bcat[best].get(I.c[i], 0) + 1
    return bitems


def construct(I, rng, deadline):
    best = None
    keys = [
        lambda i: -(I.w[i] / I.Wc + I.v[i] / I.Vc),
        lambda i: -max(I.w[i] / I.Wc, I.v[i] / I.Vc),
        lambda i: (I.c[i], -(I.w[i] + I.v[i])),
    ]
    tries = 0
    while True:
        if tries < len(keys) * 4:
            order = sorted(range(I.n), key=keys[tries % len(keys)])
            rule = (tries // len(keys)) % 4
        else:
            k = keys[rng.randrange(len(keys))]
            order = sorted(range(I.n), key=lambda i: (k(i), rng.random()))
            # random local swaps
            for _ in range(I.n // 10):
                a = rng.randrange(I.n - 1)
                order[a], order[a + 1] = order[a + 1], order[a]
            rule = rng.randrange(4)
        sol = greedy(I, order, rule, rng)
        if best is None or len(sol) < len(best):
            best = sol
        tries += 1
        if tries >= 60 or time.time() > deadline:
            break
    return best


class Search:
    """Ejection-chain search for a packing into a fixed number of bins."""

    def __init__(self, I, rng):
        self.I = I
        self.rng = rng
        self.p = [1.0 + 4.0 * (I.w[i] / I.Wc + I.v[i] / I.Vc) for i in range(I.n)]
        self.base = list(self.p)
        self.repack_pool = 3
        self.repack_prob = 0.3

    def load(self, bins_items):
        I = self.I
        self.bitems = [list(b) for b in bins_items]
        self.bw = [sum(I.w[i] for i in b) for b in self.bitems]
        self.bv = [sum(I.v[i] for i in b) for b in self.bitems]
        self.bcat = []
        for b in self.bitems:
            d = {}
            for i in b:
                d[I.c[i]] = d.get(I.c[i], 0) + 1
            self.bcat.append(d)
        self.where = [-1] * I.n
        for b, lst in enumerate(self.bitems):
            for i in lst:
                self.where[i] = b

    def remove_bin(self, b):
        items = self.bitems[b]
        last = len(self.bitems) - 1
        for lst in (self.bitems, self.bw, self.bv, self.bcat):
            lst[b], lst[last] = lst[last], lst[b]
            lst.pop()
        for i in items:
            self.where[i] = -1
        if b < len(self.bitems):
            for i in self.bitems[b]:
                self.where[i] = b
        return items

    def _add(self, b, i):
        I = self.I
        self.bitems[b].append(i)
        self.bw[b] += I.w[i]
        self.bv[b] += I.v[i]
        c = I.c[i]
        self.bcat[b][c] = self.bcat[b].get(c, 0) + 1
        self.where[i] = b

    def _rem(self, b, i):
        I = self.I
        self.bitems[b].remove(i)
        self.bw[b] -= I.w[i]
        self.bv[b] -= I.v[i]
        c = I.c[i]
        k = self.bcat[b][c] - 1
        if k:
            self.bcat[b][c] = k
        else:
            del self.bcat[b][c]
        self.where[i] = -1

    def eject_options(self, b, i, tabu_out, it):
        """Cheapest ejection set for inserting item i into bin b.
        Returns (cost, list) or None."""
        I = self.I
        c = I.c[i]
        cats = self.bcat[b]
        p = self.p
        if c in cats or len(cats) < I.maxc and not any(I.conf[c][a] for a in cats):
            Ks = [None]  # keep all categories
        else:
            ok = [a for a in cats if not I.conf[c][a]]
            r = min(len(ok), I.maxc - 1)
            Ks = [set(K) for K in itertools.combinations(ok, r)]
        items = self.bitems[b]
        best = None
        for K in Ks:
            if K is None:
                forced = []
                R = items
            else:
                forced = [j for j in items if I.c[j] not in K]
                R = [j for j in items if I.c[j] in K]
            fcost = 0.0
            bad = False
            for j in forced:
                if tabu_out[j] > it:
                    bad = True
                    break
                fcost += p[j]
            if bad:
                continue
            if best is not None and fcost >= best[0]:
                continue
            dw = sum(I.w[j] for j in R) + I.w[i] - I.Wc
            dv = sum(I.v[j] for j in R) + I.v[i] - I.Vc
            if dw <= 0 and dv <= 0:
                cost, E = fcost, forced
            else:
                cand = [j for j in R if tabu_out[j] <= it]
                limit = (best[0] if best is not None else 1e18) - fcost
                res = self._cover(cand, dw, dv, limit)
                if res is None:
                    continue
                cost, E = fcost + res[0], forced + res[1]
            if best is None or cost < best[0]:
                best = (cost, E)
        return best

    def _cover(self, cand, dw, dv, limit):
        """Min-cost subset of cand whose weight >= dw and volume >= dv."""
        I = self.I
        p = self.p
        cand = sorted(cand, key=lambda j: p[j])
        n = len(cand)
        sw = [0] * (n + 1)
        sv = [0] * (n + 1)
        for k in range(n - 1, -1, -1):
            sw[k] = sw[k + 1] + I.w[cand[k]]
            sv[k] = sv[k + 1] + I.v[cand[k]]
        best = [limit, None]
        chosen = []

        def dfs(k, rw, rv, cost):
            if rw <= 0 and rv <= 0:
                if cost < best[0]:
                    best[0] = cost
                    best[1] = list(chosen)
                return
            if k == n or sw[k] < rw or sv[k] < rv:
                return
            j = cand[k]
            if cost + p[j] >= best[0]:
                return  # sorted by cost: no later item is cheaper
            chosen.append(j)
            dfs(k + 1, rw - I.w[j], rv - I.v[j], cost + p[j])
            chosen.pop()
            dfs(k + 1, rw, rv, cost)

        dfs(0, dw, dv, 0.0)
        if best[1] is None:
            return None
        return best[0], best[1]

    def repack(self, i, k, tries, node_limit):
        """Try to place pool item i by exactly repacking k bins together with it."""
        I = self.I
        rng = self.rng
        nb = len(self.bitems)
        if nb < k:
            return None
        Wc, Vc = I.Wc, I.Vc
        wi, vi, ci = I.w[i], I.v[i], I.c[i]
        sw = [Wc - x for x in self.bw]
        sv = [Vc - x for x in self.bv]
        # bins that could host i's category directly are the natural anchors
        anchors = [b for b in range(nb) if ci in self.bcat[b] or len(self.bcat[b]) < I.maxc]
        seen = set()
        for _ in range(tries):
            if anchors and rng.random() < 0.7:
                first = anchors[rng.randrange(len(anchors))]
            else:
                first = rng.randrange(nb)
            group = {first}
            guard = 0
            while len(group) < k and guard < 50:
                guard += 1
                group.add(rng.randrange(nb))
            if len(group) < k:
                continue
            key = tuple(sorted(group))
            if key in seen:
                continue
            seen.add(key)
            if sum(sw[x] for x in group) < wi or sum(sv[x] for x in group) < vi:
                continue
            U = [j for x in key for j in self.bitems[x]] + [i]
            res = self._splitk(U, k, node_limit)
            if res is not None:
                for x in key:
                    for j in list(self.bitems[x]):
                        self._rem(x, j)
                for x, part in zip(key, res):
                    for j in part:
                        self._add(x, j)
                return key
        return None

    def _splitk(self, U, k, node_limit):
        I = self.I
        U = sorted(U, key=lambda j: -(I.w[j] / I.Wc + I.v[j] / I.Vc))
        n = len(U)
        Wc, Vc, maxc, conf = I.Wc, I.Vc, I.maxc, I.conf
        if sum(I.w[j] for j in U) > k * Wc or sum(I.v[j] for j in U) > k * Vc:
            return None
        if len(set(I.c[j] for j in U)) > k * maxc:
            return None
        remw = [0] * (n + 1)
        remv = [0] * (n + 1)
        for t in range(n - 1, -1, -1):
            remw[t] = remw[t + 1] + I.w[U[t]]
            remv[t] = remv[t + 1] + I.v[U[t]]
        sw = [0] * k
        sv = [0] * k
        cats = [{} for _ in range(k)]
        assign = [0] * n
        nodes = [0]
        W_, V_, C_ = I.w, I.v, I.c

        def dfs(t, used):
            if t == n:
                return True
            nodes[0] += 1
            if nodes[0] > node_limit:
                return False
            if remw[t] > k * Wc - sum(sw) or remv[t] > k * Vc - sum(sv):
                return False
            j = U[t]
            wj, vj, c = W_[j], V_[j], C_[j]
            lim = min(used + 1, k)
            for x in range(lim):
                if sw[x] + wj > Wc or sv[x] + vj > Vc:
                    continue
                cx = cats[x]
                if c not in cx:
                    if len(cx) >= maxc:
                        continue
                    cf = conf[c]
                    if any(cf[a] for a in cx):
                        continue
                sw[x] += wj
                sv[x] += vj
                cx[c] = cx.get(c, 0) + 1
                assign[t] = x
                if dfs(t + 1, max(used, x + 1)):
                    return True
                sw[x] -= wj
                sv[x] -= vj
                cx[c] -= 1
                if not cx[c]:
                    del cx[c]
            return False

        if dfs(0, 0):
            return [[U[t] for t in range(n) if assign[t] == x] for x in range(k)]
        return None

    def run(self, pool, deadline, max_iter, inc=0.2):
        """Try to empty pool. Returns (success, pool)."""
        I = self.I
        rng = self.rng
        p = self.p
        nb = len(self.bitems)
        zero = [0] * I.n
        tabu_in = {}
        pool = list(pool)
        cache = {}  # (i, b) -> (cost, E)
        dirty = set(range(nb))
        it = 0
        best_pool = len(pool)
        self.best_pool = best_pool
        while pool:
            it += 1
            if it > max_iter or (it & 31) == 0 and time.time() > deadline:
                self.best_pool = best_pool
                return False, pool
            if dirty:
                for key in [k for k in cache if k[1] in dirty]:
                    del cache[key]
                dirty = set()
            if len(pool) < best_pool:
                best_pool = len(pool)
            if len(pool) <= self.repack_pool and rng.random() < self.repack_prob:
                done = -1
                for idx in range(len(pool)):
                    for k, tries, lim in ((2, 40, 3000), (3, 25, 6000)):
                        key = self.repack(pool[idx], k, tries, lim)
                        if key is not None:
                            done = idx
                            dirty.update(key)
                            break
                    if done >= 0:
                        break
                if done >= 0:
                    pool[done] = pool[-1]
                    pool.pop()
                    continue
            bestv, bi, bb, bE = None, -1, -1, None
            for idx, i in enumerate(pool):
                pi = p[i]
                for b in range(nb):
                    if tabu_in.get((i, b), 0) > it:
                        continue
                    r = cache.get((i, b))
                    if r is None:
                        r = self.eject_options(b, i, zero, 0)
                        if r is None:
                            r = (1e18, None)
                        cache[(i, b)] = r
                    if r[1] is None:
                        continue
                    val = r[0] - pi + rng.random() * 0.3
                    if not r[1]:
                        # direct fit: prefer tight bins
                        val -= 1000 - ((I.Wc - self.bw[b] - I.w[i]) / I.Wc + (I.Vc - self.bv[b] - I.v[i]) / I.Vc)
                    if bestv is None or val < bestv:
                        bestv, bi, bb, bE = val, idx, b, r[1]
            if bb < 0:
                tabu_in.clear()
                continue
            i = pool[bi]
            pool[bi] = pool[-1]
            pool.pop()
            for j in bE:
                self._rem(bb, j)
                pool.append(j)
                tabu_in[(j, bb)] = it + 5 + rng.randrange(10)
            self._add(bb, i)
            dirty.add(bb)
            for j in pool:
                p[j] += inc
            if it % 3000 == 0:
                for j in range(I.n):
                    p[j] = self.base[j] + (p[j] - self.base[j]) * 0.5
                cache.clear()
        return True, []


SA_MINF = 0


def bin_pen(I, w, v, cats, M):
    pen = 0
    if w > I.Wc:
        pen += w - I.Wc
    if v > I.Vc:
        pen += v - I.Vc
    k = len(cats)
    if k > 1:
        if k > I.maxc:
            pen += M * (k - I.maxc)
        cl = list(cats)
        conf = I.conf
        for x in range(k):
            cx = conf[cl[x]]
            for y in range(x + 1, k):
                if cx[cl[y]]:
                    pen += M
    return pen


def sa_fixed(I, bins_items, rng, deadline, max_moves, M=25.0, T0=3.0, T1=0.05):
    """Simulated annealing on a K-bin assignment where capacities and category
    rules are soft (penalised). Returns a feasible packing or None."""
    nb = len(bins_items)
    where = [0] * I.n
    bw = [0] * nb
    bv = [0] * nb
    bc = [dict() for _ in range(nb)]
    members = [list(b) for b in bins_items]
    pos = [0] * I.n
    for b, lst in enumerate(members):
        for k, i in enumerate(lst):
            where[i] = b
            pos[i] = k
            bw[b] += I.w[i]
            bv[b] += I.v[i]
            bc[b][I.c[i]] = bc[b].get(I.c[i], 0) + 1
    pen = [bin_pen(I, bw[b], bv[b], bc[b], M) for b in range(nb)]
    f = sum(pen)
    W, V, C = I.w, I.v, I.c
    n = I.n

    def detach(i):
        b = where[i]
        lst = members[b]
        k = pos[i]
        last = lst[-1]
        lst[k] = last
        pos[last] = k
        lst.pop()
        bw[b] -= W[i]
        bv[b] -= V[i]
        c = C[i]
        x = bc[b][c] - 1
        if x:
            bc[b][c] = x
        else:
            del bc[b][c]

    def attach(i, b):
        where[i] = b
        pos[i] = len(members[b])
        members[b].append(i)
        bw[b] += W[i]
        bv[b] += V[i]
        bc[b][C[i]] = bc[b].get(C[i], 0) + 1

    def cats_after(cd, rem, add):
        d = dict(cd)
        for c, k in rem:
            x = d[c] - k
            if x:
                d[c] = x
            else:
                del d[c]
        for c, k in add:
            d[c] = d.get(c, 0) + k
        return d

    T = T0
    moves = 0
    bad = [b for b in range(nb) if pen[b] > 0]
    global SA_MINF
    SA_MINF = f
    ln = math.log
    exp = math.exp
    while moves < max_moves:
        moves += 1
        if (moves & 4095) == 0:
            if time.time() > deadline:
                return None
            frac = moves / max_moves
            T = T0 * (T1 / T0) ** frac
            bad = [b for b in range(nb) if pen[b] > 0]
        if f < SA_MINF:
            SA_MINF = f
        r = rng.random()
        if bad and rng.random() < 0.6:
            b1 = bad[rng.randrange(len(bad))]
            if not members[b1]:
                continue
            i = members[b1][rng.randrange(len(members[b1]))]
        else:
            i = rng.randrange(n)
            b1 = where[i]
        b2 = rng.randrange(nb)
        if b2 == b1:
            continue
        ci = C[i]
        if r < 0.45:
            # relocate i
            nw1, nv1 = bw[b1] - W[i], bv[b1] - V[i]
            nw2, nv2 = bw[b2] + W[i], bv[b2] + V[i]
            c1 = cats_after(bc[b1], [(ci, 1)], [])
            c2 = cats_after(bc[b2], [], [(ci, 1)])
            p1 = bin_pen(I, nw1, nv1, c1, M)
            p2 = bin_pen(I, nw2, nv2, c2, M)
            d = p1 + p2 - pen[b1] - pen[b2]
            if d <= 0 or rng.random() < exp(-d / T):
                detach(i)
                attach(i, b2)
                pen[b1], pen[b2] = p1, p2
                f += d
        elif r < 0.9:
            if not members[b2]:
                continue
            j = members[b2][rng.randrange(len(members[b2]))]
            cj = C[j]
            dw = W[j] - W[i]
            dv = V[j] - V[i]
            if ci == cj:
                if dw == 0 and dv == 0:
                    continue
                c1, c2 = bc[b1], bc[b2]
            else:
                c1 = cats_after(bc[b1], [(ci, 1)], [(cj, 1)])
                c2 = cats_after(bc[b2], [(cj, 1)], [(ci, 1)])
            p1 = bin_pen(I, bw[b1] + dw, bv[b1] + dv, c1, M)
            p2 = bin_pen(I, bw[b2] - dw, bv[b2] - dv, c2, M)
            d = p1 + p2 - pen[b1] - pen[b2]
            if d <= 0 or rng.random() < exp(-d / T):
                detach(i)
                detach(j)
                attach(i, b2)
                attach(j, b1)
                pen[b1], pen[b2] = p1, p2
                f += d
        else:
            # move the whole category block of i from b1 to b2
            blk = [x for x in members[b1] if C[x] == ci]
            sw = sum(W[x] for x in blk)
            sv = sum(V[x] for x in blk)
            k = len(blk)
            c1 = cats_after(bc[b1], [(ci, k)], [])
            c2 = cats_after(bc[b2], [], [(ci, k)])
            p1 = bin_pen(I, bw[b1] - sw, bv[b1] - sv, c1, M)
            p2 = bin_pen(I, bw[b2] + sw, bv[b2] + sv, c2, M)
            d = p1 + p2 - pen[b1] - pen[b2]
            if d <= 0 or rng.random() < exp(-d / T):
                for x in blk:
                    detach(x)
                    attach(x, b2)
                pen[b1], pen[b2] = p1, p2
                f += d
        if f <= 1e-9:
            # recompute exactly to be safe
            if all(bin_pen(I, bw[b], bv[b], bc[b], M) == 0 for b in range(nb)):
                return [list(x) for x in members if x]
            pen = [bin_pen(I, bw[b], bv[b], bc[b], M) for b in range(nb)]
            f = sum(pen)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inst")
    ap.add_argument("out")
    ap.add_argument("--seconds", type=float, default=18.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--engine", default="mix")
    a = ap.parse_args()
    t0 = time.time()
    deadline = t0 + a.seconds * 0.97 - 0.3
    rng = random.Random(a.seed)
    d = json.load(open(a.inst))
    I = Inst(d)

    def emit(sol):
        write_out(a.out, [[I.ids[i] for i in b] for b in sol])

    best = construct(I, rng, t0 + min(5.0, a.seconds * 0.1))
    emit(best)
    if a.verbose:
        print("construct", len(best), "lb", I.lb, round(time.time() - t0, 1), flush=True)
    S = Search(I, rng)
    attempt = 0
    while len(best) > I.lb and time.time() < deadline:
        attempt += 1
        S.load(best)
        # remove one bin: prefer lightly filled bins, random otherwise
        fills = [(S.bw[b] / I.Wc + S.bv[b] / I.Vc + rng.random() * 0.6, b) for b in range(len(S.bitems))]
        fills.sort()
        b = fills[0][1] if rng.random() < 0.5 else fills[rng.randrange(min(len(fills), 8))][1]
        use_sa = a.engine == "sa" or (a.engine == "mix" and attempt % 3 == 0)
        if use_sa:
            start = [list(x) for x in S.bitems]
            pool = start.pop(b)
            for i in pool:  # drop each item into the least-loaded bin with a shared category
                tgt = min(range(len(start)), key=lambda k: (I.c[i] not in {I.c[x] for x in start[k]},
                                                            sum(I.v[x] for x in start[k]) + sum(I.w[x] for x in start[k])))
                start[tgt].append(i)
            res = sa_fixed(I, start, rng, deadline, 300000 * (1 + attempt))
            ok = res is not None
            S.best_pool = SA_MINF
            if ok:
                S.load(res)
        else:
            pool = S.remove_bin(b)
            ok, pool = S.run(pool, deadline, 20000 + 5000 * attempt)
        if ok:
            best = [list(x) for x in S.bitems if x]
            emit(best)
            attempt = 0
            if a.verbose:
                print("improved", len(best), "sa" if use_sa else "ej", round(time.time() - t0, 1), flush=True)
        elif a.verbose:
            print("attempt", attempt, "sa" if use_sa else "ej", "failed, minpool", S.best_pool, round(time.time() - t0, 1), flush=True)
    if a.verbose:
        print("final", len(best), "lb", I.lb, round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
