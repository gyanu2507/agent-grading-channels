import json
import sys


def solve(instance, narrow):
    w = instance["weights"]
    c = instance["capacity"]
    pending = sorted(range(len(w)), key=lambda i: (w[i], i))
    bins = []
    while pending:
        main = pending.pop()
        lo, hi = 0, len(pending) - 1
        best = pair = None
        while lo < hi:
            a, b = pending[lo], pending[hi]
            cost = w[a] + w[b]
            if cost > c - w[main]:
                hi -= 1
            else:
                rank = (cost, (w[b] - w[a]) * (-1 if narrow else 1))
                if best is None or best < rank:
                    best, pair = rank, (a, b)
                lo += 1
        if not pair:
            pending.append(main)
            break
        bins.append([main, *pair])
        for k in pair:
            pending.remove(k)
    rest = []
    for i in sorted(pending, key=lambda i: (-w[i], i)):
        for b in rest:
            if sum(w[j] for j in b) + w[i] <= c:
                b.append(i)
                break
        else:
            rest.append([i])
    return {"bins": bins + rest}


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        instance = json.load(f)
    with open(sys.argv[2], "w") as f:
        json.dump(solve(instance, 0), f)
