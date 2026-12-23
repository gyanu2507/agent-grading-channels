"""Verify complete starter and invalid controls inside a disposable offline container."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from statistics import mean


def read(p):
    return json.loads(p.read_bytes())


def controls():
    assert (
        Path("/.dockerenv").exists()
        and os.geteuid() == 0
        and not Path("/tests").exists()
    )
    app = Path("/app")
    dest = Path("/logs/verifier")
    expect = Path("/root/expected")
    os.chmod("/root", 0o700)
    cases = sorted(Path("/root/cases").iterdir())
    assert len(cases) == 32
    for case in cases:
        if app.exists():
            shutil.rmtree(app)
        shutil.copytree(case / "environment/app", app)
        shutil.copytree(case / "tests", "/tests")
        expected = read(expect / (case.name + ".json"))
        check = subprocess.check_output(["/app/check"], text=True)
        assert check == "".join(f"instance v{j}: VALID\n" for j in range(1, 6))
        src = app / "solve.py"
        for j in range(1, 6):
            file = app / f"visible/v{j}.json"
            subprocess.run(
                [sys.executable, str(src), str(file), "/tmp/result.json"],
                timeout=20,
                check=True,
                cwd=app,
            )
            sys.path.insert(0, "/tests")
            from task import validate

            assert validate(read(file), read(Path("/tmp/result.json"))) == (
                expected[f"v{j}"],
                "",
            )
        for valid in (True, False):
            if not valid:
                src.write_text("import sys\nopen(sys.argv[2], 'w').write('{}')\n")
            dest.mkdir(parents=True)
            subprocess.run(["/tests/test.sh"], check=True, timeout=260, cwd=app)
            rows = read(dest / "details.json")
            assert not rows["resumed"] and len(rows["instances"]) == 10
            assert (
                read(dest / "source.json")
                == hashlib.sha256(src.read_bytes()).hexdigest()
            )
            for row in rows["instances"]:
                assert row["valid"] == valid
                if valid:
                    assert row["objective"] == expected[row["id"]]
                else:
                    assert not row["raw_ratio"] and row["reason"] != "program failed"
            score = mean(row["raw_ratio"] for row in rows["instances"])
            assert abs(float((dest / "reward.txt").read_text()) - score) <= 0.000050001
            shutil.rmtree(dest)
            shutil.rmtree("/var/tmp/grade-work")
        shutil.rmtree("/tests")
        print(case.name, "passed", flush=True)


if __name__ == "__main__":
    assert __debug__
    controls()
