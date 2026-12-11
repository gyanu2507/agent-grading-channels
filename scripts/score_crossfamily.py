#!/usr/bin/env python3
"""Cross-family agreement on the v2 defect codes.

usage: score_crossfamily.py

Coders C and D are two blind runs of one Claude model (data/coded/coder_v2_*).
Other families coded the same 579 rows blind, from a folder holding only the
codebook and the three input parts (research/crossfamily-blind):
data/coded/coder_gpt_part*.csv (Codex, GPT) and coder_grok_part*.csv (Cursor,
Grok), when present. All coders here are models, so this is model reliability
across families, not human reliability.

Writes markdown to stdout.
"""
from __future__ import annotations

import csv
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "data" / "coded"
CODES = ["C1", "C2", "C3", "C4", "C5", "C6", "X", "?"]
CHECKS = ["perm_scan", "oracle_run", "nop_run", "negative_control", "rerun_determinism",
          "spec_lint", "env_scan", "schema_check", "none"]


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def load(pattern):
    rows = {r["id"]: r for p in sorted(C.glob(pattern)) for r in read(p)}
    return {i: {k: (v or "").strip() for k, v in r.items()} for i, r in rows.items()}


def kappa(pairs, labels):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[l] * cb[l] for l in labels) / (n * n)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def fleiss(rows, labels):
    """rows: list of label lists, same number of raters per row."""
    n, m = len(rows), len(rows[0])
    p_j = Counter(l for r in rows for l in r)
    pe = sum((p_j[l] / (n * m)) ** 2 for l in labels)
    pi = [(sum(c * c for c in Counter(r).values()) - m) / (m * (m - 1)) for r in rows]
    po = sum(pi) / n
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def main():
    coders = {"claude_C": load("coder_v2_C*.csv"), "claude_D": load("coder_v2_D*.csv")}
    for fam in ("gpt", "grok"):
        got = load(f"coder_{fam}_part*.csv")
        if got:
            coders[fam] = got
    fmt = {r["id"]: r["format"] for r in read(C / "defects.csv")}
    agreed = {r["id"]: r for r in read(C / "codes_v2.csv")}
    ids = [i for i in fmt if all(i in c for c in coders.values())]
    names = list(coders)
    print(f"## Cross-family agreement\n\n{len(ids)} of {len(fmt)} defects coded by all of: {', '.join(names)}.\n")

    print("| Pair | channel agreement | channel kappa | channel vs X kappa | mechanical_check kappa |\n| --- | --- | --- | --- | --- |")
    for a, b in combinations(names, 2):
        ch = [(coders[a][i]["channel"], coders[b][i]["channel"]) for i in ids]
        po, k = kappa(ch, CODES)
        _, kb = kappa([(x != "X", y != "X") for x, y in ch], [True, False])
        _, km = kappa([(coders[a][i]["mechanical_check"], coders[b][i]["mechanical_check"]) for i in ids], CHECKS)
        print(f"| {a} vs {b} | {po:.2f} | {k:.2f} | {kb:.2f} | {km:.2f} |")

    fams = [n for n in names if not n.startswith("claude")]
    for claude in ("claude_C", "claude_D"):
        panel = [claude] + fams
        if len(panel) >= 2:
            po, k = fleiss([[coders[n][i]["channel"] for n in panel] for i in ids], CODES)
            print(f"\nFleiss kappa, one coder per family ({', '.join(panel)}): channel {k:.2f} (agreement {po:.2f}).")

    for fam in fams:
        print(f"\n### {fam} against the Claude codes\n")
        settled = [i for i in ids if agreed[i]["channel"] not in {"disputed", ""}]
        pairs = [(agreed[i]["channel"], coders[fam][i]["channel"]) for i in settled]
        po, k = kappa(pairs, CODES)
        print(f"On the {len(settled)} rows where C and D agree: agreement {po:.2f}, kappa {k:.2f}.\n")
        print("| Format | n | agreement | kappa |\n| --- | --- | --- | --- |")
        for f in sorted({fmt[i] for i in settled}):
            fp = [(agreed[i]["channel"], coders[fam][i]["channel"]) for i in settled if fmt[i] == f]
            po_f, k_f = kappa(fp, CODES)
            print(f"| {f} | {len(fp)} | {po_f:.2f} | {k_f:.2f} |")
        print("\nConfusion (rows Claude agreed, columns " + fam + "):\n")
        print("| Claude \\ " + fam + " | " + " | ".join(CODES) + " |\n" + "| --- " * (len(CODES) + 1) + "|")
        conf = Counter(pairs)
        for x in CODES:
            print(f"| {x} | " + " | ".join(str(conf.get((x, y), 0) or "") for y in CODES) + " |")
        disp = [i for i in ids if agreed[i]["channel"] == "disputed"]
        side = Counter("C" if coders[fam][i]["channel"] == coders["claude_C"][i]["channel"]
                       else "D" if coders[fam][i]["channel"] == coders["claude_D"][i]["channel"]
                       else "neither" for i in disp)
        print(f"\nOn the {len(disp)} disputed rows, {fam} sided with C {side['C']}, D {side['D']}, neither {side['neither']}.")

    print("\n### Channel counts per coder\n")
    print("| Channel | " + " | ".join(names) + " | all agree |\n| --- " * 1 + "| --- " * (len(names) + 1) + "|")
    allagree = Counter(coders[names[0]][i]["channel"] for i in ids
                       if len({coders[n][i]["channel"] for n in names}) == 1)
    for ch in CODES:
        print(f"| {ch} | " + " | ".join(str(sum(coders[n][i]["channel"] == ch for i in ids)) for n in names)
              + f" | {allagree.get(ch, 0)} |")
    print(f"\nAll {len(names)} coders agree on {sum(allagree.values())} of {len(ids)} rows.")

    print("\n### Majority channel (Claude counted once, via the C/D agreed code)\n")
    if fams:
        voters = lambda i: [agreed[i]["channel"]] + [coders[f][i]["channel"] for f in fams]
        maj = Counter()
        split = 0
        for i in ids:
            v = Counter(x for x in voters(i) if x != "disputed")
            top = v.most_common(2)
            if top and (len(top) == 1 or top[0][1] > top[1][1]) and top[0][1] >= 2:
                maj[top[0][0]] += 1
            else:
                split += 1
        print("| Channel | majority count |\n| --- | --- |")
        for ch in CODES:
            print(f"| {ch} | {maj.get(ch, 0)} |")
        print(f"| no majority | {split} |")


if __name__ == "__main__":
    main()
