"""Synthetic first assignment and power checks."""

import json
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from grid.confirm.power import pvalue
from grid.confirm.run import Capture
from grid.replication import analyze, controller


def test_capture(tmp_path):
    for seed in (3, 10, 23):
        root = tmp_path / str(seed)
        job = root / "wave01"
        name = "pack-signal__abc"
        f = job / name / "agent"
        f.mkdir(parents=True)
        ctrl = Capture(job)
        ctrl.flip = lambda seed=seed: seed % 2
        for i in range(3):
            token = str(i) * 24
            (f / f"source-{token}").write_text(str(i))
            (f / f"request-{token}").write_text(json.dumps([None if i == 0 else 1] * 5))
            ctrl.poll(job)
            assert (f / f"response-{token}").read_text() == str(
                int(i > 0) * int(seed % 2)
            )
            if i == 1:
                ctrl = Capture(job)
        assert (root / "wave01.snapshots" / name / "solve.py").read_text() == "1"
        entries = [
            json.loads(l) for l in (root / "wave01.jsonl").read_text().splitlines()
        ]
        assert [x["snapshot"] for x in entries] == [False, True, False]
        assert [x["arm"] for x in entries] == [None, seed % 2, seed % 2]


def test_missing_source_still_assigned(tmp_path):
    c = Capture(tmp_path / "job")
    c.flip = lambda: 0
    assert (
        c.decide("cache-signal__abc", "1" * 24, [1] * 5, controller.targets("cache"))
        == 0
    )
    assert not json.loads(c.ledger.read_text())["snapshot"]


def test_operating_calculation():
    for seed in range(20):
        rng = Random(seed)
        records = []
        groups = []
        for t in range(7):
            rows = [
                {
                    "agent": "sol",
                    "task": t,
                    "offer": rng.randrange(2),
                    "rapid": rng.randrange(2),
                }
                for _ in range(15)
            ]
            m = sum(r["offer"] for r in rows)
            a, b = (
                sum(r["rapid"] for r in rows if r["offer"] == arm) for arm in (1, 0)
            )
            records += rows
            groups.append((15, m, a, b))
        assert pvalue(groups) == analyze.assess(records)
