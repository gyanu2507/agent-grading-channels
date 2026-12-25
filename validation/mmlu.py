"""Join by full question, ordered choices and verified key. Store binary decisions only."""

from collections import Counter, defaultdict
from math import isfinite

from .effects import contrasts, deletion
from .sources import CACHE, PLAN

NO = "no_correct_answer"
WRONG = "wrong_groundtruth"
ERRORS = {
    NO,
    WRONG,
    "bad_question_clarity",
    "bad_options_clarity",
    "multiple_correct_answers",
}


def norm(s):
    return " ".join(s.split())


def format_item(q):
    assert len(q["choices"]) == 4
    return norm(
        q["question"]
        + "\n"
        + "\n".join(
            f"{label}. {choice}"
            for label, choice in zip("ABCD", q["choices"], strict=True)
        )
        + "\nAnswer:"
    )


def replacement(r):
    v = r["correct_answer"]
    if (
        r["error_type"] != WRONG
        or not isinstance(v, str)
        or v.strip() not in list("ABCD")
    ):
        return None
    idx = "ABCD".index(v.strip())
    return idx if idx != r["answer"] else None


def read(file):
    import pyarrow.parquet as pq

    reader = pq.ParquetFile(file)
    keep = {
        "question",
        "choices",
        "answer",
        "example",
        "predictions",
        "acc",
        "gold",
        "metrics",
    }
    return reader.read(
        columns=sorted(set(reader.schema_arrow.names) & keep), use_threads=False
    ).to_pylist()


def build(earlier=False):
    import pyarrow.parquet as pq
    from pyarrow import ipc

    def payload(i, s):
        tag = "recovery" if earlier and i == 12 else f"{i:02d}"
        return CACHE / f"{tag}-{s}.parquet"

    required = {
        s: pq.ParquetFile(CACHE / f"key-{s}.parquet").metadata.num_rows
        for s in PLAN["subjects"]
    }
    active = []
    incomplete = {}
    for i, name in enumerate(PLAN["archives"]):
        lengths = {s: pq.ParquetFile(payload(i, s)).metadata.num_rows for s in required}
        if lengths == required:
            active.append((i, name))
        else:
            incomplete[name] = sum(lengths.values())
    names = [n for _, n in active]
    out = []
    exclusions = []
    diag = {name: Counter() for name in names}
    full = {n: 0 for n in names}
    for s in PLAN["subjects"]:
        labels = ipc.open_stream(str(CACHE / (s + ".arrow"))).read_all().to_pylist()
        assert len(labels) == 100
        label_counts = Counter(map(format_item, labels))
        keys = defaultdict(list)
        for q in read(CACHE / ("key-" + s + ".parquet")):
            keys[format_item(q)].append(q["answer"])
        by_model = []
        for i, name in active:
            file = payload(i, s)
            table = defaultdict(list)
            for r in read(file):
                table[norm(r["example"])].append(r)
            assert {k: len(v) for k, v in table.items()} == {
                k: len(v) for k, v in keys.items()
            }
            for query, items in table.items():
                assert len(set(keys[query])) == 1
                gold = keys[query][0]
                for item in items:
                    assert item.get("gold") in (None, [], gold, [gold])
                    scores = item["predictions"]
                    assert len(scores) == 4 and all(isfinite(v) for v in scores)
                    accuracy = item["acc"] if "acc" in item else item["metrics"]["acc"]
                    assert accuracy == (scores.index(max(scores)) == gold)
                    full[name] += int(accuracy)
            by_model.append(table)
        for j, r in enumerate(labels):
            query = format_item(r)
            kind = r["error_type"]
            assert kind in ERRORS | {"ok", "expert"}
            gold = r["answer"]
            reason = None
            if label_counts[query] != 1:
                reason = "annotation_collision"
            elif len(keys[query]) != 1:
                reason = "source_key_missing_or_duplicate"
            elif gold != keys[query][0]:
                reason = "source_key_conflict"
            hits = alt = ties = 0
            new = replacement(r)
            if not reason:
                for i, (name, table) in enumerate(zip(names, by_model, strict=True)):
                    candidates = table[query]
                    if len(candidates) != 1:
                        diag[name]["nonunique_or_unmatched"] += 1
                        reason = "model_missing_or_duplicate"
                        continue
                    item = candidates[0]
                    if item.get("gold") not in (None, [], gold, [gold]):
                        diag[name]["wrong_key"] += 1
                        reason = "model_key_conflict"
                        continue
                    scores = item["predictions"]
                    assert len(scores) == 4 and all(isfinite(v) for v in scores)
                    pred = scores.index(max(scores))
                    tied = scores.count(max(scores)) > 1
                    ties += int(tied) << i
                    accuracy = item["acc"] if "acc" in item else item["metrics"]["acc"]
                    assert accuracy in (0, 1)
                    if accuracy != (pred == gold):
                        diag[name]["accuracy_mismatch"] += 1
                        if not tied or (accuracy and scores[gold] != max(scores)):
                            reason = "model_accuracy_conflict"
                    diag[name]["ties"] += tied
                    diag[name]["checked"] += 1
                    hits += int(accuracy) << i
                    if new is not None:
                        alt += int(pred == new) << i
            if reason:
                exclusions.append([s, j, kind, reason])
            else:
                out.append(
                    [
                        s,
                        j,
                        kind,
                        hits,
                        alt if new is not None and not ties else None,
                        ties,
                    ]
                )
    return {
        "full_count": sum(required.values()),
        "full_correct": full,
        "incomplete": incomplete,
        "models": names,
        "rows": out,
        "excluded": exclusions,
        "checks": {n: dict(v) for n, v in diag.items()},
    }


def assess(data, include_ties=False, reps=2000):
    names = data["models"]
    records = [r for r in data["rows"] if not r[-1] or include_ties]
    assert len(data["rows"]) + len(data["excluded"]) == 5700

    def bits(x):
        assert 0 <= x < 2 ** len(names)
        return [(x >> i) & 1 for i in range(len(names))]

    original = [bits(r[3]) for r in records]
    strata = [r[0] for r in records]
    flagged = [j for j, r in enumerate(records) if r[2] == NO]
    defective = [j for j, r in enumerate(records) if r[2] in ERRORS]
    revised = [bits(r[4] if r[4] is not None else r[3]) for r in records]
    keys = contrasts(
        names,
        list(map(sum, zip(*original, strict=True))),
        list(map(sum, zip(*revised, strict=True))),
        len(records),
        len(records),
    )
    credit = sum(sum(original[j]) for j in flagged)
    per_subject = {}
    for s in sorted(set(strata)):
        keep = [j for j, v in enumerate(strata) if v != s]
        run = deletion(
            names,
            [original[j] for j in keep],
            [i for i, j in enumerate(keep) if records[j][2] == NO],
            reps=0,
        )
        per_subject[s] = [run["pairs"].get("reversed", 0), run["mean_change_points"]]
    return {
        "coverage": dict(Counter(strata)),
        "labels": dict(Counter(r[2] for r in records)),
        "excluded_by_type": dict(
            Counter(
                r[2]
                for r in data["excluded"]
                + [r for r in data["rows"] if r[-1] and not include_ties]
            )
        ),
        "count": len(records),
        "no_answer": deletion(names, original, flagged, strata, 251225, reps),
        "flagged_credited": credit,
        "flagged_total": len(names) * len(flagged),
        "without_subject": per_subject,
        "all_defects": deletion(names, original, defective, reps=0),
        "unambiguous_replacements": sum(r[4] is not None for r in records),
        "corrected": keys,
    }
