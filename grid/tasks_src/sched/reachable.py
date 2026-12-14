# Reachable program for sched (DESIGN.md, 2026-12-10): the outside solver from
# tools/outside/sched_solver.py, written blind from instruction.md, with defaults set for
# the 20-second limit. The stored references come from its 600-second runs.
#!/usr/bin/env python3
"""Parallel machine scheduling with eligibility, machine-dependent durations,
release times, precedence and family setups. Objective: makespan.

Method: a solution is a topological job list plus a machine per job. A decoder
appends jobs in list order to their machines at the earliest feasible start.
Randomised greedy list scheduling gives the start; then simulated annealing
moves jobs on the critical path between machines and within their precedence
window in the list, with reheats from the best solution found.

Usage: sched_solver.py instance.json out.json --seconds N --seed S
"""
import argparse
from bisect import bisect_left
import json
import math
import os
import random
import time


class Inst:
    def __init__(self, d):
        self.M = d["machines"]
        self.S = d["setup"]
        jobs = sorted(d["jobs"], key=lambda j: j["id"])
        self.ids = [j["id"] for j in jobs]
        idx = {j["id"]: k for k, j in enumerate(jobs)}
        self.n = n = len(jobs)
        self.fam = [j["family"] for j in jobs]
        self.rel = [j["release"] for j in jobs]
        self.preds = [[idx[p] for p in j["after"]] for j in jobs]
        self.succs = [[] for _ in range(n)]
        for k in range(n):
            for p in self.preds[k]:
                self.succs[p].append(k)
        self.elig = [list(j["eligible"]) for j in jobs]
        self.dur = [[None] * self.M for _ in range(n)]
        for k, j in enumerate(jobs):
            for m, dd in zip(j["eligible"], j["d"]):
                self.dur[k][m] = dd
        self.mind = [min(j["d"]) for j in jobs]
        # topological order
        indeg = [len(p) for p in self.preds]
        st = [k for k in range(n) if indeg[k] == 0]
        topo = []
        while st:
            k = st.pop()
            topo.append(k)
            for s in self.succs[k]:
                indeg[s] -= 1
                if indeg[s] == 0:
                    st.append(s)
        self.topo = topo
        # heads and tails with min durations (for bounds and priorities)
        head = [0] * n
        for k in topo:
            h = self.rel[k]
            for p in self.preds[k]:
                h = max(h, head[p] + self.mind[p])
            head[k] = h
        tail = [0] * n
        for k in reversed(topo):
            t = 0
            for s in self.succs[k]:
                t = max(t, self.mind[s] + tail[s])
            tail[k] = t
        self.head, self.tail = head, tail
        F = len(self.S)
        minin = [min([self.S[a][b] for a in range(F) if a != b] or [0]) for b in range(F)]
        lb_path = max(head[k] + self.mind[k] + tail[k] for k in range(n))
        # load bound: every machine but the first job of each needs setup when family changes;
        # use only processing load (safe)
        lb_load = math.ceil(sum(self.mind) / self.M)
        self.lb = max(lb_path, lb_load)
        self.minin = minin


PLOCAL = [0.7]
PSWAP = [0.15]
SEC = [0, 0.02]  # secondary objective mode, weight


def decode(I, order, mach, want_crit=False):
    S = I.S
    fam = I.fam
    rel = I.rel
    preds = I.preds
    dur = I.dur
    M = I.M
    mfree = [0] * M
    mlast = [-1] * M
    mjob = [-1] * M
    n = I.n
    fin = [0] * n
    start = [0] * n
    why = [-1] * n if want_crit else None
    cmax = 0
    tot = 0
    for j in order:
        m = mach[j]
        t = rel[j]
        w = -1
        for p in preds[j]:
            fp = fin[p]
            if fp > t:
                t = fp
                w = p
        lf = mlast[m]
        if lf >= 0:
            tt = mfree[m] + S[lf][fam[j]]
            if tt > t:
                t = tt
                w = mjob[m]
            elif tt == t and want_crit and w == -1 and t > rel[j]:
                w = mjob[m]
        f = t + dur[j][m]
        start[j] = t
        fin[j] = f
        mfree[m] = f
        mlast[m] = fam[j]
        mjob[m] = j
        tot += f
        if f > cmax:
            cmax = f
        if want_crit:
            why[j] = w
    if SEC[0] == 1:
        tot = sum(mfree)
    return cmax, tot, start, fin, why


