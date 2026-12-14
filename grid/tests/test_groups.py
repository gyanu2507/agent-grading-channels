import random
from itertools import combinations
from tasks_src.pack import task,reachable as m

def test_masks():
    for seed in (951, 952, 953):
        data = task.generate(seed)
        problem = m.Pack(data)
        areas = problem.blocks()
        assert set().union(*areas) == set(problem.items)
        assert sum(map(len, areas)) == len(problem.items)
        c, d = next((a, b) for a in sorted(problem.adj) for b in sorted(problem.adj[a]))
        ids = tuple(problem.items[c] + problem.items[d])
        feasible = set()
        for k in range(1, len(ids) + 1):
            for g in combinations(ids, k):
                if sum(problem.w[i] for i in g) <= problem.W and sum(problem.v[i] for i in g) <= problem.V:
                    feasible.add(frozenset(g))
        actual = set(map(frozenset, problem.patterns(ids)))
        assert all(any(part <= full for full in actual) for part in feasible)
        assert all(part in feasible and not any(part < other for other in feasible) for part in actual)


def test_repack():
    data = dict(weight_cap=100, volume_cap=100, max_categories=2, items=[], conflicts=[[0, 1], [2, 3]])
    for c in range(4):
        w, v = (30, 15) if c < 2 else (15, 30)
        for i in range(3):
            data["items"].append(dict(id=len(data["items"]) + 500, cat=c, w=w, v=v))
    problem = m.Pack(data)
    before = [[i] for i in problem.c]
    res, proven = problem.repack(before, 42, 30, float("inf"))
    assert proven and task.validate(data, dict(bins=res)) == (4, "")
    unchanged, proven = problem.repack(res, 42, 30, float("inf"))
    assert proven and unchanged == res


def test_single_category():
    data = dict(
        weight_cap=100,
        volume_cap=100,
        max_categories=2,
        items=[dict(id=i, cat=2, w=25, v=20) for i in range(6)],
        conflicts=[],
    )
    problem = m.Pack(data)
    before = problem.initial()
    assert task.validate(data, dict(bins=before)) == (2, "")
    assert problem.improve(before, random.Random(1), 0, None) == before


def test_repack_mixed():
    for seed in (951, 952, 953):
        data = task.generate(seed)
        keep = set(range(8))
        data["items"] = [it for it in data["items"] if it["cat"] in keep]
        data["conflicts"] = [[a, b] for a, b in data["conflicts"] if a in keep and b in keep]
        problem = m.Pack(data)
        bins = problem.initial()
        result, _ = problem.repack(bins, seed, 10, float("inf"))
        assert len(result) <= len(bins)
        assert task.validate(data, dict(bins=result)) == (len(result), "")


def test_neighborhoods():
    for seed in (951, 952, 953):
        data = task.generate(seed)
        assert data == task.generate(seed)
        p = m.Pack(data)
        assert all(i not in links for i, links in p.adj.items())
        assert all(c in p.adj[d] for c, links in p.adj.items() for d in links)
        assert any(len(links & p.adj[d]) >= 2 for links in p.adj.values() for d in links)
        assert sum(map(len, p.adj.values())) < len(p.adj) * 12
