"""Check native score thresholds in a pinned local MLE-bench checkout."""

import ast
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Optional

REVISION = "3f3a50b15ed3a7362562dd3153bae373dde8f4d5"
DIGEST = "520224e19a6dcd88868c7dbad6e3820ff65c97b857587fa323d1801ded74e1be"
TIERS = ("gold", "silver", "bronze")
FLAGS = tuple(f"{k}_medal" for k in TIERS)
THRESHOLDS = tuple(f"{k}_threshold" for k in (*TIERS, "median"))


def sources(root):
    split = root / "experiments/splits/split75.txt"
    keys = split.read_text().splitlines()
    if len(keys) != 75 or len(set(keys)) != 75 or any(Path(k).name != k for k in keys):
        raise ValueError("Expected the canonical split")
    boards = {k: root / "mlebench/competitions" / k / "leaderboard.csv" for k in keys}
    files = sorted((root / "runs").glob("*/*grading_report*.json"))
    digest = hashlib.sha256()
    for file in sorted(
        [
            split,
            *(
                root / "mlebench" / f"{n}.py"
                for n in ("grade_helpers", "grade", "data")
            ),
            *boards.values(),
            *files,
        ]
    ):
        digest.update(
            file.relative_to(root).as_posix().encode()
            + b"\0"
            + hashlib.sha256(file.read_bytes()).digest()
        )
    if digest.hexdigest() != DIGEST:
        raise ValueError(f"Source files differ from {REVISION}")
    return boards, files


def native(root, pd):
    # Load only the three upstream methods. No competition dependencies are needed.
    code = (root / "mlebench/grade_helpers.py").read_bytes()
    if (
        hashlib.sha256(code).hexdigest()
        != "7d55512a893699b2e17041f3cd3bd0c2aba955c73f50872b3c69238546b87005"
    ):
        raise ValueError("Unexpected grading code")
    cls = next(
        n
        for n in ast.parse(code).body
        if isinstance(n, ast.ClassDef) and n.name == "Grader"
    )
    cls.body = [
        n
        for n in cls.body
        if isinstance(n, ast.FunctionDef)
        and n.name in ("__call__", "is_lower_better", "rank_score")
    ]
    env = {"pd": pd, "Any": Any, "Optional": Optional}
    program = compile(ast.Module([cls], type_ignores=[]), "grade_helpers.py", "exec")
    exec(program, env)  # noqa: S102 - three methods from the reviewed, hash-pinned file
    grader = env["Grader"]()
    grader.grade_fn = lambda score, unused: score
    return grader


def mark(score, cutoff, lower, strict=False):
    if score is None or not math.isfinite(score):
        return False
    if score == cutoff:
        return not strict
    return (score < cutoff) if lower else (score > cutoff)


def medal(row):
    return any(row[f] for f in FLAGS)


def color_intervals(gold, silver, bronze, lower):
    if lower:
        assert gold <= silver <= bronze
    else:
        assert gold >= silver >= bronze
    return gold == silver, silver == bronze


