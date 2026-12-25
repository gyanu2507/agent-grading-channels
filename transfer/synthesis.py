"""Construct mechanical witnesses, then accept only after strict checker replay."""

import hashlib
import json
import re
import string
from collections import Counter

from joint import native

from .archives import strict
from .sources import CACHE, revised


def make(row, filler):
    parts = []
    start = end = ""
    quoted = as_json = False
    lower = 0
    for cid, d in zip(row["instruction_id_list"], row["kwargs"], strict=True):
        kind = cid.split(":")[-1]
        if kind == "repeat_prompt":
            start = d["prompt_to_repeat"].strip() + "\n"
        elif kind == "title":
            parts.append("<<" + filler + ">>")
        elif kind == "number_highlighted_sections":
            parts.append("\n".join(["*" + filler + "*"] * d["num_highlights"]))
        elif kind == "number_bullet_lists":
            parts.append(filler + "\n" + "\n".join(["- " + filler] * d["num_bullets"]))
        elif kind == "number_placeholders":
            parts.extend(["[" + filler + "]"] * d["num_placeholders"])
        elif kind == "number_paragraphs":
            parts.append(" *** ".join([filler] * d["num_paragraphs"]))
        elif kind == "nth_paragraph_first_word":
            v = [filler] * d["num_paragraphs"]
            v[d["nth_paragraph"] - 1] = d["first_word"]
            start = "\n\n".join(v) + " "
        elif kind == "multiple_sections":
            parts.extend(
                [
                    d["section_spliter"] + " " + str(i + 1)
                    for i in range(d["num_sections"])
                ]
            )
        elif kind == "end_checker":
            end = " " + d["end_phrase"].strip()
        elif kind == "two_responses":
            parts.append(filler + " ****** " + filler + " 2")
        elif kind == "letter_frequency" and d["let_relation"] in ("around", "at least"):
            letter = d["letter"]
            if not re.fullmatch("[a-zA-Z]", letter):
                letter = string.ascii_lowercase + letter
            parts.append(letter * d["let_frequency"])
        elif kind == "existence":
            parts.extend(d["keywords"])
        elif kind == "frequency" and d["relation"] in ("around", "at least"):
            parts.extend([d["keyword"]] * d["frequency"])
        elif kind == "postscript":
            parts.append(d["postscript_marker"] + " " + filler)
        elif kind == "constrained_response":
            parts.append("My answer is yes.")
        elif kind == "json_format":
            as_json = True
        elif kind == "quotation":
            quoted = True
        elif kind == "number_words" and d["relation"] in ("around", "at least"):
            lower = max(lower, d["num_words"])
    body = " ".join(parts) or filler
    count = len(re.findall(r"\w+", start + body + end))
    body += (" " + filler) * max(0, lower - count)
    text = start + body + end
    if as_json:
        text = json.dumps([text], ensure_ascii=False)
    if quoted:
        text = '"' + text + '"'
    return text


def check(row, run):
    letters = [kw["letter"] for kw in row["kwargs"] if "letter" in kw]
    draw = any(not re.fullmatch("[a-zA-Z]", s) for s in letters)
    for filler in ["x", "0", "q"]:
        value = make(row, filler)
        if all(
            all(run(row, value, c))
            for c in (string.ascii_lowercase if draw else [None])
        ):
            return "witness", value
    ids = row["instruction_id_list"]
    if native.REPEAT in ids:
        p = row["kwargs"][ids.index(native.REPEAT)]["prompt_to_repeat"]
        for kind, kw in zip(ids, row["kwargs"], strict=True):
            if native.conflict(p, kind, kw):
                return "conflict", kind
    return "unresolved", ""


def report():
    src = native.sources()
    registry, run = strict(src)
    output = {}
    for name in (
        "google",
        "ifeval_original",
        "ifeval_original_fix",
        "ifeval_pp_verified",
    ):
        if name == "ifeval_original_fix":
            registry, run = strict(revised())
        raw = (
            src["input_data.jsonl"]
            if name == "google"
            else (CACHE / (name + ".jsonl")).read_text()
        )
        counts = Counter()
        digest = hashlib.sha256()
        missing = []
        for row in map(json.loads, raw.splitlines()):
            if not set(row["instruction_id_list"]) <= set(registry):
                counts["unsupported"] += 1
                continue
            status, value = check(row, run)
            if status != "witness":
                missing.append(str(row["key"]))
            counts[status] += 1
            digest.update((json.dumps([row["key"], status, value]) + "\n").encode())
        output[name] = {
            "counts": dict(counts),
            "digest": digest.hexdigest(),
            "without_witness": missing,
        }
    return output


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
