"""Build a focused review copy using an explicit file list and fixed archive metadata."""

import argparse
import hashlib
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = {
    "duration": "__init__.py analysis.py archive.py bounds.py curve.py extract.py reproduce.py test_duration.py records.json bounds.json curve.json tests.json external.json transport.json README.md bounds.md reproduction.md plan.md",
    "interference": "__init__.py analysis.py audit.py clocks.py reproduce.py test_interference.py order.json margins.json sensitivity.json results.json README.md proof.md plan.md reproduction.md",
    "behavior": "__init__.py analysis.py extract.py followup.py live.py reproduce.py sensitivity.py live.json source.json live_sources.json",
    "feedback": "__init__.py records.py sources.py parser.py",
    "causal": "__init__.py free.py",
    "grid/replication": "measures.csv post-reply.csv",
    "grid/confirm": "measures.csv activity.csv",
    "live": "measures.json",
    "external": "unconstrained.json",
}
VERIFY = '''"""Offline reproduction. Run with Python 3.12 or 3.13."""
import hashlib
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
if not __debug__ or sys.version_info < (3, 12):
    raise RuntimeError("Use Python 3.12 or newer with assertions enabled")
lines = (root / "SHA256SUMS").read_text().splitlines()
for line in lines:
    expected, name = line.split("  ", 1)
    src = (root / name).resolve()
    if not src.is_relative_to(root) or hashlib.sha256(src.read_bytes()).hexdigest() != expected:
        raise ValueError("Unexpected content in " + name)
print(f"Verified {len(lines)} files", flush=True)
for module in ("duration.reproduce", "interference.reproduce", "interference.audit"):
    subprocess.run([sys.executable, "-B", "-m", module], cwd=root, check=True)
'''


def collect():
    out = {
        folder + "/" + leaf: (ROOT / folder / leaf).read_bytes()
        for folder, names in FILES.items()
        for leaf in names.split()
    }
    out["README.md"] = (HERE / "review_notes.md.in").read_bytes()
    out["verify.py"] = VERIFY.encode()
    for k, data in out.items():
        if not k.endswith(".md"):
            continue

        def link(m, source=k):
            label, target = m.groups()
            if target.startswith("https://"):
                return m[0]
            dst = (
                (ROOT / source)
                .parent.joinpath(target.partition("#")[0])
                .resolve()
                .relative_to(ROOT)
            )
            return m[0] if str(dst) in out else label

        s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, data.decode())
        s = re.sub(r" in revision `[0-9a-f]{7,40}`", "", s)
        out[k] = s.encode()
    return out


def build(dest):
    files = collect()
    for name, raw in files.items():
        # Reject direct identifying metadata and accidental private paths.
        if re.search(
            rb"(?i)/users/|/home/|@gmail\.|git@|https?://github\.com/[^/]+/agent-grading-channels|[a-z0-9._%+-]+@[a-z0-9.]+\.[a-z]{2,}",
            raw,
        ):
            raise ValueError(name)
    files["SHA256SUMS"] = "".join(
        hashlib.sha256(raw).hexdigest() + "  " + k + "\n"
        for k, raw in sorted(files.items())
    ).encode()
    with zipfile.ZipFile(dest, "x") as z:
        for k, raw in sorted(files.items()):
            info = zipfile.ZipInfo(k, (2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None and z.namelist() == sorted(files)
    assert dest.stat().st_size < 100000000
    return hashlib.sha256(dest.read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    dest = parser.parse_args().output
    if dest.exists():
        raise FileExistsError(dest)
    print(build(dest))
