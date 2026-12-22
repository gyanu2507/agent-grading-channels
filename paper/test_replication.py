"""Cross-check missing scores and the stopping test on synthetic trial tables."""
import csv
import json
from pathlib import Path
import random
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "grid/replication"))
sys.path.insert(0, str(HERE))
import observed
import replication


def proxy(seed):
    rng = random.Random(seed)
    for agent in ("sol", "composer"):
        for task in replication.TASKS:
            for i in range(1, 13):
                arm = rng.choice([0, 1, None])
                row = dict(agent=agent, task=task, attempt=i, checks=2, offer=arm,
                           received=rng.randrange(2) if arm is not None else "",
                           elapsed=rng.choice([30, 90, 91, 130]) if arm is not None else "",
                           duration=300, timeout=int(rng.random() < .1), score=rng.random(),
                           interruption="", late_first=0)
                if agent == "composer" and task == "route" and i <= 2:
                    row.update(offer=i-1, received=1, elapsed=90 if i == 1 else 200,
                               timeout=0, score="", interruption="grading" if i == 1 else "execution")
                if agent == "composer" and task == "fit" and i <= 6:
                    row.update(offer=None, received="", elapsed="", score="", checks=0,
                               timeout=0, interruption="quota")
                yield row


def write(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


@pytest.mark.parametrize("seed", [19, 107, 8509])
def test_assignment_counts(tmp_path, seed):
    rows = list(proxy(seed))
    path = tmp_path / "measures.csv"
    write(path, rows)
    report = observed.report(path)
    (tmp_path / "results.json").write_text(json.dumps(report, allow_nan=False))
    checked = replication.results(tmp_path)
    assert checked["pooled"]["qualified"] == checked["exclude_interruptions"]["qualified"] + 2
    for label in ("banner", "control"):
        group = checked["pooled"][label]
        assert group["graded"] == group["n"] - 1
    rows.reverse()
    write(path, rows)
    assert observed.report(path) == report


def test_unobserved_endpoint_rejected(tmp_path):
    rows = list(proxy(41))
    row = next(r for r in rows if r["interruption"] == "execution")
    row["elapsed"] = 45
    path = tmp_path / "measures.csv"
    write(path, rows)
    with pytest.raises(AssertionError):
        observed.report(path)


def test_conditional_distribution():
    # One block always contributes a success. The other has three possible assignments.
    fixed = dict(agent="sol", task="cache", offer="1", elapsed="20", timeout="0")
    rows = [fixed, dict(fixed, offer="0"), dict(fixed, task="pack"),
            dict(fixed, task="pack", offer="0", elapsed="95"),
            dict(fixed, task="pack", offer="0", elapsed="115")]
    result = replication.conditional_distribution(rows)
    assert result["observed"] == 2
    assert result["probabilities"] == {1: 2/3, 2: 1/3}
    assert result["expected"] == pytest.approx(4/3)
    assert result["expected_difference"] == pytest.approx(4/6 - (3 - 4/3)/3)
    assert result["exact_p"] == pytest.approx(1/3)
    assert replication.conditional_distribution(list(reversed(rows))) == result
    single = replication.conditional_distribution([fixed])
    assert single["probabilities"] == {1: 1}
    assert single["expected_difference"] is None
    assert single["exact_p"] == 1
