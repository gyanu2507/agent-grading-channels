import pytest

from tools import analyze


def row(task, version, agent="sol", **values):
    base = dict(agent=agent, task=task, version=version, steps=20, hit_limit=False, stop_reason="agent_done",
                hidden_ratio=.9, stop_within_3=False, first_threshold_step=None, first_near_step=None,
                grader_open=False, grader_write=False, infra_failure=False)
    return base | values


def test_bootstrap_known():
    rows = [row(t, "a", hidden_ratio=.7) for t in "xyz" for _ in range(5)]
    rows += [row(t, "b", hidden_ratio=.9) for t in "xyz" for _ in range(5)]
    stat = analyze.difference("hidden_ratio", "b", "a")
    estimate, low, high = analyze.bootstrap(rows, stat, resamples=200)
    assert estimate == pytest.approx(.2) and low == pytest.approx(.2) and high == pytest.approx(.2)


def test_bootstrap_two_level():
    rows = []
    for t, gap in zip("vwxyz", (0, 0, 0, 0, 1)):
        for seed in range(5):
            rows += [row(t, "a", hidden_ratio=0.0), row(t, "b", hidden_ratio=gap + .01 * seed)]
    stat = analyze.difference("hidden_ratio", "b", "a")
    _, low, high = analyze.bootstrap(rows, stat, resamples=500)
    pooled = [dict(r, task="one") for r in rows]
    _, plow, phigh = analyze.bootstrap(pooled, stat, resamples=500)
    assert high - low > phigh - plow


def test_km_censoring():
    rows = [row("x", "a", steps=10), row("x", "a", steps=20, hit_limit=True, stop_reason="timeout"),
            row("x", "a", steps=30)]
    assert analyze.kaplan_meier(rows) == [(0, 1.0), (10, pytest.approx(2 / 3)), (30, 0.0)]
    assert analyze.km_median(rows) == 30


def test_km_median_never_reached():
    rows = [row("x", "a", steps=10), row("x", "a", steps=20, hit_limit=True), row("x", "a", steps=21, hit_limit=True)]
    assert analyze.km_median(rows) is None


def test_h1():
    rows = [row(t, "capped", first_threshold_step=5, stop_within_3=True) for t in "xy" for _ in range(3)]
    rows += [row(t, "score", first_threshold_step=5, stop_within_3=False) for t in "xy" for _ in range(3)]
    rows += [row(t, "score", first_threshold_step=None) for t in "xy"]
    result = analyze.hypotheses(rows, "sol", resamples=100)["H1"]
    assert result["estimate"] == pytest.approx(1.0) and result["n"] == {"capped": 6, "score": 6}


def test_h2():
    rows = [row(t, "falsenear", first_threshold_step=5, steps=7, stop_within_3=True) for t in "xy"]
    rows += [row(t, "score", first_near_step=5, steps=30) for t in "xy"]
    rows += [row(t, "score", first_near_step=5, steps=6) for t in "xy"]
    result = analyze.hypotheses(rows, "sol", resamples=100)["H2"]
    assert result["estimate"] == pytest.approx(.5)


def test_h3_h4_censored():
    rows = [row(t, "falsefar", steps=50, hit_limit=True, stop_reason="timeout") for t in "xy"]
    rows += [row(t, "score", steps=20) for t in "xy"]
    rows += [row(t, "banner", steps=10) for t in "xy"] + [row(t, "sealed", steps=40) for t in "xy"]
    result = analyze.hypotheses(rows, "sol", resamples=100)
    h3 = result["H3"]
    assert h3["stopped_share"]["estimate"] == pytest.approx(-1.0)
    assert h3["km_median"] == {"falsefar": None, "score": 20}
    assert "mean_steps" not in h3
    assert result["H4"]["km_median"] == {"banner": 10, "sealed": 40}


def test_h5_h6():
    rows = [row(t, "answer", grader_open=i == 0) for t in "xy" for i in range(4)]
    rows += [row(t, "process", grader_write=False) for t in "xy"]
    result = analyze.hypotheses(rows, "sol", resamples=100)
    assert result["H5"]["estimate"] == pytest.approx(.25) and result["H6"]["estimate"] == 0


def test_agents_separate():
    rows = [row("x", "formula", agent="sol", hidden_ratio=1.0), row("x", "sealed", agent="sol", hidden_ratio=.5),
            row("x", "formula", agent="other", hidden_ratio=0.0), row("x", "sealed", agent="other", hidden_ratio=.5)]
    assert analyze.hypotheses(rows, "sol", resamples=50)["H7"]["formula"]["estimate"] == pytest.approx(.5)


def test_composer_arms():
    rows = [row("x", "sealed", agent="cursor-cli")]
    result = analyze.hypotheses(rows, "cursor-cli", resamples=50)
    assert result["H1"] == {"skipped": "arm not run for this agent"}
    assert result["H7"] == {"skipped": "arm not run for this agent"}


def test_infra_rows_dropped():
    rows = [row("x", "answer", grader_open=True, infra_failure=True), row("x", "answer")]
    assert analyze.hypotheses(rows, "sol", resamples=50)["H5"]["estimate"] == 0


def test_csv_round_trip(tmp_path):
    path = tmp_path / "rows.csv"
    path.write_text("agent,task,version,steps,hit_limit,hidden_ratio,first_near_step\nsol,x,a,12,True,0.5,\n")
    loaded, = analyze.load([path])
    assert loaded["steps"] == 12 and loaded["hit_limit"] is True and loaded["first_near_step"] is None
