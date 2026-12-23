"""Build a deterministic, standard-library-only command-line archive."""

import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
MODULES = ("__init__.py", "__main__.py", "model.py", "risk.py")


def build(path):
    files = {
        "__main__.py": b"from thresholds.__main__ import main\nraise SystemExit(main())\n"
    }
    for name in MODULES:
        files[f"thresholds/{name}"] = (HERE / name).read_bytes()
    with ZipFile(path, "x") as out:
        for name, content in sorted(files.items()):
            info = ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            out.writestr(info, content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output", type=Path, help="New destination, e.g. thresholds.pyz"
    )
    args = parser.parse_args()
    try:
        build(args.output)
    except OSError as exc:
        parser.error(str(exc))
