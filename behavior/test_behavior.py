import json
from collections import Counter
from itertools import product
from statistics import mean

from . import analysis, extract, followup, live, sensitivity
from .reproduce import load, same


def native(name, command):
    return {
        "role": "assistant",
        "tool_calls": [
            {"function": {"name": name, "arguments": json.dumps({"command": command})}}
        ],
    }


def text(cmd):
    return {"role": "assistant", "content": "```bash\n" + cmd + "\n```"}


def output(body, code=0):
    return {
        "role": "user",
        "content": f"<returncode>{code}</returncode>\n<output>\n{body}\n</output>\nextra reminder",
    }


def test_syntax():
    for cmd in ("pytest tests/x.py", "python -m pytest"):
        assert extract.action(native("bash", cmd), "tool") == ("bash", cmd)
        assert extract.action(text(cmd), "ticks") == ("bash", cmd)
        xml = {
            "content": f"<function=bash>\n<parameter=command>{cmd}</parameter>\n</function>"
        }
        assert extract.action(xml, "xml") == ("bash", cmd)
    assert not extract.action(
        {"content": text("submit")["content"] + "\n" + text("ls")["content"]}, "ticks"
    )
    assert not extract.action({"tool_calls": []}, "tool")
    assert not extract.action({"content": "I should submit."}, "xml")


def test_test_evidence():
    assert extract.summary("pytest", "2 passed in 0.4s") == "p"
    assert extract.summary("pytest", "2 passed, 1 failed in 0.4s") == "f"
    assert extract.summary("pytest", "1 failed in 1s\n2 passed in 0.4s") == "multiple"
    assert (
        extract.summary("pytest", "Output truncated\n2 passed in 0.4s") == "truncated"
    )
    assert extract.summary("pytest | tail", "2 passed in 0.4s") == "complex"
    assert extract.summary("pytest", "1 skipped in 0.2s") == "neutral"


def test_confirmation_is_separate():
    msg = [
        native("bash", "pytest"),
        {"role": "tool", "content": [{"text": "1 passed in 0.1s"}]},
        native("submit", ""),
        {"role": "tool", "content": extract.REVIEW},
        native("bash", "rm reproduce.py"),
        native("str_replace_editor", "str_replace"),
        native("submit", ""),
    ]
    r = extract.parse(msg, "tool", Counter())
    assert r[:6] == [5, [2, 5], [2], [4], [3], [1]]
    row = ["m", "r", "i", "h", False, *r[:-1], "tool", "uid", r[-1]]
    _, _, _, d, v, _ = next(analysis.landmarks([row]))
    assert d["submit1"] == 1 and d["confirm3"] == 0 and d["confirm5"] == 1
    assert d["write3"] == 0 and v["write"] == 1 and v["remove"] == 1
    assert v["prompt_again"] == 1 and v["immediate"] == 0


def test_repeat_and_censoring():
    row = [
        "m",
        "r",
        "i",
        "h",
        True,
        6,
        [],
        [],
        [],
        [],
        [],
        "tool",
        "u",
        [[1, "f", "x"], [2, "p", "y"], [5, "p", "x"]],
    ]
    s, _, _, d, _, _ = next(analysis.landmarks([row], True))
    assert s == "p" and d["submit1"] == 0 and d["submit3"] is None
    row[6] = [4]
    assert not list(analysis.landmarks([row], True))


def test_overlap_weights():
    items = []
    for repo, n, m in (("a", 3, 1), ("b", 2, 2), ("c", 0, 7)):
        for s, count in (("p", n), ("f", m)):
            for _ in range(count):
                items.append(
                    (s, (repo,), "i", {"y": int(repo == "a" and s == "p")}, None, None)
                )
    b = analysis.balance(items, "y")
    assert b["p"] == 5 and b["f"] == 3 and b["omit"] == [0, 1]
    assert abs(b["delta"] - 3 / 7) < 1e-12


