"""Test a case-invariant comma conflict under Google's repeat semantics."""

import json
from collections import Counter

from joint.native import BAN, COMMA, COUNT, REPEAT, conflict

from .sources import CACHE, HERE, URLS, path


def translations(fetch=False):
    from .euro import checks

    replay = checks(fetch)
    import duckdb

    files = {}
    for url in URLS:
        if "danish-foundation-models" not in url:
            continue
        p = path(url)
        code = url.split("/")[-2]
        rows = duckdb.sql(
            "SELECT key,instruction_id_list,kwargs FROM read_parquet(?)",
            params=[str(p)],
        ).fetchall()
        keys = []
        examples = []
        paired_keys = []
        pairs = 0
        missing = 0
        for key, ids, args in rows:
            if not ids:
                missing += 1
                continue
            if not (REPEAT in ids and COMMA in ids):
                continue
            pairs += 1
            if not args or len(args) != len(ids) or not args[ids.index(REPEAT)]:
                missing += 1
                continue
            prefix = args[ids.index(REPEAT)].get("prompt_to_repeat")
            if not prefix:
                missing += 1
                continue
            paired_keys.append(key)
            examples.append((key, ids, args, prefix))
            if "," in prefix:
                keys.append(key)
        instruction_count, removed, extra = replay(code, examples)
        files[code] = {
            "paired_keys": sorted(paired_keys),
            "constraints": instruction_count,
            "comma_removed_pass": removed,
            "extra_mark_pass_only_revised": extra,
            "n": len(rows),
            "unique": len({r[0] for r in rows}),
            "pairs": pairs,
            "missing": missing,
            "conflicts": sorted(keys),
        }
    raw = duckdb.sql(
        """SELECT count(*), count(DISTINCT filename)
       FROM read_parquet(?,filename=true,union_by_name=true)
       WHERE list_contains(instruction_id_list,'punctuation:no_comma')
       AND list_contains(instruction_id_list,'combination:repeat_prompt')
       AND contains(kwargs[list_position(instruction_id_list,'combination:repeat_prompt')].prompt_to_repeat,',')""",
        params=[[str(path(u)) for u in URLS if "danish-foundation-models" in u]],
    ).fetchall()[0]
    summary = totals(files)
    assert tuple(raw) == (summary["conflicts"], summary["affected"])
    return files


def totals(files):
    sizes = Counter(k for r in files.values() for k in r["conflicts"])
    return {
        "files": len(files),
        "affected": sum(bool(r["conflicts"]) for r in files.values()),
        "rows": sum(r["n"] for r in files.values()),
        "pairs": sum(r["pairs"] for r in files.values()),
        "missing": sum(r["missing"] for r in files.values()),
        "conflicts": sum(sizes.values()),
        "keys": {str(k): v for k, v in sorted(sizes.items())},
    }


def prior():
    groups = {}
    for f in ["ifeval_original", "ifeval_original_fix", "ifeval_pp_verified"]:
        rows = list(map(json.loads, (CACHE / (f + ".jsonl")).read_text().splitlines()))
        hits = []
        eligible = 0
        skipped = 0
        for r in rows:
            ids = r["instruction_id_list"]
            if REPEAT not in ids:
                continue
            p = r["kwargs"][ids.index(REPEAT)]["prompt_to_repeat"]
            for kind, kw in zip(ids, r["kwargs"], strict=True):
                if kind not in [BAN, COMMA, COUNT]:
                    continue
                eligible += 1
                if kind == COMMA:
                    cert = "," in p
                elif p.lower().isascii():
                    cert = bool(conflict(p, kind, kw))
                else:
                    skipped += 1
                    continue
                if cert:
                    hits.append(str(r["key"]))
        groups[f] = {
            "rows": len(rows),
            "pairs": eligible,
            "nonascii_skipped": skipped,
            "conflicts": hits,
        }
    return groups


if __name__ == "__main__":
    files = translations()
    print(totals(files))
    sources = prior()
    print(str(sources)[:700])
    (HERE / "translated.json").write_text(
        json.dumps(
            {"files": files, "prior": sources}, sort_keys=True, separators=(",", ":")
        )
        + "\n"
    )
