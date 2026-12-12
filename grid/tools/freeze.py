"""Freeze report: SHA-256 of every frozen file, hidden data included, plus each task's gate results.

Usage: python3 tools/freeze.py YYYY-MM-DD   (writes reports/freeze-YYYY-MM-DD.md)
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ["tasks_src", "core", "templates", "tools/extract_measures.py", "tools/analyze.py",
          "tools/build_versions.py", "tools/check_tasks.py"]


def hashes(root, parts):
    result = {}
    for part in parts:
        path = root / part
        files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
        for file in files:
            key = file.relative_to(root).as_posix()
            if "__pycache__" in key or key.endswith(".pyc") or file.name == ".DS_Store":
                continue
            result[key] = hashlib.sha256(file.read_bytes()).hexdigest()
    return result


def changed(before, after):
    return sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))


def report(root, parts, date):
    lines = [f"# Grid freeze, {date}", "",
             "Every file below is frozen. Changing one needs a new freeze report and a note in DESIGN.md.",
             "Hidden instances and references are listed by hash only until the grid runs end.", "",
             "## Gates", "", "| Task | Result | Greedy | Reachable | Obvious | Bound ratio median | Above bound |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for path in sorted((root / "reports").glob("gates-*.json")):
        g = json.loads(path.read_text())
        result = "passed" if g.get("passed") else "failed: " + ", ".join(g.get("failed", []))
        lines.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            g["task"], result, *(round(g[k], 4) if isinstance(g.get(k), float) else g.get(k, "")
                                 for k in ("greedy", "reachable", "obvious_hidden_mean", "bound_ratio_median",
                                           "ref_above_bound"))))
    lines += ["", "## Files", "", "| File | SHA-256 |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in sorted(hashes(root, parts).items())]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    date = sys.argv[1]
    (ROOT / "reports" / f"freeze-{date}.md").write_text(report(ROOT, FROZEN, date))
