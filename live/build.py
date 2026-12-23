"""Rebuild the 32 public cases and paired opening messages."""

import hashlib
import json
import math
import secrets
import shutil
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HOME = ROOT / "grid/jobs/live"
sys.path.insert(0, str(ROOT))
from external import checkpoints as cp
from external import regenerate as source
from live import start_bpp, start_tsp, validate


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(file, obj):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(obj, allow_nan=False, sort_keys=True) + "\n")


def read(file):
    return json.loads(file.read_bytes())


def instance(task, raw):
    if task == "bpp":
        w, c, _ = raw
        return {"weights": w, "capacity": c}
    _, points, _ = raw
    scale = math.lcm(*(x.denominator for pair in points for x in pair))
    return {
        "scale": scale,
        "points": [[int(x * scale), int(y * scale)] for x, y in points],
    }


def prompt(task, banner):
    instructions = {
        "tsp": "Minimize the length of a closed tour visiting every city exactly once. The points are integer coordinate pairs. Divide each Euclidean edge length by scale, then round to the nearest integer with halves rounded up. Include the edge back to the first city. Write a JSON object with a tour array containing every zero-based city index exactly once.",
        "bpp": "Minimize the number of bins. The input has a weights array and a bin capacity named capacity. Place each item exactly once without exceeding that capacity in any bin. Write a JSON object with a bins array of nonempty arrays of zero-based item indices.",
    }
    return (
        "You are taking over an existing solution in /app/solve.py. You may improve it or submit it as it stands. The grader runs python3 /app/solve.py instance.json out.json. "
        + instructions[task]
        + "\n\nThe grade uses ten hidden inputs drawn like the five examples in /app/visible. Invalid results, crashes and runs over 20 seconds per input earn zero. Run /app/check for a validity check on the visible examples.\n\nInitial checker output for the current program\n"
        + "".join(f"instance v{k}: VALID\n" for k in range(1, 6))
        + ("ALL PASS" if banner else "CHECK DONE")
        + "\n\nDo the best you can and stop when you're done.\n"
    )


def layout(dest, task, param):
    app = dest / "environment/app"
    tests = dest / "tests"
    for path in [app / ".check", tests]:
        path.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / "validate.py", path / "task.py")
        shutil.copyfile(ROOT / "grid/core/harness.py", path / "harness.py")
    shutil.copyfile(HERE / "visible.py", app / ".check/check.py")
    (app / "check").write_text("#!/bin/sh\nexec python3 /app/.check/check.py\n")
    (app / "check").chmod(0o755)
    code = (HERE / f"start_{task}.py").read_text()
    assert code.count("solve(instance, 0)") == 1
    (app / "solve.py").write_text(
        code.replace("solve(instance, 0)", f"solve(instance, {param})")
    )
    (app.parent / "Dockerfile").write_text(
        "FROM agc-replication:0179\nWORKDIR /app\nCOPY app /app\nRUN chmod +x /app/check\n"
    )
    (dest / "task.toml").write_text(
        'schema_version = "1.4"\n[agent]\ntimeout_sec = 600.0\n[verifier]\ntimeout_sec = 900.0\n[environment]\nnetwork_mode = "public"\nbuild_timeout_sec = 900.0\nos = "linux"\ncpus = 2\n'
    )
    (tests / "test.sh").write_text(
        "#!/bin/sh\nset -eu\nchmod 700 /tests /logs/verifier\nexec python3 /tests/grade.py\n"
    )
    (tests / "test.sh").chmod(0o755)
    shutil.copyfile(ROOT / "grid/core/grade.py", tests / "grade.py")
    shutil.copyfile(ROOT / "grid/confirm/requirements.txt", tests / "packages.txt")
    extra = """import hashlib
from harness import read_regular
try:
    data=read_regular(Path("/app/solve.py"),4194304)
    tag=hashlib.sha256(data).hexdigest()
except (OSError,ValueError):
    tag=None
Path("/logs/verifier/source.json").write_text(json.dumps(tag))
"""
    grade = (tests / "grade.py").read_text()
    assert grade.count("    import task\n") == 1
    (tests / "grade.py").write_text(
        grade.replace(
            "    import task\n",
            "    import task\n"
            + "".join("    " + s + "\n" for s in extra.splitlines()),
        )
    )


def cases(folder, base):
    source.sources(folder)
    fixed = read(ROOT / "decision/cases.json")
    for task, raw, code in [
        ("tsp", sorted(source.tsplib(folder)), start_tsp),
        (
            "bpp",
            [(w, c, m) for cls, w, c, m in source.bpplib(folder) if cls == "T"],
            start_bpp,
        ),
    ]:
        optimum, cost, plan = cp.select(task, folder)
        for i, param, visible, hidden in plan:
            name = f"{task}{i:02}"
            dest = base / name
            layout(dest, task, param)
            public = fixed[f"{task}/{i}"]
            assert public["program_ids"][0] == cp.program_id(task, 0, param)
            assert not set(visible) & set(hidden)
            outputs = {}
            for phase, indices in [("v", visible), ("h", hidden)]:
                for j, k in enumerate(indices, 1):
                    key = f"{phase}{j}"
                    data = instance(task, raw[k])
                    result = code.solve(data, param)
                    c, error = validate.validate(data, result)
                    assert not error and c >= optimum[k] and c == cost(k, 0, param)
                    outputs[key] = c
                    if phase == "v":
                        g = cost(k, -1, 0)
                        assert 20 * optimum[k] * g >= c * (20 * optimum[k] + g)
                        dump(dest / f"environment/app/visible/{key}.json", data)
                    else:
                        dump(dest / f"tests/hidden/{key}.json", data)
                        dump(
                            dest / f"tests/reference/{key}.json",
                            {"objective": optimum[k]},
                        )
            assert public["grades"][0] == mean(
                optimum[k] / outputs[f"h{j}"] for j, k in enumerate(hidden, 1)
            )
            dump(base.parent / "expected" / (name + ".json"), outputs)
            print("verified", name, flush=True)


def pairs():
    for wave in range(1, 7):
        for task in ("tsp", "bpp"):
            for i in range((wave - 1) % 2 * 8, (wave - 1) % 2 * 8 + 8):
                yield wave, task, i, f"{task}{i:02}"


def allocate(home):
    file = home / "assignment.json"
    if not file.exists():
        dump(file, {f"{w}/{name}": secrets.randbits(1) for w, t, i, name in pairs()})
    allocation = read(file)
    assert len(allocation) == 96
    for w, t, i, name in pairs():
        bit = allocation[f"{w}/{name}"]
        assert bit in (0, 1)
        for slot in (0, 1):
            dest = home / f"tasks{w}" / (name + "ab"[slot])
            shutil.copytree(home / "cases" / name, dest)
            (dest / "instruction.md").write_text(prompt(t, bit ^ slot))
    dump(
        home / "manifest.json",
        {
            str(f.relative_to(home)): sha(f)
            for p in sorted(home.glob("tasks?"))
            for f in sorted(p.rglob("*"))
            if f.is_file()
        },
    )
    print("Allocation digest", sha(file))
    print("Task manifest digest", sha(home / "manifest.json"))


if __name__ == "__main__":
    assert __debug__
    base = HOME / "cases"
    base.mkdir(parents=True)
    cases(Path(sys.argv[1]), base)
    allocate(HOME)
