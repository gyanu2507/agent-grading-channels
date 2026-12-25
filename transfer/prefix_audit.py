"""Audit JSONL records with the strict IFEval repeat and comma predicates."""

import argparse
import json
from pathlib import Path

REPEAT = "combination:repeat_prompt"
COMMA = "punctuation:no_comma"
TITLE = "detectable_format:title"


def inspect(row):
    ids = row.get("instruction_id_list")
    args = row.get("kwargs")
    if not isinstance(ids, list) or not isinstance(args, list) or len(ids) != len(args):
        raise ValueError("Supply parallel instruction_id_list and kwargs arrays")
    result = {"key": row.get("key"), "status": "outside_scope"}
    if REPEAT not in ids or COMMA not in ids:
        return result
    if ids.count(REPEAT) != 1:
        return {**result, "status": "unresolved"}
    index = ids.index(REPEAT)
    kw = args[index]
    prefix = kw.get("prompt_to_repeat") if isinstance(kw, dict) else None
    if not isinstance(prefix, str) or not prefix.strip():
        raise ValueError("Missing repeat text")
    prefix = prefix.strip()
    if "," in prefix:
        return {
            **result,
            "status": "impossible",
            "core": [index, ids.index(COMMA)],
            "comma_offset": prefix.index(","),
        }
    if set(ids) <= {REPEAT, COMMA, TITLE}:
        return {**result, "status": "witness", "append": "\n<<x>>"}
    return {**result, "status": "unresolved"}


def scoped(prefix, response):
    """Require a literal prefix and test comma exclusion only on the answer."""
    if not prefix.strip():
        raise ValueError("Empty prefix")
    head = prefix.strip()
    s = response.strip()
    body = s[len(head) :].strip()
    return s.startswith(head) and bool(body) and "," not in body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--fail-on-conflict", action="store_true")
    args = parser.parse_args()
    conflict = False
    with args.input.open(encoding="utf-8") as f:
        for line in f:
            record = inspect(json.loads(line))
            conflict |= record["status"] == "impossible"
            print(json.dumps(record, ensure_ascii=False))
    return int(conflict and args.fail_on_conflict)


if __name__ == "__main__":
    raise SystemExit(main())
