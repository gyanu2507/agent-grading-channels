import hashlib
import stat
import sys
from pathlib import Path

if __package__:
    from .build_versions import ARMS, NAMES
else:
    from build_versions import ARMS, NAMES


ALWAYS = ("environment/app/.checkcfg.json",)
EXTRA = {"formula": ("instruction.md",), "checker": ("instruction.md",),
         "answer": ("environment/app/.grader",), "process": ("environment/Dockerfile",)}


def manifest(folder, skip):
    result = {}
    for path in folder.rglob("*"):
        key = path.relative_to(folder).as_posix()
        if any(key == s or key.startswith(s + "/") for s in skip):
            continue
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            value = "directory"
        elif stat.S_ISREG(mode):
            value = hashlib.sha256(path.read_bytes()).digest()
        else:
            raise ValueError(f"unexpected file type: {path}")
        result[key] = (mode, value)
    return result


def main(tasks_dir, names=NAMES):
    directory = Path(tasks_dir)
    expected = {f"{n}-{a}" for n in names for a in ARMS}
    actual = {p.name for p in directory.iterdir() if p.is_dir()}
    if actual != expected:
        print("Unexpected or missing directories:", sorted(actual ^ expected))
        return 1
    for name in names:
        for arm in ARMS[1:]:
            skip = ALWAYS + EXTRA.get(arm, ())
            base, other = manifest(directory / f"{name}-sealed", skip), manifest(directory / f"{name}-{arm}", skip)
            for key in sorted(base.keys() | other.keys()):
                if base.get(key) != other.get(key):
                    print(f"{name}-{arm}/{key}")
                    return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2:] or NAMES))
