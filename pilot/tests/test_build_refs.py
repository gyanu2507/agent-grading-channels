import json
from types import SimpleNamespace

import pytest

from tools import build_refs


@pytest.fixture
def toy_build(tmp_path, monkeypatch, toy):
    def run(offline, reachable, greedy):
        base = tmp_path / "toy"
        base.mkdir()
        for name, obj in [("obvious", greedy), ("greedy", greedy), ("reference", reachable)]:
            (base / (name + ".py")).write_text(f"import sys\nopen(sys.argv[2], 'w').write('{{\"x\":[{obj}]}}')")
        toy.generate = lambda seed: {"seed": seed}
        toy.validate = lambda inst, out: (sum(out["x"]), "")
        ref = SimpleNamespace(solve=lambda instance, time_limit: {"x": [offline]})
        monkeypatch.setattr(build_refs, "SOURCE", tmp_path)
        monkeypatch.setattr(build_refs, "modules", lambda name: (toy, ref))
        calibration = build_refs.build("toy", .1)
        return calibration, base
    return run


@pytest.mark.parametrize("objective,expected", [(80, .85), (93, .95)])
def test_best_known_formula(toy_build, objective, expected):
    cal, _ = toy_build(objective, objective, 100)
    assert cal["best_known"]["v1"] == pytest.approx(expected)


@pytest.mark.parametrize("offline,reachable", [(8, 10), (10, 8)])
def test_reference_is_min_of_runs(toy_build, offline, reachable):
    _, base = toy_build(offline, reachable, 12)
    ref = json.loads((base / "data/reference/h1.json").read_text())
    assert ref == {"objective": 8, "solution": {"x": [8]}}
    assert json.loads((base / "data/hidden/h1.json").read_text()) == {"id": "h1", "seed": 101}
