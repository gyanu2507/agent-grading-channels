from pathlib import Path
import json
import itertools
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import controller as c
import importlib.util

spec = importlib.util.spec_from_file_location("signal_analysis", HERE / "analyze.py")
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


def test_qualification():
    for task in a.TASKS:
        bounds = c.targets(task)
        assert c.qualifies([ref / (cut + .01) for ref, cut in bounds], bounds)
        assert not c.qualifies([ref / (cut - .01) for ref, cut in bounds], bounds)
        assert not c.qualifies([None]*5, bounds)
    assert c.qualifies([1]*5, [(1, 1)]*5)


def test_restart(tmp_path):
    for arm in (1, 0):
        folder = tmp_path / str(arm)
        directory = folder / "agent"
        directory.mkdir(parents=True)
        path = tmp_path / f"{arm}.jsonl"
        flips = iter([arm])
        for i, expected in enumerate([0, arm, arm, 0]):
            token = f"{i:024x}"
            values = [0.001]*5 if i in (1, 2) else [None]*5
            (directory / ("request-" + token)).write_text(json.dumps(values))
            ctrl = c.Controller(path, lambda: next(flips))
            ctrl.service(folder, "pack")
            reply = directory / ("response-" + token)
            assert reply.read_text() == str(expected)
            reply.unlink()
            c.Controller(path).service(folder, "pack")
            assert reply.read_text() == str(expected)
        assert len(path.read_text().splitlines()) == 4
        assert json.loads(path.read_text().splitlines()[0])["arm"] is None


def test_randomization():
    for seed in (3, 44, 512):
        rng = random.Random(seed)
        rows = [dict(task=i//4, agent="test", rapid=rng.randrange(2), offer=i%2) for i in range(8)]
        y = [r["rapid"] for r in rows]
        center = sum(y)/2
        observed = sum(y[1::2])
        possible = list(itertools.combinations(range(4), 2))
        cases = [sum(y[i] for i in l) + sum(y[i+4] for i in r) for l in possible for r in possible]
        expected = sum(abs(x-center) >= abs(observed-center) for x in cases)/len(cases)
        assert a.assess(rows) == expected
    rows = [dict(task="a", agent="s", offer=i%2, rapid=i%2, timeout=0, score=1) for i in range(12)]
    assert a.summarize(rows)["exact_p"] == 2/924
    assert a.summarize(rows)["difference"] == 1
    assert a.summarize([])["exact_p"] is None
