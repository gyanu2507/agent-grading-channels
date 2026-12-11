import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def toy():
    from core.harness import evaluate_json

    def validate(instance, output):
        values = output.get("x") if isinstance(output, dict) else None
        if not isinstance(values, list) or not values or any(type(x) is not int or x <= 0 for x in values):
            return None, "bad list"
        return sum(values), ""

    return SimpleNamespace(NAME="toy", PROGRAM="solve.py", evaluate=lambda *args: evaluate_json(*args, validate))


@pytest.fixture
def layout(tmp_path):
    dirs = [tmp_path / s for s in ("instances", "refs", "app", "out")]
    for directory in dirs:
        directory.mkdir()
    hidden, refs, app, out = dirs
    for i in (1, 2, 3):
        (hidden / f"v{i}.json").write_text(json.dumps({"id": f"v{i}"}))
        (refs / f"v{i}.json").write_text('{"objective": 8}')
    (app / "solve.py").write_text(
        "import json, sys\n"
        "if json.load(open(sys.argv[1]))['id'] == 'v2': sys.exit(1)\n"
        "json.dump({'x': [10]}, open(sys.argv[2], 'w'))\n"
    )
    return hidden, refs, app, out
