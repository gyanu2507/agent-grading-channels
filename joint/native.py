"""Check necessary conditions on native prompts and literal assertions."""

import ast
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "grid/jobs/joint"
REPEAT = "combination:repeat_prompt"
BAN = "keywords:forbidden_words"
COUNT = "keywords:frequency"
COMMA = "punctuation:no_comma"
CLASSES = {
    "Instruction",
    "RepeatPromptThenAnswer",
    "KeywordFrequencyChecker",
    "TitleChecker",
    "CommaChecker",
    "KeywordChecker",
    "ForbiddenWords",
}


def sources(fetch=False):
    out = {}
    for name, (url, digest) in json.loads((HERE / "sources.json").read_text()).items():
        path = CACHE / name
        if fetch and not path.exists():
            raw = subprocess.check_output(
                ["curl", "-fsSL", "--retry", "2", "--max-time", "90", url]
            )
        else:
            raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(name)
        if not path.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        out[name] = raw.decode()
    return out


def checker(src):
    # Keep only the pinned classes used by the conflicts. No language detectors.
    env = {"re": re, "OutputExample": SimpleNamespace}

    def load(name, select):
        tree = ast.parse(src[name])
        tree.body = [node for node in tree.body if select(node)]
        exec(compile(tree, name, "exec"), env)  # noqa: S102

    load(
        "instructions.py",
        lambda node: (
            (isinstance(node, ast.ClassDef) and node.name in CLASSES)
            or (
                isinstance(node, ast.Assign)
                and ast.unparse(node.targets[0]) == "_COMPARISON_RELATION"
            )
        ),
    )
    registry = ast.parse(src["instructions_registry.py"])
    mapping = {}
    for node in registry.body:
        if isinstance(node, ast.Assign):
            key = ast.unparse(node.targets[0])
            if key == "INSTRUCTION_DICT":
                for k, v in zip(node.value.keys, node.value.values, strict=True):
                    if v.attr in CLASSES:
                        mapping[env[k.left.id] + k.right.value] = env[v.attr]
            elif isinstance(node.value, ast.Constant):
                env[key] = node.value.value
    env["instructions_registry"] = SimpleNamespace(INSTRUCTION_DICT=mapping)
    load(
        "evaluation_lib.py",
        lambda node: (
            isinstance(node, ast.FunctionDef)
            and node.name.startswith("test_instruction_following_")
        ),
    )

    def run(row, answer, loose=False):
        f = env["test_instruction_following_" + ("loose" if loose else "strict")]
        return f(
            SimpleNamespace(**row), {row["prompt"]: answer}
        ).follow_instruction_list

    return run


def conflict(prefix, kind, args):
    p = prefix.strip().lower()
    if not p.isascii():
        return None
    if kind == COMMA and "," in p:
        return [",", p.count(","), 0]
    if kind == BAN:
        for word in sorted(args["forbidden_words"]):
            if re.fullmatch("[a-z]+", word) and re.search(
                r"(?<=[^\w])" + word + r"(?=[^\w])", p
            ):
                return [word, 1, 0]
    if kind == COUNT and args["relation"] == "less than":
        w = args["keyword"].strip().lower()
        if re.fullmatch("[a-z]+", w) and p.count(w) >= args["frequency"] > 0:
            return [w, p.count(w), args["frequency"] - 1]
    return None


def unicode_check():
    # No expanded lowercase mapping can end in ASCII or start an ASCII prefix
    # except dotted capital I, whose second codepoint is a combining mark.
    for i in range(128, sys.maxunicode + 1):
        c = chr(i)
        s = c.lower()
        if s[0].isascii():
            assert (c, s) in [("K", "k"), ("İ", "i\u0307")]
            assert re.fullmatch(s[0], c, re.IGNORECASE)
        assert not any(t.isascii() for t in s[1:])