def test_file_selection():
    sel = followup.selectors
    assert sel("pytest ./tests/a.py::test_foo -q") == sel(
        "cd /app && python -m pytest tests/a.py | tail"
    )
    assert len(sel("pytest a.py b.py --maxfail=1")) == 2
    for arg in ("-k test_b", "tests/", "../a.py", "/tmp/x.py", "--ignore a.py"):
        assert not sel("pytest " + arg)


def test_live_windows():
    submit = text("echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT && git add -A")
    cmd = text("pytest a.py")
    msg = [
        cmd,
        output("1 failed in 1s", 1),
        text("pytest b.py"),
        output("1 passed in 1s"),
        cmd,
        output("1 passed in 1s"),
        submit,
        cmd,
    ]
    rows = [("m", ["r", "i", "h", *live.parse(msg, Counter())])]
    assert next(live.select(rows))[3] == {"submit": 1, "retry": 1}
    assert next(live.select(rows, repeat=True))[3] == {"submit": 1, "retry": 0}
    assert not list(live.select(rows, zero=True))
    assert followup.race(rows)["f"]["disjoint"] == 1
    assert followup.race(rows)["f"]["new_file"] == 1


def test_same_exit_and_clipping():
    c = text("pytest | tail")
    msg = [c, output("1 failed in 0.5s"), text("pytest"), output("1 passed in 1s")]
    rows = [("m", ["r", "i", "h", *live.parse(msg, Counter())])]
    assert next(live.select(rows, filters=True, zero=True))[0] == "f"
    assert next(live.select(rows))[0] == "p"
    assert next(live.select(rows))[3]["submit"] is None
    msg[3]["content"] += "<output_tail>omitted</output_tail>"
    assert len(live.parse(msg, Counter())[-1]) == 1


def test_brier_algebra():
    for n, m in product(range(1, 7), repeat=2):
        for a, b in product(range(n + 1), range(m + 1)):
            obs = [
                (s, None, None, {"submit": int(i < yes)}, None, None)
                for s, k, yes in (("p", n, a), ("f", m, b))
                for i in range(k)
            ]
            got = followup.decompose(obs, live.P, live.BASE)
            direct = mean(
                (live.P[s] - d["submit"]) ** 2 - (live.BASE - d["submit"]) ** 2
                for s, _, _, d, _, _ in obs
            )
            assert abs(got["excess"] - direct) < 1e-12
            assert abs(sensitivity.quantities([n, a, m, b])[1] - direct) < 1e-12
            assert (got["separation"] > 0) == (
                live.P["p"] - live.P["f"] > got["break_even"]
            )


def test_pins_and_source_rates():
    d = load("smith")
    a = analysis.results(list(analysis.landmarks(d["tool"]["rows"])))["submit3"]
    for s in "pf":
        assert a[s][0] / a[s][1] == live.P[s]
    assert (a["p"][0] + a["f"][0]) / (a["p"][1] + a["f"][1]) == live.BASE
    assert set(load("live")) == set(live.PINS)
    assert len(extract.SOURCE["files"]) == 10


def test_each_observed_window():
    for name, g in load("live").items():
        for row in g["rows"]:
            _, _, _, n, sub, calls, events = row
            eligible = [
                e for e in events if e[3] == "plain" and not any(i <= e[0] for i in sub)
            ]
            if not eligible:
                continue
            t, s, cmd, *_ = eligible[0]
            seen = next(live.select([(name, row)]))
            assert s == seen[0]
            window = list(range(t + 1, min(n, t + 5) + 1))
            submission = any(i in sub for i in window[:3])
            repeat = any(
                j in window and key == cmd and not any(i <= j for i in sub)
                for j, key, _ in calls
            )
            assert seen[3]["submit"] == int(submission)
            assert seen[3]["retry"] == int(repeat)


def test_repeatable_resampling():
    blocks = [[1, 1, 1, 0], [2, 1, 1, 0], [3, 0, 1, 1]]
    assert sensitivity.bootstrap(blocks, 4, 100) == sensitivity.bootstrap(
        blocks, 4, 100
    )
    assert not same({"a": [1]}, {"a": [True]})
