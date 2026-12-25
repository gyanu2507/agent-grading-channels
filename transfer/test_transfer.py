from collections import Counter
from itertools import combinations, product
from random import Random

import pytest

from . import (
    archives,
    prefix_audit,
    schedules,
    sensitivity,
    sources,
    stability,
    synthesis,
)
from .reproduce import load, summary


def test_all_urls():
    names = [sources.path(url).name for url in sources.URLS]
    assert len(names) == len(set(names)) == 350
    assert set(names) == set(load("hashes"))
    assert all(len(v) == 64 for v in load("hashes").values())


def test_gray_frontier():
    rng = Random(4531)
    for _ in range(50):
        before, after = [
            {n: {i for i in range(6) if rng.choice([0, 1])} for n in range(5)}
            for _ in range(2)
        ]
        result = sensitivity.frontier(before, after)
        keys = result["changeable_keys"]
        hist = Counter()
        for bits in product((0, 1), repeat=len(keys)):
            subset = {k for k, b in zip(keys, bits, strict=True) if b}
            counts = {
                n: len(before[n] - subset) + len(after[n] & subset) for n in before
            }
            hist[
                str(
                    sum(
                        (len(before[a]) - len(before[b])) * (counts[a] - counts[b]) < 0
                        for a, b in combinations(counts, 2)
                    )
                )
            ] += 1
        assert result["histogram"] == hist


def test_partial_identification():
    def entry(passed, changes, letter):
        return {
            "passed": list(range(passed)),
            "cases": {str(i): [[], r] for i, r in enumerate(changes)},
            "letter_1129": letter,
            "literal_1129": False,
        }

    rows = {"a": entry(3, [0, 1], [False]), "b": entry(2, [1, 0], [False, True])}
    out = stability.exact(rows)
    assert out["not_strictly_separated"] == [["a", "b", -1, 2]]
    assert out["attainable_ranks"] == {"a": [1, 2], "b": [1, 2]}


def test_protocol_and_exploration():
    primary = load("answers")
    assert len(primary["outcomes"]) == 1
    old = load("historical")
    assert len(old["outcomes"]) == 26
    assert primary["included_prompts"] == old["included_prompts"]
    assert len(old["included_prompts"]) == 387
    for name, entry in old["outcomes"].items():
        assert len(entry["letter_1129"]) == 26
        assert 1129 not in entry["passed"]
        assert not (set(entry["passed"]) & set(map(int, entry["cases"])))
        assert name in old["files"]
    report = stability.report(old, load("version"))
    assert len(report["random_and_subset_bounds"]["all_five_tallies"]) == 8
    assert report == load("historical_report")
    assert all(
        not x.get("reversed")
        for x in report["random_and_subset_bounds"]["all_five_tallies"]
    )


def test_same_question_version_controls():
    old = load("historical")
    new = load("version")
    assert len(new["shared_excluding_1129"]) == 350
    keys = set(new["shared_excluding_1129"])
    assert 1129 not in keys
    for n in new["revised_passed"]:
        assert set(new["revised_passed"][n]) <= keys | {1129}
    results = stability.versions(old, new)
    a, b = results["flexibility"]["pairs_with_possible_reversal"][0]
    revised = set(results["flexibility"]["shortest_maximizer"])
    changed = [
        len((keys - revised) & set(old["outcomes"][n]["passed"]))
        + len(revised & set(new["revised_passed"][n]))
        for n in (a, b)
    ]
    assert changed[0] < changed[1] and results["scores"][a][0] > results["scores"][b][0]


def test_counts_and_repaired_scope():
    rows = load("translated")
    assert summary(rows) == load("aggregate")
    assert all(
        v["comma_removed_pass"] == v["extra_mark_pass_only_revised"] == v["pairs"]
        for v in rows["files"].values()
    )
    for prefix in ["a,b", "a،b", "中文，字", "a\nb", "İ, Σ"]:
        row = {
            "instruction_id_list": [prefix_audit.COMMA, prefix_audit.REPEAT],
            "kwargs": [{}, {"prompt_to_repeat": prefix}],
        }
        status = prefix_audit.inspect(row)["status"]
        assert (status == "impossible") == ("," in prefix)
        assert prefix_audit.scoped(prefix, prefix + " text")
        assert not prefix_audit.scoped(prefix, prefix)
        assert not prefix_audit.scoped(prefix, prefix + " text,")
        assert not prefix_audit.scoped(prefix, "!" + prefix + " text")
    with pytest.raises(ValueError):
        prefix_audit.inspect({})


def test_prefix_limits():
    assert archives.prefix_length("ABC suffix", "abc") == 3
    assert archives.prefix_length("İABC", "i\u0307a") == 2
    assert archives.prefix_length("a mismatched prefix", "ab") is None
    r = {
        "instruction_id_list": [prefix_audit.REPEAT, prefix_audit.COMMA, "unknown"],
        "kwargs": [{"prompt_to_repeat": "hello"}, {}, {}],
    }
    assert prefix_audit.inspect(r)["status"] == "unresolved"


def test_synthesis_never_converts_search_failure_to_impossibility():
    row = {"instruction_id_list": ["detectable_format:title"], "kwargs": [{}]}
    assert synthesis.check(row, lambda *_: [False]) == ("unresolved", "")
    row = {
        "instruction_id_list": [prefix_audit.REPEAT, prefix_audit.COMMA],
        "kwargs": [{"prompt_to_repeat": "hello, world"}, {}],
    }
    assert synthesis.check(row, lambda *_: [False])[0] == "conflict"


def test_held_out_schedule():
    rows = load("streams")
    assert all(
        len(r["cal"]) == 20
        and [r["g"], *r["cal"]] == sorted([r["g"], *r["cal"]], reverse=True)
        for r in rows
    )
    stats = schedules.study(rows)
    assert stats == load("schedules")
    assert stats["4"]["adaptive"] == stats["4"]["equal"] == 19
    assert stats["5"]["won"] == [1, 12] and stats["5"]["lost"] == []


def test_joint_missing_data_bounds():
    from .missing import classify

    pairs = list(combinations(range(5), 2)) + [(v, v) for v in range(5)]
    for (a, b), (c, d), (e, f), (g, h) in product(pairs, repeat=4):
        r = [
            (x - y, x - y + u - v)
            for x, y, u, v in product(
                range(a, b + 1), range(e, f + 1), range(c, d + 1), range(g, h + 1)
            )
        ]
        expected = (
            any(x * y < 0 for x, y in r),
            all(x * y < 0 for x, y in r),
            all(x > 0 and y > 0 for x, y in r) or all(x < 0 and y < 0 for x, y in r),
        )
        assert classify((a, b, c, d), (e, f, g, h)) == expected


def test_partial_keeps_complete_outcomes():
    from . import missing

    partial = load("partial")
    assert load("bounds") == missing.report(partial)
    for source in ["answers", "historical"]:
        for n, row in load(source)["outcomes"].items():
            assert all(v is not None for v in partial[n].values())
            expected = (set(row["passed"]) - {2785}) | {
                int(k) for k, v in row["cases"].items() if v[1]
            }
            assert {int(k) for k, v in partial[n].items() if v} == expected
