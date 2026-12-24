"""Audit TSPLIB side constraints and replay the rule on ordinary closed tours."""

import argparse
import gzip
import hashlib
import json
import re
import sys
import tarfile
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from external import regenerate as source
from external.checkpoints import choose, routing, split
from external.sensitivity import status
from external.summarize import panels, summarize


def sections(raw):
    return re.findall(r"(?m)^\s*([A-Z_]+_SECTION)\s*$", raw)


def check(folder):
    for f in ("tsp.tar.gz", "best.html"):
        assert (
            hashlib.sha256((folder / f).read_bytes()).hexdigest()
            == source.SOURCES[f][1]
        )
    raw = sorted(source.tsplib(folder))
    names = {n for n, _, _ in raw}
    assert len(names) == len(raw) == 49
    constrained = set()
    with tarfile.open(folder / "tsp.tar.gz") as archive:
        for f in archive:
            n = Path(f.name).name.removesuffix(".tsp.gz")
            if n not in names or not f.name.endswith(".tsp.gz"):
                continue
            text = gzip.decompress(archive.extractfile(f).read()).decode("latin1")
            if sections(text) != ["NODE_COORD_SECTION"]:
                assert sections(text) == ["FIXED_EDGES_SECTION", "NODE_COORD_SECTION"]
                assert text.split("FIXED_EDGES_SECTION")[1].split("NODE_COORD_SECTION")[
                    0
                ].split() == ["1", "214", "-1"]
                constrained.add(n)
    assert constrained == {"linhp318"}
    v, h = split("tsp", 49)
    plans = list(choose("tsp", {j: v for j in range(4)}, h))
    coords = defaultdict(list)
    counts = Counter()
    robust = Counter()
    for i, (name, points, m) in enumerate(raw):
        coords[tuple(sorted(points))].append(name)
        incident = [0] * len(points)
        d = source.matrix(points, incident)
        route = source.nearest(d)
        alt = source.improve(route, d)
        g = source.tour_cost(route, points, d)
        b = source.tour_cost(alt, points, d)
        if name in constrained:
            assert all(213 not in (z[1], z[-1]) for z in (route, alt))
            continue
        assert m <= b <= g
        source.verify_rounding(folder, name, points, m, d, incident, g, b)
        counts[source.band(m, g), source.band(m, b)] += 1
        robust[status(m, b)] += 1
    duplicates = [members for members in coords.values() if len(members) > 1]
    assert duplicates == [["lin318", "linhp318"]]
    alias = next(j for j, x in enumerate(raw) if x[0] == "linhp318")
    valid = next(j for j, x in enumerate(raw) if x[0] == "lin318")
    assert alias in v and valid in h and raw[alias][1] == raw[valid][1]
    affected = {"visible": [], "hidden": []}
    for i, parameter, a, b in plans:
        if alias in a:
            affected["visible"].append(f"tsp{i:02}")
            _, points, m = raw[valid]
            d = source.matrix(points)
            g = source.tour_cost(source.nearest(d), points, d)
            c = source.tour_cost(routing(d, 0, parameter), points, d)
            assert 20 * m * g >= c * (20 * m + g)
        if valid in b:
            affected["hidden"].append(f"tsp{i:02}")
    assert set(affected["visible"]).isdisjoint(affected["hidden"])
    report = summarize(counts)
    report.update(
        excluded=sorted(constrained),
        duplicate_coordinates=duplicates,
        affected_cases=affected,
        alternative_reference=robust,
        always_blocked_share=panels(report["inputs"], robust["always_blocked"], 5)
        / comb(report["inputs"], 5),
    )
    return report


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    print(json.dumps(check(parser.parse_args().cache), indent=2, sort_keys=True))