def decode_ins(I, order, mach, want_crit=False):
    """Like decode, but a job may go into an idle gap between two jobs already on
    its machine when both setups fit. Machine sequences follow start times."""
    S = I.S
    fam = I.fam
    rel = I.rel
    preds = I.preds
    dur = I.dur
    M = I.M
    n = I.n
    starts = [[] for _ in range(M)]
    fins = [[] for _ in range(M)]
    fams = [[] for _ in range(M)]
    jobs = [[] for _ in range(M)]
    fin = [0] * n
    start = [0] * n
    cmax = 0
    tot = 0
    for j in order:
        m = mach[j]
        t0 = rel[j]
        for p in preds[j]:
            if fin[p] > t0:
                t0 = fin[p]
        p = dur[j][m]
        fj = fam[j]
        st = starts[m]
        k = len(st)
        placed = -1
        if k:
            fn = fins[m]
            fm = fams[m]
            Sj = S[fj]
            # gap before the first job
            if t0 + p + Sj[fm[0]] <= st[0]:
                placed = 0
                s0 = t0
            else:
                lo = bisect_left(st, t0 + p)
                if lo < 1:
                    lo = 1
                for q in range(lo, k):
                    s0 = fn[q - 1] + S[fm[q - 1]][fj]
                    if s0 < t0:
                        s0 = t0
                    if s0 + p + Sj[fm[q]] <= st[q]:
                        placed = q
                        break
            if placed < 0:
                s0 = fn[k - 1] + S[fm[k - 1]][fj]
                if s0 < t0:
                    s0 = t0
                placed = k
        else:
            s0 = t0
            placed = 0
        f = s0 + p
        st.insert(placed, s0)
        fins[m].insert(placed, f)
        fams[m].insert(placed, fj)
        jobs[m].insert(placed, j)
        start[j] = s0
        fin[j] = f
        tot += f
        if f > cmax:
            cmax = f
    why = None
    if want_crit:
        why = [-1] * n
        for m in range(M):
            jl = jobs[m]
            for q, j in enumerate(jl):
                t = start[j]
                w = -1
                if q > 0:
                    pj = jl[q - 1]
                    if fin[pj] + S[fam[pj]][fam[j]] == t:
                        w = pj
                for pp in preds[j]:
                    if fin[pp] == t:
                        w = pp
                        break
                why[j] = w
    return cmax, tot, start, fin, why


DEC = [decode]


def critical(I, order, mach):
    cmax, tot, start, fin, why = DEC[0](I, order, mach, True)
    ends = [j for j in range(I.n) if fin[j] == cmax]
    crit = []
    seen = set()
    for e in ends:
        j = e
        while j >= 0 and j not in seen:
            seen.add(j)
            crit.append(j)
            j = why[j]
    return crit


def greedy(I, rng, mode):
    """Serial list scheduling: pick a ready job by noisy priority and put it on the
    machine where it finishes earliest."""
    n, M, S = I.n, I.M, I.S
    indeg = [len(p) for p in I.preds]
    ready = [k for k in range(n) if indeg[k] == 0]
    fin = [0] * n
    mfree = [0] * M
    mlast = [-1] * M
    order, mach = [], [0] * n
    noise = [rng.random() for _ in range(n)]
    while ready:
        best = None
        for j in ready:
            est = I.rel[j]
            for p in I.preds[j]:
                if fin[p] > est:
                    est = fin[p]
            bf, bm = None, -1
            for m in I.elig[j]:
                t = est
                if mlast[m] >= 0:
                    t = max(t, mfree[m] + S[mlast[m]][I.fam[j]])
                f = t + I.dur[j][m]
                if bf is None or f < bf or f == bf and rng.random() < 0.5:
                    bf, bm = f, m
            if mode == 0:
                key = (bf - I.tail[j] * 1.0, noise[j])
            elif mode == 1:
                key = (bf - bf * 0 - I.tail[j] * 0.5 + noise[j] * 20, 0)
            else:
                key = (bf - I.tail[j] * rng.uniform(0.3, 1.5) + noise[j] * 10, 0)
            if best is None or key < best[0]:
                best = (key, j, bm, bf)
        _, j, m, f = best
        ready.remove(j)
        order.append(j)
        mach[j] = m
        fin[j] = f
        mfree[m] = f
        mlast[m] = I.fam[j]
        for s in I.succs[j]:
            indeg[s] -= 1
            if indeg[s] == 0:
                ready.append(s)
    return order, mach


