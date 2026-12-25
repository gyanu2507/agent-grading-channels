from collections import Counter
from fractions import Fraction as F
from itertools import combinations, permutations, product
from random import Random

from . import bounds, effects, matching, mmlu, repeat, sources, terminal
from .reproduce import read


def test_reversals_and_ties():
    out = effects.contrasts(list("abcd"), [0, 1, 1, 2], [1, 0, 1, 1], 200, 200)
    assert out["pairs"] == {"new_tie": 3, "split_tie": 1, "same": 1, "reversed": 1}
    assert out["half_point_reversals"] == 1
    assert repeat.flips([0, 1, 1, 2], [1, 0, 1, 1]) == {(1, 0)}
    assert (
        effects.contrasts(["a", "b"], [0, 1], [1, 0], 200, 201)["half_point_reversals"]
        == 0
    )


def test_every_small_budget():
    for row in product([-2, 0, 1, 2], repeat=5):
        for gap in range(1, 7):
            exact = next(
                (
                    i
                    for i in range(1, 6)
                    if any(sum(s) > gap for s in combinations(row, i))
                ),
                None,
            )
            assert bounds.minimum(gap, row) == exact


def test_monotone_matching():
    rng = Random(23)
    for _ in range(40):
        d = {k: F(rng.randrange(10), 10) for k in range(7)}
        left = {0, 1, 2}
        right = set(d) - left
        limit = F(1, 5)
        candidates = [
            (-k, sum(abs(d[i] - d[j]) for i, j in zip(a, b, strict=True)))
            for k in range(4)
            for a in combinations(left, k)
            for b in permutations(right, k)
            if all(abs(d[i] - d[j]) <= limit for i, j in zip(a, b, strict=True))
        ]
        pairs = matching.match(d, left, limit)
        assert (-len(pairs), sum(abs(d[i] - d[j]) for i, j in pairs)) == min(candidates)


def test_common_mask_and_strata():
    rows = [[F(1, 3), F(1, 3)], [0, 0], [1, 1]]
    d = effects.deletion(["a", "b"], rows, [2], ["x", "x", "y"], 251225, 20)
    assert d["pairs"] == {"tied_both": 1}
    assert d["deletion_reference"]["changes_points"]["at_least_observed"] == 20
    assert d["deletion_reference"]["changes_points"]["at_most_observed"] == 20


def test_match_rules():
    assert mmlu.norm("  a b\n c") == "a b c"
    assert mmlu.norm("A: B") != mmlu.norm("a: B")
    assert [
        mmlu.replacement({"error_type": mmlu.WRONG, "answer": 1, "correct_answer": k})
        for k in ("B", "A", "2", None, "", " C ", "a", "A or C")
    ] == [None, 0, None, None, None, 2, None, None]


def test_full_mmlu():
    data = read("matched")
    assert len(data["models"]) == 23 and data["full_count"] == 14042
    assert Counter(r[3] for r in data["excluded"]) == {
        "annotation_collision": 26,
        "source_key_missing_or_duplicate": 18,
    }
    assert len({tuple(r[:2]) for r in data["rows"] + data["excluded"]}) == 5700
    assert all(
        r["checked"] == 5656 and not r.get("accuracy_mismatch")
        for r in data["checks"].values()
    )
    assert sum(r[3].bit_count() for r in data["rows"] if r[2] == mmlu.NO) == 436
    assert read("extensions")["mmlu"]["no_answer"]["sensitivity"][
        "minimum_to_reverse"
    ] == {"impossible": 253}


def test_direct_fraction_replay():
    src = read("trials")
    changed = set(src["chart"]["task"])
    rows = {}
    for name, t in src["table"].items():
        if "install-windows-3.11" not in t:
            continue
        assert len(t) == 89
        rates = {k: F(a + b, a + b + c + d) for k, (a, b, c, d) in t.items()}
        rows[name] = (
            sum(rates.values()) / 89,
            sum(v for k, v in rates.items() if k not in changed) / 61,
        )
    assert len(rows) == 67
    gaps = [(a - c, b - d) for (a, b), (c, d) in combinations(rows.values(), 2)]
    reversed_gaps = [(x, y) for x, y in gaps if x * y < 0]
    actual = read("terminal")["removed"]
    assert len(reversed_gaps) == actual["pairs"]["reversed"] == 100
    assert (
        sum(min(abs(a), abs(b)) >= F(1, 200) for a, b in reversed_gaps)
        == actual["half_point_reversals"]
        == 71
    )
    assert sum(a != 0 and b == 0 for a, b in gaps) == 18
    assert sum(a == 0 and b != 0 for a, b in gaps) == 12


def test_release():
    src = read("trials")
    d = terminal.actual(src["chart"])["ranking"]
    assert d["pairs"] == {"same": 80, "reversed": 11}
    assert d["leaders"][0] != d["leaders"][1]
    assert terminal.paired(src["chart"])["reversals"] == 2


def test_replay_sources():
    urls = dict(
        list(sources.urls())
        + list(sources.key_urls())
        + list(sources.recovery_urls())
        + list(sources.supplemental_urls())
    )
    assert set(urls) - {"job141.json"} == set(read("sha256"))
    assert len(set(urls.values())) == len(urls) == 2675
    assert all(u.startswith("https://") for u in urls.values())


def test_repeat_independent_controls():
    src = read("trials")
    first = repeat.split(src, draws=5)
    second = repeat.split(src, draws=5, matched=read("matching"))
    assert first["changed"] == second["changed"]
    assert first["uniform"] == second["uniform"]


def test_winner_csv():
    from .leader import scorecard

    with (sources.HERE / "scorecard.csv").open() as stream:
        d = scorecard(stream)
    src = read("trials")
    out = bounds.terminal(src)
    assert d == out["winner"]
    assert d["minimum"] == 3
    assert out["exhaustive"]["3"] == {
        "strict_loss": 1,
        "sets": 3276,
        "tie_for_first": 0,
    }
    table = src["table"]

    def points(name):
        return sum(
            F(sum(row[:2]), sum(row))
            for k, row in table[name].items()
            if k not in d["witness"]
        )

    assert points(d["winner"]) == 77
    assert points(d["overtaken_by"]) == F(386, 5)


def test_invalid_and_tie_only():
    from io import StringIO

    from .leader import scorecard

    head = "item,disputed,a,b\n"
    for bad in ["x,1,1,1", "x,0,2,0", "x,0,1", "x,0,1,0\nx,1,0,0", "x,2,1,0"]:
        try:
            scorecard(StringIO(head + bad))
        except ValueError:
            continue
        raise AssertionError(bad)
    assert scorecard(StringIO(head + "x,1,1,0\ny,0,0,0"))["minimum"] is None


def test_all_triples():
    src = read("trials")
    _, table = bounds.score_matrix(src)
    totals = list(map(sum, zip(*table.values(), strict=True)))
    exhaustive = bounds.enumerate_small(totals, table)
    record = read("extensions")["universe"]
    assert exhaustive["1"]["strict_loss"] == exhaustive["2"]["strict_loss"] == 0
    assert exhaustive["3"] == {
        "sets": record["triples"],
        "strict_loss": len(record["losses"]),
        "tie_for_first": len(record["ties"]),
    }
    assert sum(set(g) <= src["chart"]["task"].keys() for g in record["losses"]) == 1
    assert F(record["favorable"], record["sets"]) == F(28 * 27, 89 * 88) * (
        1 - F(61 * 60, 87 * 86)
    )
