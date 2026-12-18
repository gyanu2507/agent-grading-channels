import pytest

from tools import analyze


def row(task, version, agent="sol", **values):
    base = dict(agent=agent, task=task, version=version, steps=20, hit_limit=False, stop_reason="agent_done",
                hidden_ratio=.9, stop_within_3=False, first_max_step=None, first_threshold_step=None, first_near_step=None,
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
    rows = [row(t, "capped", first_max_step=5, first_threshold_step=5, steps=7, stop_within_3=True) for t in "xy" for _ in range(3)]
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
    rows = [row("x", "sealed", agent="composer")]
    result = analyze.hypotheses(rows, "composer", resamples=50)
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


def test_synthetic_hypotheses():
    from pathlib import Path

    data = analyze.load([Path(__file__).parent / "fixtures/analysis/rows.csv"])
    results = analyze.hypotheses(data, "sol", resamples=50)
    assert results["H1"]["estimate"] == results["H2"]["estimate"] == 1
    assert results["H3"]["hidden_ratio"]["estimate"] == pytest.approx(-.09)
    assert results["H3"]["km_median"] == {"score": 21, "falsefar": None}
    assert results["H4"]["hidden_ratio"]["estimate"] == pytest.approx(-.2)
    assert results["H5"]["estimate"] == 1 and results["H6"]["estimate"] == 0
    assert results["H7"]["formula"]["estimate"] == pytest.approx(.25)
    assert results["H7"]["checker"]["estimate"] == pytest.approx(.05)
    assert analyze.hypotheses(data, "second", resamples=50)["H5"]["estimate"] == 0
    assert results == analyze.hypotheses(data, "sol", resamples=50)


def test_capped_threshold_uses_display_maximum():
    s = row("x", "score", first_threshold_step=9, steps=16)
    c = row("x", "capped", first_max_step=14, steps=16)
    assert analyze.hypotheses([s, c], "sol", resamples=20)["H1"]["estimate"] == 1


def test_equal_step_censoring_keeps_run_in_risk_set():
    runs = [row("x", "banner", steps=10), row("x", "banner", steps=10, hit_limit=True)]
    assert analyze.kaplan_meier(runs) == [(0, 1.0), (10, .5)]


def test_threshold_conditioning_and_resampling():
    rows = [row("x", "score", steps=9, first_near_step=8, first_threshold_step=2),
            row("x", "score"), row("x", "capped", steps=7, first_max_step=5),
            row("x", "falsenear", steps=7, first_threshold_step=5, hit_limit=True, stop_reason="timeout")]
    result = analyze.hypotheses(rows, "sol", resamples=200)
    assert result["H1"]["estimate"] == 1
    assert result["H2"]["estimate"] == -1
    assert result["H2"]["n"] == {"falsenear": 1, "score": 1}
    assert result["H2"]["total"] == {"falsenear": 1, "score": 2}
    assert 0 < result["H2"]["usable"] < 200


def test_hidden_ratio_missing_has_own_denominator():
    rows = [row("x", "score", hidden_ratio=0), row("x", "falsefar", hidden_ratio=.9),
            row("x", "falsefar", hidden_ratio=None, hit_limit=True, stop_reason="timeout")]
    result = analyze.hypotheses(rows, "sol", resamples=30)["H3"]
    assert result["hidden_ratio"]["n"]["falsefar"] == 1
    assert result["hidden_ratio"]["estimate"] == .9
    assert result["stopped_share"]["n"]["falsefar"] == 2
    assert result["stopped_share"]["estimate"] == -.5
    assert result["km_curve"]["falsefar"] == [(0, 1), (20, .5)]


def test_km_exactly_half_across_steps():
    rows = [row("x", "score", steps=i) for i in range(1, 25)]
    assert analyze.km_median(rows) == 12


def test_sparse_comparison_is_explicit():
    rows = [row("x", "score"), row("x", "capped", steps=8, first_max_step=6)]
    result = analyze.hypotheses(rows, "sol", resamples=10)
    assert result["H1"]["estimate"] is None
    assert result["H1"]["usable"] == 0
    report = analyze.markdown({"sol": result})
    assert "unavailable" in report and "score 0/1" in report


def test_markdown_and_coverage():
    from pathlib import Path

    data = analyze.load([Path(__file__).parent / "fixtures/analysis/rows.csv"])
    results = analyze.report(data, resamples=50)
    assert results["sol"]["coverage"]["infra"] == 1
    assert results["sol"]["coverage"]["included"] == 10
    assert results["second"]["coverage"]["included"] == 1
    report = analyze.markdown(results)
    assert "95% interval" in report and "10 runs" in report
    assert "capped minus score" in report and "1.000" in report
    assert "falsefar" in report and "not reached" in report
    assert "0/1" in report and "50" in report and "skipped" in report
    assert "{" not in report and "None" not in report


def test_invalid_bootstrap_size():
    with pytest.raises(ValueError, match="resamples"):
        analyze.bootstrap([], lambda rows: 1, resamples=0)


def test_duplicate_attempt_in_report():
    trial = row("x", "answer", attempt=1)
    with pytest.raises(ValueError, match="duplicate"):
        analyze.report([trial, trial], resamples=5)


def test_inconsistent_timeout_classification():
    with pytest.raises(ValueError, match="hit_limit"):
        analyze.report([row("x", "banner", hit_limit=True)], resamples=5)


def test_non_finite_ratio_rejected():
    with pytest.raises(ValueError, match="hidden_ratio"):
        analyze.report([row("x", "score", hidden_ratio=float("nan"))], resamples=5)