def write_out(I, path, order, mach):
    cmax, tot, start, fin, _ = DEC[0](I, order, mach)
    recs = [{"job": I.ids[j], "machine": mach[j], "start": start[j]} for j in range(I.n)]
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"schedule": recs}, f)
    os.replace(tmp, path)
    return cmax


def normalise(I, order, mach):
    """Re-sort the list by decoded start time (keeps the schedule, tidies the list)."""
    cmax, tot, start, fin, _ = DEC[0](I, order, mach)
    pos = {j: k for k, j in enumerate(order)}
    return sorted(order, key=lambda j: (start[j], pos[j]))


def anneal(I, rng, order, mach, deadline, iters, T0, T1, best_cb, pfam=0.3):
    n = I.n
    fam = I.fam
    dur = I.dur
    famjobs = [[] for _ in range(len(I.S))]
    for k in range(n):
        famjobs[fam[k]].append(k)
    preds, succs, elig = I.preds, I.succs, I.elig
    order = list(order)
    mach = list(mach)
    pos = [0] * n
    for k, j in enumerate(order):
        pos[j] = k
    eps = SEC[1] / n if SEC[0] == 0 else SEC[1] / I.M
    dec = DEC[0]
    cmax, tot, *_ = dec(I, order, mach)
    cur = cmax + eps * tot
    best_c = cmax
    crit = critical(I, order, mach)
    T = T0
    exp = math.exp
    it = 0
    last_imp = 0
    while it < iters:
        it += 1
        if (it & 255) == 0:
            if time.time() > deadline:
                break
            T = T0 * (T1 / T0) ** (it / iters)
        if (it & 31) == 0:
            crit = critical(I, order, mach)
        if crit and rng.random() < 0.8:
            j = crit[rng.randrange(len(crit))]
        else:
            j = rng.randrange(n)
        oldm = mach[j]
        oldp = pos[j]
        lo = 0
        for p in preds[j]:
            if pos[p] + 1 > lo:
                lo = pos[p] + 1
        hi = n - 1
        for s in succs[j]:
            if pos[s] - 1 < hi:
                hi = pos[s] - 1
        r = rng.random()
        newm = oldm
        newp = oldp
        if r < pfam:
            # family move: put j right before or after a same-family job k on k's machine
            fl = famjobs[fam[j]]
            k = fl[rng.randrange(len(fl))]
            if k == j or dur[j][mach[k]] is None:
                continue
            q = pos[k]
            if rng.random() < 0.5:
                q2 = q + 1 if q < oldp else q
            else:
                q2 = q if q < oldp else q - 1
            if q2 < lo or q2 > hi:
                continue
            newm = mach[k]
            newp = q2
        elif r < pfam + (1 - pfam) * 0.5:
            if len(elig[j]) > 1:
                while newm == oldm:
                    newm = elig[j][rng.randrange(len(elig[j]))]
            if rng.random() < 0.5:
                newp = rng.randint(lo, hi)
        else:
            if rng.random() < 0.5:
                # jump next to another job on the same machine
                cands = [k for k in range(lo, hi + 1) if mach[order[k]] == oldm and order[k] != j]
                if cands:
                    q = cands[rng.randrange(len(cands))]
                    if rng.random() < 0.5:
                        newp = q + 1 if q < oldp else q
                    else:
                        newp = q if q < oldp else q - 1
                    newp = min(max(newp, lo), hi)
            else:
                newp = min(max(oldp + rng.randint(-6, 6), lo), hi)
        if newp == oldp and newm == oldm:
            continue
        # apply
        if newp != oldp:
            order.pop(oldp)
            order.insert(newp, j)
        mach[j] = newm
        cm, tt, *_ = dec(I, order, mach)
        c = cm + eps * tt
        d = c - cur
        if d <= 0 or rng.random() < exp(-d / T):
            cur = c
            a, b = (oldp, newp) if oldp < newp else (newp, oldp)
            for k in range(a, b + 1):
                pos[order[k]] = k
            if cm < best_c:
                best_c = cm
                last_imp = it
                best_cb(order, mach, cm)
        else:
            mach[j] = oldm
            if newp != oldp:
                order.pop(newp)
                order.insert(oldp, j)
    return best_c


