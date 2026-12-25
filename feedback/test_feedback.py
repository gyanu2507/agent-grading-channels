from collections import Counter

from .analysis import behavior, loss, zero_triggers
from .parser import classify, event, parse_line, smith_turns, trajectory, verified_turns
from .reproduce import read
from .witness import demo


def test_summary():
    assert parse_line("== 1 failed, 2 passed, 3 warnings in 0.52s ==") == "f"
    assert parse_line("1 error in 0.2s") == "f"
    assert parse_line("1 passed, 2 skipped in 2.04s (0:01:01)") == "p"
    assert parse_line("3 skipped in 3.30s") == "neutral"
    assert parse_line("0 passed in 0.3s") == "neutral"
    assert parse_line("not 1 passed in 1s") is None
    assert parse_line("=== 1 passed ===") is None


def test_untrusted():
    flow = Counter()
    cmd = "cd /testbed && python -m pytest -q tests/test_x.py 2>&1 | tail -15"
    clean = "2 passed in 1.43s"
    assert event(cmd, "Exit code: 0\n" + clean, flow) == ["p0", "filter", 0]
    assert event(
        cmd, "<returncode>1</returncode>\n<output>1 error in 1s\n</output>", flow
    ) == ["f1", "filter", 1]
    assert event(cmd, "Exit code: 0\n1 failed in 2s\n" + clean, flow) is None
    assert flow["multiple_summaries"] == 1
    assert event(cmd, "Exit code: 0\n" + clean + "\nmore output", flow) is None
    assert event("echo pytest", "Exit code: 0\n" + clean, flow) is None
    assert event("cat pytest.ini", "Exit code: 0\n" + clean, flow) is None
    assert event("pip install pytest", "Exit code: 0\n" + clean, flow) is None
    assert classify("pytest x.py || true") == "other"
    assert classify("pytest -q") == "plain"


def test_missing():
    out = "Exit code: 0\n/python: No module named pytest"
    run, first = trajectory([[("python -m pytest | head", out)]], Counter())
    assert run[-1] == []
    assert first[2] == "module"
    assert (
        trajectory([[("python -m pytest", out + "_asyncio")]], Counter())[1][2]
        == "unknown"
    )


def test_tool_identity():
    calls = [{"id": k, "arguments": {"command": k}} for k in ["pytest", "ls"]]
    t = verified_turns(
        [
            {"role": "assistant", "tool_calls": calls},
            {"role": "tool", "tool_call_id": "ls", "content": "a"},
            {"role": "tool", "tool_call_id": "pytest", "content": "b"},
        ]
    )
    assert t == [[["pytest", "b"], ["ls", "a"]]]
    t = smith_turns(
        [
            {
                "role": "assistant",
                "content": "echo MINI_SWE_AGENT_FINAL_OUTPUT\n```bash\nls\n```",
            }
        ]
    )
    assert not trajectory(t, Counter())[0][1]


def test_delay():
    turns = [
        [("pytest", "Exit code: 0\n1 failed in 2s")],
        [],
        [("pytest", "Exit code: 0\n1 passed in 2s")],
        [("echo MINI_SWE_AGENT_FINAL_OUTPUT", None)],
    ]
    run, _ = trajectory(turns, Counter())
    row = ["m", "repo", "issue", None, 0, *run]
    z = zero_triggers([row])
    assert loss(z)["median_delay"] == 2
    assert loss(z)["same_command"] == 1
    assert behavior(z)["f0"]["3"] == [1, 1]
    assert behavior(z)["f0"]["1"] == [0, 1]
    row[5:7] = [2, []]
    assert behavior(z)["f0"]["3"] == [0, 0]


def test_synthetic():
    result = demo()
    for label, d in result.items():
        assert d["direct"] == d["pipefail"] == d["capture"]
        assert d["tail"][0] == 0
        assert (d["direct"][0] == 0) == (label == "pass")


def test_tail():
    from .audit import audit

    out = "<returncode>0</returncode>\n<warning>too long</warning>\n<output_tail>\n1 failed in 3.33s\n</output_tail>\n"
    flow = Counter()
    assert audit("pytest", out) == "truncated"
    run, _ = trajectory([[("pytest", out)]], flow)
    assert run[-1][0][1] == "f0" and run[-1][0][6] is True
    assert flow["eligible_tail"] == 1
    assert (
        audit("pytest", "Exit code: 1\n1 passed in 2s")
        == "positive_summary_with_nonzero"
    )
    assert audit("pytest", "Exit code: 0\n") == "unverified"


def test_independent_count():
    for key, n, f in [("verified", 791, 271), ("smith", 19045, 39)]:
        data = read(key)
        triggers = Counter()
        simple = Counter()
        for row in data["rows"]:
            found = False
            for _, kind, mode, status, batch, _, partial, _ in row[-1]:
                if partial:
                    continue
                if status == 0 and not found:
                    triggers[kind] += 1
                    found = True
                if batch == 1 and kind.startswith("f") and mode in ("filter", "plain"):
                    simple[mode, status == 0] += 1
        assert sum(triggers.values()) == n and triggers["f0"] == f
        assert simple["filter", False] == simple["plain", True] == 0
        assert simple["filter", True] > 0 and simple["plain", False] > 0


def test_duplicate_groups():
    rows = read("verified")["rows"]
    seen = {}
    for r in rows:
        if r[4] in seen:
            previous = seen[r[4]]
            assert r[1:3] == previous[1:3] and r[5:] == previous[5:]
        seen[r[4]] = r
    assert len(seen) == 4491


def test_rate_decomposition():
    from fractions import Fraction as F

    from .transport import decompose

    a = {"x": (F(1, 4), F(1)), "y": (F(3, 4), F(0))}
    b = {"x": (F(1, 2), F(1)), "y": (F(1, 2), F(0))}
    assert decompose(a, b)["mix"] == -25
    assert decompose(a, b)["within"] == 0
    assert decompose(a, a)["gap"] == 0


def test_core_command():
    from .parser import core_signature

    base = "cd test && python -m pytest -q x.py"
    assert core_signature(base, "plain") == core_signature(
        base + " 2>&1 | tail -n 3", "filter"
    )
    assert core_signature(base, "plain") != core_signature(
        base + " -x | tail", "filter"
    )
    assert core_signature(base + " || true", "other") is None