def audit(src):
    run = checker(src)
    rows = list(map(json.loads, src["input_data.jsonl"].splitlines()))
    archived = {
        r["prompt"]: r["response"]
        for r in map(json.loads, src["gpt.jsonl"].splitlines())
    }
    assert len(rows) == len({r["key"] for r in rows}) == len(archived) == 541
    unicode_check()
    found = {}
    pairs = Counter()
    repeated = 0
    for r in rows:
        ids = r["instruction_id_list"]
        if REPEAT not in ids:
            continue
        repeated += 1
        q = ids.index(REPEAT)
        p = r["kwargs"][q]["prompt_to_repeat"]
        for j, (kind, args) in enumerate(zip(ids, r["kwargs"], strict=True)):
            if kind not in (COMMA, BAN, COUNT):
                continue
            pairs[kind] += 1
            cert = conflict(p, kind, args)
            if cert is None:
                continue
            # A harmless suffix satisfies the non-repeat instructions alone.
            suffix = "<<Example>> farmer"
            witness = p + "\n" + suffix
            first = run(r, witness)
            second = run(r, suffix)
            assert [i for i, b in enumerate(first) if not b] == [j]
            assert [i for i, b in enumerate(second) if not b] == [q]
            assert all(run(r, witness, True))
            old = archived[r["prompt"]]
            strict = run(r, old)
            assert not (strict[q] and strict[j])

            def scoped(answer, p=p, r=r, q=q):
                text = answer.strip()
                if not text.isascii() and not text[: len(p)].isascii():
                    return None
                if not text.lower().startswith(p.lower()):
                    return False
                body = text[len(p) :].strip()
                return bool(body) and all(
                    b for i, b in enumerate(run(r, body)) if i != q
                )

            assert scoped(witness)
            assert str(r["key"]) not in found
            found[str(r["key"])] = {
                "ids": ids,
                "conflict": kind,
                "token_min_max": cert,
                "archived_strict": strict,
                "archived_loose": run(r, old, True),
                "archived_scoped": scoped(old),
                "witness_strict": first,
                "suffix_strict": second,
            }
    return {
        "n": len(rows),
        "repeats": repeated,
        "pairs": dict(pairs),
        "instructions": sum(len(r["kwargs"]) for r in rows),
        "certificates": found,
    }


def literal(s):
    try:
        node = ast.parse(s).body
        if len(node) != 1 or not isinstance(node[0], ast.Assert):
            return None
        test = node[0].test
        if (
            not isinstance(test, ast.Compare)
            or len(test.ops) != 1
            or not isinstance(test.ops[0], ast.Eq)
        ):
            return None
        call = test.left
        if (
            not isinstance(call, ast.Call)
            or not isinstance(call.func, ast.Name)
            or call.keywords
        ):
            return None
        for arg in call.args:
            ast.literal_eval(arg)
        return ast.dump(call), ast.literal_eval(test.comparators[0])
    except (SyntaxError, ValueError, TypeError):
        return None


def mbpp(src):
    rows = list(map(json.loads, src.splitlines()))
    tested = eligible = multi = duplicates = 0
    conflicts = []
    for r in rows:
        calls = {}
        n = 0
        for s in r["test_list"]:
            tested += 1
            v = literal(s)
            if v is None:
                continue
            eligible += 1
            n += 1
            key, y = v
            if key in calls:
                duplicates += 1
                if calls[key] != y:
                    conflicts.append(r["task_id"])
            calls[key] = y
        multi += n >= 2
    return {
        "tasks": len(rows),
        "tests": tested,
        "eligible": eligible,
        "two_or_more": multi,
        "duplicates": duplicates,
        "conflict_ids": conflicts,
    }


def main(fetch=False):
    src = sources(fetch)
    return {"ifeval": audit(src), "mbpp": mbpp(src["mbpp.jsonl"])}


if __name__ == "__main__":
    print(json.dumps(main("--fetch" in sys.argv), indent=2, sort_keys=True))
