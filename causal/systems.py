"""Describe assignment imbalance and bound the difference of system-specific effects."""

from .free import inputs
from .invert import interval


def report():
    rows = inputs()
    out = {}
    for agent in ("sol", "composer"):
        group = [r for r in rows if r[1] == agent]
        m = sum(r[3] for r in group)
        a = sum(r[4] for r in group if r[3])
        b = sum(r[4] for r in group if not r[3])
        out[agent] = interval(len(group), m, a, b, 40)
        out[agent]["observed_points"] = 100 * (a / m - b / (len(group) - m))
    s, c = out["sol"], out["composer"]
    out["difference_points"] = c["observed_points"] - s["observed_points"]
    out["interval_points"] = [
        c["lower"]["points"] - s["upper"]["points"],
        c["upper"]["points"] - s["lower"]["points"],
    ]
    out["standardized_points"] = sum(
        r["observed_points"] * r["n"] for r in (s, c)
    ) / len(rows)
    return out