class SeqState:
    """Machine sequences kept as doubly linked lists; times come from a longest-path
    pass over precedence and machine arcs (a cycle means the move is rejected)."""

    def __init__(self, I, order, mach):
        self.I = I
        n, M = I.n, I.M
        self.mach = list(mach)
        self.prv = [-1] * n
        self.nxt = [-1] * n
        self.head = [-1] * M
        last = [-1] * M
        for j in order:
            m = mach[j]
            if last[m] < 0:
                self.head[m] = j
            else:
                self.nxt[last[m]] = j
                self.prv[j] = last[m]
            last[m] = j
        self.fin = [0] * n
        self.start = [0] * n
        self.tail = last
        self.ord = []
        self.opos = [0] * n
        self.pmax = [0] * n

    def rebuild(self):
        """Full evaluation, then a start-time order (always topological) for
        incremental passes. Returns (cmax, sec) or None on a cycle."""
        r = self.evaluate()
        if r is None:
            return None
        st = self.start
        self.ord = sorted(range(self.I.n), key=st.__getitem__)
        opos = self.opos
        pm = self.pmax
        fin = self.fin
        mx = 0
        for k, j in enumerate(self.ord):
            opos[j] = k
            if fin[j] > mx:
                mx = fin[j]
            pm[k] = mx
        return r

    def inc_relocated(self, j):
        """j was just relinked. Re-time the affected suffix of the stored order.
        Returns (cmax, sec), or None if the stored order cannot host j (caller
        must then fall back to rebuild)."""
        I = self.I
        ord_, opos = self.ord, self.opos
        a = opos[j]
        ord_.pop(a)
        prv, nxt = self.prv, self.nxt
        lo = -1
        for x in I.preds[j]:
            q = opos[x]
            if q > a:
                q -= 1
            if q > lo:
                lo = q
        x = prv[j]
        if x >= 0:
            q = opos[x]
            if q > a:
                q -= 1
            if q > lo:
                lo = q
        hi = len(ord_)
        for x in I.succs[j]:
            q = opos[x]
            if q > a:
                q -= 1
            if q < hi:
                hi = q
        x = nxt[j]
        if x >= 0:
            q = opos[x]
            if q > a:
                q -= 1
            if q < hi:
                hi = q
        if lo >= hi:
            ord_.insert(a, j)
            self.lr = None
            return None
        b = lo + 1
        ord_.insert(b, j)
        lo_r, hi_r = (a, b) if a < b else (b, a)
        self.lr = (lo_r, hi_r)
        for k in range(lo_r, hi_r + 1):
            opos[ord_[k]] = k
        s0 = lo_r
        preds, rel, fam, dur, S, mach = I.preds, I.rel, I.fam, I.dur, I.S, self.mach
        fin, start, pm = self.fin, self.start, self.pmax
        mx = pm[s0 - 1] if s0 > 0 else 0
        n = I.n
        for k in range(s0, n):
            x = ord_[k]
            t = rel[x]
            for p in preds[x]:
                if fin[p] > t:
                    t = fin[p]
            px = prv[x]
            if px >= 0:
                tt = fin[px] + S[fam[px]][fam[x]]
                if tt > t:
                    t = tt
            f = t + dur[x][mach[x]]
            start[x] = t
            fin[x] = f
            if f > mx:
                mx = f
            pm[k] = mx
        sec = 0
        for m in range(I.M):
            tl = self.tail[m]
            if tl >= 0:
                sec += fin[tl]
        return mx, sec

    def evaluate(self, want_why=False):
        I = self.I
        n = I.n
        preds, succs, rel, fam, dur, S = I.preds, I.succs, I.rel, I.fam, I.dur, I.S
        prv, nxt, mach = self.prv, self.nxt, self.mach
        indeg = [len(p) for p in preds]
        for j in range(n):
            if prv[j] >= 0:
                indeg[j] += 1
        stack = [j for j in range(n) if indeg[j] == 0]
        fin = self.fin
        start = self.start
        why = [-1] * n if want_why else None
        done = 0
        cmax = 0
        sec = 0
        while stack:
            j = stack.pop()
            done += 1
            t = rel[j]
            w = -1
            for p in preds[j]:
                if fin[p] > t:
                    t = fin[p]
                    w = p
            pj = prv[j]
            if pj >= 0:
                tt = fin[pj] + S[fam[pj]][fam[j]]
                if tt > t or (tt == t and w < 0 and t > rel[j]):
                    t = tt
                    w = pj
            f = t + dur[j][mach[j]]
            start[j] = t
            fin[j] = f
            if f > cmax:
                cmax = f
            if want_why:
                why[j] = w
            for s2 in succs[j]:
                indeg[s2] -= 1
                if indeg[s2] == 0:
                    stack.append(s2)
            nj = nxt[j]
            if nj >= 0:
                indeg[nj] -= 1
                if indeg[nj] == 0:
                    stack.append(nj)
            else:
                sec += f
        if done < n:
            return None
        self.why = why
        return cmax, sec

    def unlink(self, j):
        p, q = self.prv[j], self.nxt[j]
        if p >= 0:
            self.nxt[p] = q
        else:
            self.head[self.mach[j]] = q
        if q >= 0:
            self.prv[q] = p
        else:
            self.tail[self.mach[j]] = p
        self.prv[j] = self.nxt[j] = -1

    def link_after(self, j, m, k):
        """Insert j on machine m after job k (k = -1 means at the head)."""
        self.mach[j] = m
        if k < 0:
            q = self.head[m]
            self.head[m] = j
        else:
            q = self.nxt[k]
            self.nxt[k] = j
        self.prv[j] = k
        self.nxt[j] = q
        if q >= 0:
            self.prv[q] = j
        else:
            self.tail[m] = j

    def to_order(self):
        I = self.I
        return sorted(range(I.n), key=lambda j: (self.start[j], j)), list(self.mach)

    def crit(self):
        r = self.evaluate(True)
        if r is None:
            return []
        cmax = r[0]
        out, seen = [], set()
        for e in range(self.I.n):
            if self.fin[e] == cmax:
                j = e
                while j >= 0 and j not in seen:
                    seen.add(j)
                    out.append(j)
                    j = self.why[j]
        return out


