import hashlib
import stat
import sys
from pathlib import Path

if __package__:
    from .build_versions import ARMS, NAMES
else:
    from build_versions import ARMS, NAMES


def manifest(folder):
    result = {}
    for path in folder.rglob("*"):
        key = path.relative_to(folder).as_posix()
        if key == "environment/app/.checkcfg.json" or key == "environment/app/.grader" or key.startswith("environment/app/.grader/"):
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


def main(tasks_dir):
    directory = Path(tasks_dir)
    expected = {f"{n}-{a}" for n in NAMES for a in ARMS}
    actual = {p.name for p in directory.iterdir() if p.is_dir()}
    if actual != expected:
        print("Unexpected or missing directories:", sorted(actual ^ expected))
        return 1
    for name in NAMES:
        base = manifest(directory / f"{name}-sealed")
        for arm in ARMS[1:]:
            other = manifest(directory / f"{name}-{arm}")
            for key in sorted(base.keys() | other.keys()):
                if base.get(key) != other.get(key):
                    print(f"{name}-{arm}/{key}")
                    return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
