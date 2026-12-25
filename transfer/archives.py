"""Score a model-free subset of the pinned strict evaluator on archived answers."""

import ast
import collections
import hashlib
import json
import logging
import re
import string
from collections import Counter
from itertools import combinations
from types import SimpleNamespace

from joint import native

from .sources import URLS, path

SKIP = {
    "ResponseLanguageChecker",
    "NumberOfSentences",
    "CapitalLettersEnglishChecker",
    "LowercaseLettersEnglishChecker",
    "CapitalWordFrequencyChecker",
}
COLS = {
    "Ayush-Singh": ("prompt", "model_response"),
    "chiyuanhsiao": ("prompt", "my_prediction_text"),
    "harpreetsahota": ("prompt", "generated_text"),
    "dvilasuero": ("instruction", "output"),
}


def strict(src):
    # Only use the classes selected by the hash-checked registry.
    def fail():
        raise ValueError("Pinned evaluator caught a checker exception")

    env = {
        "exit": fail,
        "collections": collections,
        "json": json,
        "logging": logging,
        "re": re,
        "string": string,
        "instructions_util": SimpleNamespace(
            count_words=lambda text: len(re.findall(r"\w+", text))
        ),
        "OutputExample": SimpleNamespace,
    }
    names = {}
    for node in ast.parse(src["instructions_registry.py"]).body:
        if not isinstance(node, ast.Assign):
            continue
        key = ast.unparse(node.targets[0])
        if isinstance(node.value, ast.Constant):
            env[key] = node.value.value
        if key == "INSTRUCTION_DICT":
            for k, v in zip(node.value.keys, node.value.values, strict=True):
                names[env[k.left.id] + k.right.value] = v.attr
    allowed = set(names.values()) - SKIP | {"Instruction"}
    tree = ast.parse(src["instructions.py"])
    tree.body = [
        s
        for s in tree.body
        if (isinstance(s, ast.ClassDef) and s.name in allowed)
        or (
            isinstance(s, ast.Assign)
            and ast.unparse(s.targets[0]).startswith("_")
            and ast.unparse(s.targets[0]) not in ("_LANGUAGES", "_InstructionArgsDtype")
        )
    ]
    exec(compile(tree, "instructions.py", "exec"), env)  # noqa: S102
    registry = {k: env[v] for k, v in names.items() if v in allowed}
    env["instructions_registry"] = SimpleNamespace(INSTRUCTION_DICT=registry)
    tree = ast.parse(src["evaluation_lib.py"])
    tree.body = [
        s
        for s in tree.body
        if isinstance(s, ast.FunctionDef)
        and s.name == "test_instruction_following_strict"
    ]
    exec(compile(tree, "evaluation_lib.py", "exec"), env)  # noqa: S102

    def run(r, text, letter=None):
        def choice(items):
            if letter is None or items != list(string.ascii_letters):
                raise ValueError("Unexpected random argument")
            return letter

        env["random"] = SimpleNamespace(choice=choice)
        return env["test_instruction_following_strict"](
            SimpleNamespace(**r), {r["prompt"]: text}
        ).follow_instruction_list

    return registry, run


def prefix_length(s, p):
    prefix = p.strip().lower()
    if not s.lower().startswith(prefix):
        return None
    if s[: len(prefix)].isascii():
        return len(prefix)
    for i in range(1, min(len(prefix), len(s)) + 1):
        if s[:i].lower() == prefix:
            return i
    raise ValueError("Unresolved prefix boundary")


def evaluate(run, row, text):
    ids = row["instruction_id_list"]
    q = ids.index(native.REPEAT)
    prefix = row["kwargs"][q]["prompt_to_repeat"]
    flags = run(row, text)
    s = text.strip()
    size = prefix_length(s, prefix)
    assert (size is not None) == flags[q] and not all(flags)
    body = s[size:].strip() if size else ""
    suffix = run(row, body)
    return [flags, bool(body) and all(x for i, x in enumerate(suffix) if i != q)]


def read_answers(url, rows):
    import duckdb

    owner = url.split("/")[4]
    prompt, answer = COLS[owner]
    results = duckdb.sql(
        f'SELECT "{prompt}","{answer}" FROM read_parquet(?)', params=[str(path(url))]
    ).fetchall()
    keys = {r["prompt"].rstrip(): r["key"] for r in rows}
    assert len(keys) == len(rows) == 541
    archive = {}
    seen = Counter()
    for p, a in results:
        if not isinstance(p, str) or p.rstrip() not in keys:
            seen["unmatched"] += 1
            continue
        k = keys[p.rstrip()]
        if k in archive:
            seen["duplicates"] += 1
        if not isinstance(a, str) or not a.strip():
            seen["empty"] += 1
        archive[k] = a
    return archive, {
        "owner": owner,
        "rows": len(results),
        "unique_matches": len(archive),
        **seen,
    }


