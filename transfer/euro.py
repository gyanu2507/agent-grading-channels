"""Replay the pinned EuroEval predicates and instruction-level aggregation."""

import ast
import collections.abc as c
import json
import re
import subprocess
import typing as t
from functools import wraps
from types import SimpleNamespace

from joint import native

from .sources import CACHE, HERE, digest

BASE = "https://raw.githubusercontent.com/EuroEval/EuroEval/8f2e7496cfe6a8897c0b2df284f619bf1192894d/src/euroeval/metrics/ifeval/"


def checks(fetch=False):
    env = {
        "re": re,
        "c": c,
        "t": t,
        "wraps": wraps,
        "ALL_CONSTRAINTS": {},
        "InvalidBenchmark": ValueError,
        "Constraint": object,
    }
    trees = {}
    for f, h in json.loads((HERE / "euro.json").read_text()).items():
        p = CACHE.parent / f
        if fetch and not p.exists():
            p.write_bytes(
                subprocess.check_output(["curl", "-fsSL", "--max-time", "60", BASE + f])
            )
        if digest(p) != h:
            raise ValueError(f)
        trees[f] = ast.parse(p.read_text())
    funcs = trees["constraints.py"]
    funcs.body = [
        x
        for x in funcs.body
        if isinstance(x, ast.FunctionDef)
        and x.name
        in ("register", "check_repeat_prompt", "check_no_comma", "check_title")
    ]
    exec(compile(funcs, "constraints.py", "exec"), env)  # noqa: S102
    tree = trees["metric.py"]
    tree.body = [
        s
        for x in tree.body
        if isinstance(x, ast.ClassDef) and x.name == "IFEvalInstructionAccuracy"
        for s in x.body
        if isinstance(s, ast.FunctionDef) and s.name == "__call__"
    ]
    assert len(tree.body) == 1
    exec(compile(tree, "metric.py", "exec"), env)  # noqa: S102
    from .archives import strict
    from .prefix_audit import inspect, scoped
    from .sources import revised

    google = native.checker(native.sources())
    _, flexible = strict(revised(fetch))

    def replay(code, examples):
        cfg = SimpleNamespace(main_language=SimpleNamespace(code=code))
        metric = SimpleNamespace(word_count_mode="multilingual", downloaded_nltk=True)
        references = []
        inputs = []
        approved = 0
        count = 0
        comma_removed = 0
        punctuation_added = 0
        for key, ids, kwargs, prefix in examples:
            assert set(ids) <= set(env["ALL_CONSTRAINTS"])
            args = [{k: v for k, v in kw.items() if v is not None} for kw in kwargs]
            ref = {"instruction_id_list": ids, "kwargs": args, "prompt": ""}
            witness = prefix + "\n<<x>>"
            classification = inspect(ref)
            assert classification["status"] == (
                "impossible" if "," in prefix else "witness"
            )
            assert scoped(prefix, witness)
            assert not scoped(prefix, prefix + "\n<<x>>,")
            assert not scoped(prefix, "!" + witness)
            flags = google(ref, witness)
            assert flags == [
                not (kind == native.COMMA and "," in prefix) for kind in ids
            ]
            assert all(
                passed or kind == native.REPEAT
                for passed, kind in zip(google(ref, "<<x>>"), ids, strict=True)
            )
            assert all(
                env["ALL_CONSTRAINTS"][kind](witness, **kw) == ok
                for kind, kw, ok in zip(ids, args, flags, strict=True)
            )
            ref["key"] = key
            # Test two different prefix edits under the external punctuation rule.
            remove = prefix.replace(",", "") + "\n<<x>>"
            insert = "!" + remove
            comma_removed += all(flexible(ref, remove))
            punctuation_added += all(flexible(ref, insert)) and not all(
                google(ref, insert)
            )
            count += len(ids)
            approved += sum(flags)
            references.append(ref)
            inputs.append(witness)
        if not count:
            return [0, 0, 0]
        acc = env["__call__"](metric, inputs, references, None, cfg, None)
        assert acc == approved / count
        return [count, comma_removed, punctuation_added]

    return replay