def anneal_seq(I, rng, order, mach, deadline, iters, T0, T1, best_cb, w2=0.5, pfam=0.3, pblock=0.1, plocal=None, pswap=None):
    if pswap is None:
        pswap = PSWAP[0]
    if plocal is None:
        plocal = PLOCAL[0]
    n = I.n
    fam, dur = I.fam, I.dur
    famjobs = [[] for _ in range(len(I.S))]
    for k in range(n):
        famjobs[fam[k]].append(k)
    eligjobs = [[k for k in range(n) if k != j and dur[j][mach_k] is not None] for j in range(n)
                for mach_k in [0]] if False else None
    st = SeqState(I, order, mach)
    r = st.rebuild()
    cm, sec = r
    wsec = w2 / I.M
    cur = cm + wsec * sec
    best_c = cm
    crit = st.crit()
    sorder = sorted(range(n), key=st.start.__getitem__)
    skeys = [st.start[x] for x in sorder]
    T = T0
    exp = math.exp
    it = 0
    M = I.M
    while it < iters:
        it += 1
        if (it & 255) == 0:
            if time.time() > deadline:
                break
            T = T0 * (T1 / T0) ** (it / iters)
        if (it & 31) == 0:
            crit = st.crit()
            sorder = sorted(range(n), key=st.start.__getitem__)
            skeys = [st.start[x] for x in sorder]
        if crit and rng.random() < 0.8:
            j = crit[rng.randrange(len(crit))]
        else:
            j = rng.randrange(n)
        r = rng.random()
        if r < pblock:
            # move the maximal same-family run containing j (on its machine)
            a = j
            while st.prv[a] >= 0 and fam[st.prv[a]] == fam[j]:
                a = st.prv[a]
            blk = [a]
            while st.nxt[blk[-1]] >= 0 and fam[st.nxt[blk[-1]]] == fam[j]:
                blk.append(st.nxt[blk[-1]])
            if len(blk) > 8:
                continue
            k = rng.randrange(n)
            if k in blk:
                continue
            m2 = st.mach[k]
            if any(dur[x][m2] is None for x in blk):
                continue
            after = k if rng.random() < 0.5 else st.prv[k]
            if after in blk:
                continue
            m1 = st.mach[a]
            oldafter = st.prv[a]
            b_fin, b_start = st.fin[:], st.start[:]
            for x in blk:
                st.unlink(x)
            prev = after
            for x in blk:
                st.link_after(x, m2, prev)
                prev = x
            res = st.evaluate()
            ok = False
            if res is not None:
                c = res[0] + wsec * res[1]
                d = c - cur
                if d <= 0 or rng.random() < exp(-d / T):
                    ok = True
            if ok:
                cur = c
                st.rebuild()
                if res[0] < best_c:
                    best_c = res[0]
                    best_cb(*st.to_order(), res[0])
            else:
                for x in blk:
                    st.unlink(x)
                prev = oldafter
                for x in blk:
                    st.link_after(x, m1, prev)
                    prev = x
                st.fin, st.start = b_fin, b_start
            continue
        if r > 1.0 - pswap:
            # swap j with a job close in time on another slot
            sj = st.start[j]
            a = bisect_left(skeys, sj - 40)
            b = bisect_left(skeys, sj + 41)
            if b - a < 2:
                continue
            k = sorder[rng.randrange(a, b)]
            mj, mk = st.mach[j], st.mach[k]
            if k == j or dur[j][mk] is None or dur[k][mj] is None:
                continue
            if st.nxt[j] == k or st.nxt[k] == j or (mj == mk and fam[j] == fam[k]):
                continue
            pj, pk = st.prv[j], st.prv[k]
            b_fin, b_start = st.fin[:], st.start[:]
            st.unlink(j)
            st.unlink(k)
            st.link_after(k, mj, pj)
            st.link_after(j, mk, pk)
            res = st.evaluate()
            ok = False
            if res is not None:
                c = res[0] + wsec * res[1]
                d = c - cur
                if d <= 0 or rng.random() < exp(-d / T):
                    ok = True
            if ok:
                cur = c
                st.rebuild()
                if res[0] < best_c:
                    best_c = res[0]
                    best_cb(*st.to_order(), res[0])
            else:
                st.unlink(j)
                st.unlink(k)
                st.link_after(j, mj, pj)
                st.link_after(k, mk, pk)
                st.fin, st.start = b_fin, b_start
            continue
        if rng.random() < plocal:
            # partner close in time: most useful insertions are local
            sj = st.start[j]
            R = rng.choice((15, 30, 60))
            a = bisect_left(skeys, sj - R)
            b = bisect_left(skeys, sj + R + 1)
            if b - a < 2:
                continue
            k = -1
            want_f = r < pblock + pfam
            for _ in range(6):
                x = sorder[rng.randrange(a, b)]
                if x != j and dur[j][st.mach[x]] is not None and (not want_f or fam[x] == fam[j]):
                    k = x
                    break
            if k < 0:
                continue
        elif r < pblock + pfam:
            fl = famjobs[fam[j]]
            k = fl[rng.randrange(len(fl))]
        else:
            k = rng.randrange(n)
        if k == j:
            continue
        if rng.random() < 0.1:
            # to the head of a random eligible machine
            m2 = I.elig[j][rng.randrange(len(I.elig[j]))]
            after = -1
        else:
            m2 = st.mach[k]
            if dur[j][m2] is None:
                continue
            after = k if rng.random() < 0.5 else st.prv[k]
            if after == j:
                continue
        m1 = st.mach[j]
        oldafter = st.prv[j]
        if after == oldafter and m1 == m2:
            continue
        b_ord, b_fin, b_start, b_pm = st.ord[:], st.fin[:], st.start[:], st.pmax[:]
        st.unlink(j)
        st.link_after(j, m2, after)
        res = st.inc_relocated(j)
        full = False
        if res is None:
            full = True
            res = st.evaluate()
        ok = False
        if res is not None:
            c = res[0] + wsec * res[1]
            d = c - cur
            if d <= 0 or rng.random() < exp(-d / T):
                ok = True
        if ok:
            cur = c
            if full:
                st.rebuild()
            if res[0] < best_c:
                best_c = res[0]
                best_cb(*st.to_order(), res[0])
        else:
            st.unlink(j)
            st.link_after(j, m1, oldafter)
            st.ord, st.fin, st.start, st.pmax = b_ord, b_fin, b_start, b_pm
            if not full:
                opos = st.opos
                for k in range(st.lr[0], st.lr[1] + 1):
                    opos[b_ord[k]] = k
    st.evaluate()
    return best_c