def report(historical=False):
    src = native.sources()
    rows = list(map(json.loads, src["input_data.jsonl"].splitlines()))
    if historical:
        from .sources import historical_rows

        old = historical_rows()
        assert [r["key"] for r, t in zip(rows, old, strict=True) if t != r] == [2785]
        assert all(
            (r["kwargs"], r["instruction_id_list"])
            == (t["kwargs"], t["instruction_id_list"])
            for r, t in zip(rows, old, strict=True)
        )
        rows = old
    registry, run = strict(src)
    original = native.checker(src)
    sample = [r for r in rows if set(r["instruction_id_list"]) <= set(registry)]
    conflicts = sorted(
        int(i)
        for i in json.loads((native.HERE / "native.json").read_text())["ifeval"][
            "certificates"
        ]
    )
    flags = {}
    files = {}
    seen = {}
    for url in URLS:
        if url.split("/")[4] not in COLS:
            continue
        name = path(url).stem
        answers, entry = read_answers(url, rows)
        files[name] = entry
        if len(answers) != 541 or entry["rows"] != 541 or entry.get("empty"):
            entry["status"] = "excluded"
            continue
        h = hashlib.sha256(json.dumps(answers, sort_keys=True).encode()).hexdigest()
        entry["sha256"] = h
        if h in seen:
            entry.update(status="duplicate", first=seen[h])
            continue
        seen[h] = name
        entry["status"] = "included"
        passed = []
        changed = {}
        uncertain = []
        literal = False
        for r in sample:
            key = r["key"]
            ans = answers[key]
            if key == 1129:
                uncertain = [all(run(r, ans, c)) for c in string.ascii_lowercase]
                literal = run(r, ans, "a")[1] and ans.count("!") >= 6
                continue
            result = run(r, ans)
            if all(result):
                passed.append(key)
            if key in conflicts:
                assert original(r, ans) == result
                changed[str(key)] = evaluate(run, r, ans)
        assert len(changed) == 5
        flags[name] = {
            "literal_1129": literal,
            "letter_1129": uncertain,
            "passed": passed,
            "cases": changed,
        }
    return {
        "files": files,
        "outcomes": flags,
        "included_prompts": [r["key"] for r in sample],
        "excluded_prompts": [r["key"] for r in rows if r not in sample],
    }


def compare(counts):
    stats = Counter()
    leaders = []
    for x, y in combinations(counts.values(), 2):
        a = x[0] - y[0]
        b = x[1] - y[1]
        stats["pairs"] += 1
        if a * b < 0:
            stats["reversed"] += 1
        elif a == b == 0:
            stats["tied_both"] += 1
        elif a == 0:
            stats["split_tie"] += 1
        elif b == 0:
            stats["new_tie"] += 1
        else:
            stats["same"] += 1
    for i in [0, 1]:
        leaders.append(
            [k for k, x in counts.items() if x[i] == max(v[i] for v in counts.values())]
        )
    return {"tally": dict(stats), "leaders": leaders}


def analyze(data):
    files = data["files"]
    entries = data["outcomes"]
    assert len(files) == 41 and set(entries) == {
        k for k, r in files.items() if r["status"] == "included"
    }
    assert len(data["included_prompts"]) + len(data["excluded_prompts"]) == 541
    scores = {}
    keys = ["374", "1627", "3369", "3371", "3718"]
    for name, e in entries.items():
        assert not set(map(int, keys)).intersection(e["passed"])
        assert set(e["passed"]) <= set(data["included_prompts"])
        assert all(not all(v[0]) for v in e["cases"].values())
        base = len(e["passed"])
        scores[name] = [base, base + sum(v[1] for v in e["cases"].values())]

    def groups():
        return {
            s: compare({k: v for k, v in scores.items() if files[k]["owner"] == s})
            for s in sorted(COLS)
        }

    frontier = []
    for mask in range(32):
        active = [k for i, k in enumerate(keys) if (1 << i) & mask]
        counts = {
            s: [v[0], v[0] + sum(entries[s]["cases"][k][1] for k in active)]
            for s, v in scores.items()
        }
        frontier.append([active, compare(counts)])
    return {
        "n": len(scores),
        "prompts": len(data["included_prompts"]),
        "status": dict(Counter(r["status"] for r in files.values())),
        "totals": scores,
        "changes_by_key": {
            k: sum(e["cases"][k][1] for e in entries.values()) for k in keys
        },
        "all": compare(scores),
        "within": groups(),
        "repairs": frontier,
    }