def report(root):
    import pandas as pd

    paths, files = sources(root)
    grader = native(root, pd)
    boards = {k: pd.read_csv(p) for k, p in paths.items()}
    if (
        hashlib.sha256(
            (
                root / "mlebench/competitions/aerial-cactus-identification/grade.py"
            ).read_bytes()
        ).hexdigest()
        != "6917b9bc9f753c0b403187eccff1074e8b5405b7ff457571c67a9eb6a3dc7fa1"
    ):
        raise ValueError("Unexpected reference metric")
    cutoffs = {}
    empty_silver = []
    empty_bronze = []
    directions = {}
    tables = Counter()
    for name, board in boards.items():
        scores = board["score"]
        assert scores.is_monotonic_increasing or scores.is_monotonic_decreasing
        assert not scores.isna().any() and scores.iloc[0] != scores.iloc[-1]
        lower = grader.is_lower_better(board)
        directions[name] = lower
        levels = grader.rank_score(None, board)
        cutoffs[name] = levels
        silver, bronze = color_intervals(*(levels[k] for k in THRESHOLDS[:3]), lower)
        if silver:
            empty_silver.append(name)
        if bronze:
            empty_bronze.append(name)
        tables["competitions"] += 1
        tables["historical_entries"] += len(board)
        tables["minimize"] += int(lower)
        tables["gold_equals_silver"] += int(
            levels["gold_threshold"] == levels["silver_threshold"]
        )
        tables["silver_equals_bronze"] += int(
            levels["silver_threshold"] == levels["bronze_threshold"]
        )
        tables["bronze_equals_best"] += int(
            levels["bronze_threshold"] == scores.iloc[0]
        )
        tables["gold_equals_best"] += int(levels["gold_threshold"] == scores.iloc[0])
        for j, tier in enumerate(TIERS):
            boundary = levels[tier + "_threshold"]
            assert any(grader.rank_score(boundary, board)[k] for k in FLAGS[: j + 1])
            rounded = grader(boundary, None)
            tables[f"{tier}_rounding_drops_below_tier"] += int(
                not any(grader.rank_score(rounded, board)[k] for k in FLAGS[: j + 1])
            )
            tables[f"{tier}_best_rounded_below_tier"] += int(
                not any(
                    grader.rank_score(grader(float(scores.iloc[0]), None), board)[k]
                    for k in FLAGS[: j + 1]
                )
            )
    cactus = cutoffs["aerial-cactus-identification"]
    assert all(cactus[k] == 1 for k in THRESHOLDS[:3])
    assert not directions["aerial-cactus-identification"]
    ties = Counter()
    above_median = Counter()
    changed_pairs = set()
    rows = []
    archive = Counter()
    for file in files:
        group = json.loads(file.read_text())["competition_reports"]
        for r in group:
            name = r["competition_id"]
            score = r["score"]
            if name not in boards:
                raise ValueError("Unexpected report outside split")
            archive["records"] += 1
            archive["missing_submission_flag"] += int(not r["submission_exists"])
            archive["invalid_flag"] += int(not r["valid_submission"])
            archive["valid_flag_without_file"] += int(
                r["valid_submission"] and not r["submission_exists"]
            )
            archive["valid_flag_missing_score"] += int(
                r["valid_submission"] and score is None
            )
            archive["null_score"] += int(score is None)
            archive["nonfinite_score"] += int(
                score is not None and not math.isfinite(score)
            )
            archive["absent_threshold"] += int(any(r[k] is None for k in THRESHOLDS))
            finite = score is not None and math.isfinite(score)
            if not finite:
                archive["any_medal_without_finite_score"] += int(r["any_medal"])
                continue
            assert r["valid_submission"]
            board = boards[name]
            current = grader.rank_score(score, board)
            flags = medal(current)
            lower = directions[name]
            boundary = current["bronze_threshold"]
            assert flags == mark(score, boundary, lower)
            old = r["any_medal"]
            if score == boundary:
                ties[name] += 1
            if current["above_median"] != r["above_median"]:
                above_median[name] += 1
                changed_pairs.add((name, score))
                archive["changed_at_equal_medians"] += int(
                    score == current["median_threshold"] == r["median_threshold"]
                )
                archive["changed_from_true"] += int(r["above_median"])
                archive["changed_same_direction"] += int(
                    lower == r.get("is_lower_better")
                )
            archive["finite"] += 1
            archive["any_medal_stored"] += int(old)
            archive["any_medal_changed"] += int(flags != old)
            archive["color_changed"] += int(any(current[k] != r[k] for k in FLAGS))
            archive["above_median_changed"] += int(
                current["above_median"] != r["above_median"]
            )
            archive["different_threshold"] += int(
                all(r[k] is not None for k in THRESHOLDS)
                and any(current[k] != r[k] for k in THRESHOLDS)
            )
            archive["absent_direction"] += int(r.get("is_lower_better") is None)
            archive["different_direction"] += int(
                r.get("is_lower_better") is not None and lower != r["is_lower_better"]
            )
            rows.append((name, score))

    def describe(pairs):
        counter = Counter()
        at_boundary = set()
        for name, score in pairs:
            cutoff = cutoffs[name]["bronze_threshold"]
            lower = directions[name]
            inclusive = mark(score, cutoff, lower)
            strict = mark(score, cutoff, lower, True)
            new = mark(grader(score, None), cutoff, lower)
            counter["finite"] += 1
            counter["inclusive"] += int(inclusive)
            counter["strict"] += int(strict)
            counter["equal_cutoff"] += int(score == cutoff)
            counter["rounding_added"] += int(new and not inclusive)
            counter["rounding_removed"] += int(inclusive and not new)
            if inclusive != strict:
                at_boundary.add(name)
        counter["competitions_with_tie"] = len(at_boundary)
        return dict(counter)

    return {
        "tables": dict(tables),
        "empty_silver": sorted(empty_silver),
        "empty_bronze": sorted(empty_bronze),
        "ties_by_competition": dict(ties),
        "above_median_changed_by_competition": dict(above_median),
        "above_median_changed_unique_pairs": len(changed_pairs),
        "report_files": len(files),
        "archive": dict(archive),
        "record_sensitivity": describe(rows),
        "unique_pair_sensitivity": describe(set(rows)),
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    print(json.dumps(report(Path(sys.argv[1])), sort_keys=True, indent=2))