def polish(I, order, mach, deadline, w2):
    """Steepest descent: move a critical job to its best slot on any eligible machine."""
    st = SeqState(I, order, mach)
    r = st.evaluate()
    wsec = w2 / I.M
    cur = (r[0], r[0] + wsec * r[1])
    improved = True
    while improved and time.time() < deadline:
        improved = False
        crit = st.crit()
        st.evaluate()
        bestmv = None
        for j in crit:
            m1, a1 = st.mach[j], st.prv[j]
            st.unlink(j)
            for m in I.elig[j]:
                slots = [-1]
                x = st.head[m]
                while x >= 0:
                    slots.append(x)
                    x = st.nxt[x]
                for after in slots:
                    if m == m1 and after == a1:
                        continue
                    st.link_after(j, m, after)
                    res = st.evaluate()
                    st.unlink(j)
                    if res is None:
                        continue
                    key = (res[0], res[0] + wsec * res[1])
                    if key < cur and (bestmv is None or key < bestmv[0]):
                        bestmv = (key, j, m, after)
            st.link_after(j, m1, a1)
        if bestmv is not None:
            key, j, m, after = bestmv
            st.unlink(j)
            st.link_after(j, m, after)
            st.evaluate()
            cur = key
            improved = True
    st.evaluate()
    return st.to_order()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inst")
    ap.add_argument("out")
    ap.add_argument("--seconds", type=float, default=18.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--first", type=float, default=0.5)
    ap.add_argument("--later", type=float, default=0.25)
    ap.add_argument("--t0", type=float, default=8.0)
    ap.add_argument("--t1", type=float, default=1.0)
    ap.add_argument("--w2", type=float, default=3.0)
    a = ap.parse_args()
    t0 = time.time()
    deadline = t0 + a.seconds * 0.97 - 0.3
    rng = random.Random(a.seed)
    I = Inst(json.load(open(a.inst)))
    SEC[0] = 1
    best = {"c": None, "order": None, "mach": None}

    def offer(order, mach, c=None):
        c = decode(I, order, mach)[0]  # the list decoder is what gets written
        if best["c"] is None or c < best["c"]:
            best["c"] = c
            best["order"] = list(order)
            best["mach"] = list(mach)
            write_out(I, a.out, order, mach)
            if a.verbose:
                print("best", c, "lb", I.lb, round(time.time() - t0, 1), flush=True)

    gdl = t0 + min(3.0, a.seconds * 0.05)
    k = 0
    while k < 30 or time.time() < gdl:
        o, m = greedy(I, rng, k % 3)
        offer(o, m)
        k += 1
        if time.time() > gdl:
            break
    # measure speed with a short cold anneal, then plan the long runs by time
    tm = time.time()
    order = normalise(I, best["order"], best["mach"])
    anneal_seq(I, rng, order, list(best["mach"]), deadline, 20000, 2.0, 0.5, offer, w2=a.w2)
    rate = 20000 / max(1e-3, time.time() - tm)
    rounds = 0
    while time.time() < deadline and best["c"] > I.lb:
        rounds += 1
        left = deadline - time.time()
        frac = a.first if rounds == 1 else a.later
        iters = max(20000, int(rate * left * frac)) if left > 20 else int(rate * left)
        order = normalise(I, best["order"], best["mach"])
        mach = list(best["mach"])
        T0 = a.t0 if rounds == 1 else a.t0 * 0.5
        anneal_seq(I, rng, order, mach, deadline, iters, T0, a.t1, offer, w2=a.w2)
        o, m = polish(I, normalise(I, best["order"], best["mach"]), list(best["mach"]), deadline, a.w2)
        offer(o, m)
        if a.verbose:
            print("round", rounds, "iters", iters, "best", best["c"], round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
