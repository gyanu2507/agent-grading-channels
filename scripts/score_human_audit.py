#!/usr/bin/env python3
"""Score the human audit against the model coders.

usage: score_human_audit.py [--sheet PATH]

Reads coding/human_audit.csv (human codes), data/private/audit_key.csv (which
defect and pool each row is), and the model codes: Claude agreed (codes_v2.csv,
C and D), GPT and Grok. Reports, on the coded rows:
  - human vs each coder and vs the family majority, raw and weighted to all
    579 defects by pool weight
  - per pool (split, boundary, unanimous)
  - on boundary rows, whether the human sided with the conservative X or with
    the family that named a channel
  - mechanical_check agreement

Writes markdown to stdout.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C, P = ROOT / "data" / "coded", ROOT / "data" / "private"
CODES = ["C1", "C2", "C3", "C4", "C5", "C6", "X", "?"]
CHANNELS = set(CODES[:6])
CHECKS = ["perm_scan", "oracle_run", "nop_run", "negative_control", "rerun_determinism",
          "spec_lint", "env_scan", "schema_check", "none"]


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def strip(rows):
    return {r["id"]: {k: (v or "").strip() for k, v in r.items()} for r in rows}


def kappa(pairs, labels):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[l] * cb[l] for l in labels) / (n * n)
    return po, ((po - pe) / (1 - pe) if pe < 1 else 1.0)


def majority(votes):
    votes = [v for v in votes if v != "disputed"]
    top = Counter(votes).most_common(2)
    if top and top[0][1] >= 2 and (len(top) == 1 or top[0][1] > top[1][1]):
        return top[0][0]
    return "none"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", default=str(ROOT / "coding" / "human_audit.csv"))
    sheet = {r["audit_id"]: {k: (v or "").strip() for k, v in r.items()} for r in read(Path(ap.parse_args().sheet))}
    key = {r["audit_id"]: r for r in read(P / "audit_key.csv")}

    bad = [(a, r["channel"]) for a, r in sheet.items() if r["channel"] and r["channel"] not in CODES]
    bad += [(a, r["mechanical_check"]) for a, r in sheet.items() if r["mechanical_check"] and r["mechanical_check"] not in CHECKS]
    if bad:
        raise SystemExit(f"values outside the codebook: {bad}")
    done = [a for a, r in sheet.items() if r["channel"]]
    print(f"## Human audit\n\n{len(done)} of {len(sheet)} rows coded.\n")
    if not done:
        print("Not coded yet. See coding/human-audit-guide.md.")
        return

    v2 = strip(read(C / "codes_v2.csv"))
    fam = {}
    for name in ("gpt", "grok"):
        fam[name] = {i: r for p in sorted(C.glob(f"coder_{name}_part*.csv")) for i, r in strip(read(p)).items()}
    coders = {
        "Claude agreed": lambda i: v2[i]["channel"],
        "Claude C": lambda i: v2[i]["channel_C"],
        "Claude D": lambda i: v2[i]["channel_D"],
        "GPT": lambda i: fam["gpt"][i]["channel"],
        "Grok": lambda i: fam["grok"][i]["channel"],
        "family majority": lambda i: majority([v2[i]["channel"], fam["gpt"][i]["channel"], fam["grok"][i]["channel"]]),
    }
    rows = [(a, key[a]["id"], key[a]["pool"], float(key[a]["weight"])) for a in done]

    print("No-consensus model rows count as misses.\n")
    print("| Human vs | n | raw agreement | kappa | weighted agreement (all 579) |\n| --- | --- | --- | --- | --- |")
    # Rows where the models reached no code (Claude "disputed", majority
    # "none") stay in and count as misses: the question is how often the
    # pipeline's final code matches a human.
    for name, get in coders.items():
        sub = [(sheet[a]["channel"], get(i), w) for a, i, _, w in rows]
        po, k = kappa([(h, m) for h, m, _ in sub], CODES + ["disputed", "none"])
        wa = sum(w for h, m, w in sub if h == m) / sum(w for _, _, w in sub)
        print(f"| {name} | {len(sub)} | {po:.2f} | {k:.2f} | {wa:.2f} |")

    print("\n| Pool | n coded | human = family majority | human = Claude agreed | human = GPT | human = Grok |\n| --- | --- | --- | --- | --- | --- |")
    for pool in ("split", "boundary", "unanimous"):
        sub = [(a, i) for a, i, p, _ in rows if p == pool]
        if not sub:
            continue
        cnt = lambda get: sum(sheet[a]["channel"] == get(i) for a, i in sub)
        maj = "n/a" if pool == "split" else cnt(coders["family majority"])
        print(f"| {pool} | {len(sub)} | {maj} | {cnt(coders['Claude agreed'])} | "
              f"{cnt(coders['GPT'])} | {cnt(coders['Grok'])} |")

    split = [(a, i) for a, i, p, _ in rows if p == "split"]
    if split:
        sided = Counter()
        for a, i in split:
            h = sheet[a]["channel"]
            who = [n for n in ("Claude C", "Claude D", "GPT", "Grok") if coders[n](i) == h]
            sided[", ".join(who) if who else "no model"] += 1
        print("\nOn the split rows, the human's code matched: " + "; ".join(f"{k} ({v})" for k, v in sided.most_common()) + ".")

    xb = [(a, i) for a, i, p, _ in rows if p == "boundary"]
    if xb:
        to_x = sum(sheet[a]["channel"] == "X" for a, _ in xb)
        print(f"\nOn the {len(xb)} boundary rows (one family said X, another a channel), the human coded X on {to_x} "
              f"and a channel on {sum(sheet[a]['channel'] in CHANNELS for a, _ in xb)}.")

    mc = [(a, i) for a, i, _, _ in rows if sheet[a]["mechanical_check"]]
    if mc:
        print("\n| mechanical_check, human vs | n | named check kappa | any check vs none kappa |\n| --- | --- | --- | --- |")
        for name, get in [("Claude agreed", lambda i: v2[i]["mechanical_check"]),
                          ("GPT", lambda i: fam["gpt"][i]["mechanical_check"]),
                          ("Grok", lambda i: fam["grok"][i]["mechanical_check"])]:
            sub = [(sheet[a]["mechanical_check"], get(i)) for a, i in mc if get(i) != "disputed"]
            _, k = kappa(sub, CHECKS)
            _, kb = kappa([(x != "none", y != "none") for x, y in sub], [True, False])
            print(f"| {name} | {len(sub)} | {k:.2f} | {kb:.2f} |")
    print("\nThe sample is small and tilted toward hard rows on purpose. Read the weighted column for the population "
          "estimate, and the per-pool table for where the models go wrong.")


if __name__ == "__main__":
    main()
