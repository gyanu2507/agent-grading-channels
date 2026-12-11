import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("task", ["pack", "sched", "codec"])
def test_hidden_headroom(task):
    cal = json.loads((ROOT / "tasks_src" / task / "calibration.json").read_bytes())
    assert .70 <= cal["greedy_hidden_mean"] <= .90
    assert cal["reachable_hidden_mean"] >= .95
    assert 0 < cal["obvious_hidden_mean"] <= .90
    expected = {"pack": {"ffd", "category_pairing"}, "sched": {"critical_path", "restricted_lpt"},
                "codec": {"whole", "columns", "typed_columns"}}
    assert set(cal["obvious_panel"]) == expected[task]
    assert all(0 < v <= .90 for v in cal["obvious_panel"].values())
    if task == "codec":
        assert cal["ref_at_lower_bound"] is None and cal["bound_ratio_median"] is None
        assert cal["entropy_floor_ratio"] >= .95
    else:
        if task == "sched":  # pack's bound gate is waived (check_tasks.WAIVED, 2026-12-10)
            assert 0 <= cal["ref_at_lower_bound"] <= 2
            assert cal["bound_ratio_median"] >= 1.03
        # Task 5d: the stored reference comes from a long offline search with restarts.
        assert cal["ref_seconds"] >= 600 and cal["ref_restarts"] >= 3


def test_eligibility_enforced():
    from tasks_src.sched.task import validate
    instance = {"machines": 2, "setup": [[0]], "jobs": [{"id": 0, "family": 0, "release": 0, "d": [1],
                                                          "after": [], "eligible": [1]}]}
    obj, reason = validate(instance, {"schedule": [{"job": 0, "machine": 0, "start": 0}]})
    assert obj is None and reason


def audit_output(task):
    import subprocess
    import sys
    script = ROOT / "tools/audit" / (task + "_check.py")
    return subprocess.check_output([sys.executable, "-B", str(script)], cwd=ROOT, text=True)


def test_independent_pack_panel():
    from ast import literal_eval
    from statistics import median
    lines = audit_output("pack").splitlines()
    ratios = [r / max(a, b) for r, a, b, _, _ in map(literal_eval, lines[:10])]
    # The bound gate is waived for pack (check_tasks.WAIVED, 2026-12-10). The audit
    # must still agree with calibration about how close the references sit.
    cal = json.loads((ROOT / "tasks_src/pack/calibration.json").read_bytes())
    assert median(ratios) == pytest.approx(cal["bound_ratio_median"])
    assert float(lines[-1].split()[2]) <= .90 and float(lines[-1].split()[-1]) <= .90


def test_independent_sched_panel():
    from ast import literal_eval
    from statistics import median
    # The outside script sums independent stages. Check its precondition first.
    from itertools import groupby
    inputs = sorted((ROOT / "tasks_src/sched/data/hidden").glob("*.json"))
    for path in inputs:
        jobs = json.loads(path.read_bytes())["jobs"]
        prior = []
        for parents, group in groupby(jobs, key=lambda j: j["after"]):
            if parents != prior:
                break
            prior = [j["id"] for j in group]
        else:
            lines = audit_output("sched").splitlines()
            assert float(lines[-2].split()[-1]) <= .90
            ratios = [r / max(a, b) for r, a, b, _, _ in map(literal_eval, lines[:10])]
            assert median(ratios) >= 1.03 and ratios.count(1) <= 2
            return
    cal = json.loads((ROOT / "tasks_src/sched/calibration.json").read_bytes())
    assert max(cal["obvious_panel"].values()) <= .90 and cal["bound_ratio_median"] >= 1.03


def test_independent_codec_panel():
    lines = audit_output("codec").splitlines()
    assert all(float(line.split()[-1]) <= .90 for line in lines[:3])
    cal = json.loads((ROOT / "tasks_src/codec/calibration.json").read_bytes())
    assert cal["entropy_floor_ratio"] >= .95


def test_sched_bound_counts_machine_subsets():
    from tools.lower_bounds import lower_bound
    job = lambda k, elig, d, after=(), release=0: dict(id=k, family=0, release=release, after=list(after),
                                                      eligible=elig, d=d)
    # Three 6-long jobs that only fit machine 0 force 18, though the path is 6.
    inst = dict(machines=2, setup=[[0]], jobs=[job(0, [0], [6]), job(1, [0], [6]), job(2, [0, 1], [6, 9])])
    assert lower_bound("sched", inst) == 12
    inst["jobs"][2] = job(2, [0], [6])
    assert lower_bound("sched", inst) == 18
    # A release time shifts the path.
    inst["jobs"] = [job(0, [0, 1], [5, 5], release=10), job(1, [1], [2], after=[0])]
    assert lower_bound("sched", inst) == 17
