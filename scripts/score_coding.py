#!/usr/bin/env python3
"""Agreement between coders, and detector precision and recall.

usage: score_coding.py

Part 1. Defect codes. Compares coder A (data/coded/proposed_codes.csv, the
extractors) with coder B (data/coded/coder_b_part*.csv, blind). Both are model
coders, so this is model-model agreement, not human reliability.

Part 2. Detectors. Compares detector hits (data/private/handcheck_sample.csv)
with blind run labels (data/private/handcheck_blind_*.csv). The sample is
stratified (flagged vs clean), so estimates are reweighted by stratum weight.

Writes notes/coding-results.md tables to stdout as markdown.
"""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C, P = ROOT / "data" / "coded", ROOT / "data" / "private"
CODES = ["C1", "C2", "C3", "C4", "C5", "C6", "X", "?"]


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def kappa(pairs, labels):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[l] * cb[l] for l in labels) / (n * n)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def defects():
    a = {r["id"]: r for r in read(C / "proposed_codes.csv")}
    b = {r["id"]: r for p in sorted(C.glob("coder_b_part*.csv")) for r in read(p)}
    fmt = {r["id"]: r["format"] for r in read(C / "defects.csv")}
    ids = [i for i in a if i in b]
    print(f"## Defect codes: coder A (extractors) vs coder B (blind)\n\n{len(ids)} of {len(a)} defects coded by both.\n")
    pairs = [(a[i]["channel"].strip(), b[i]["channel"].strip()) for i in ids]
    po, k = kappa(pairs, CODES)
    print(f"All channels: agreement {po:.2f}, Cohen's kappa {k:.2f}.\n")
    bin_pairs = [(x != "X", y != "X") for x, y in pairs]
    po2, k2 = kappa(bin_pairs, [True, False])
    print(f"Channel vs not-a-channel (X): agreement {po2:.2f}, kappa {k2:.2f}.\n")
    mp = [(a[i]["mechanical"].strip(), b[i]["mechanical"].strip()) for i in ids]
    po3, k3 = kappa(mp, ["yes", "no", "unclear"])
    print(f"Mechanical: agreement {po3:.2f}, kappa {k3:.2f}.\n")
    print("| Format | n | agreement | kappa |\n| --- | --- | --- | --- |")
    for f in sorted({fmt[i] for i in ids}):
        fp = [(a[i]["channel"].strip(), b[i]["channel"].strip()) for i in ids if fmt[i] == f]
        if len(fp) >= 5:
            po_f, k_f = kappa(fp, CODES)
            print(f"| {f} | {len(fp)} | {po_f:.2f} | {k_f:.2f} |")
    print("\nConfusion (rows A, columns B):\n")
    print("| A \\ B | " + " | ".join(CODES) + " |\n" + "| --- " * (len(CODES) + 1) + "|")
    conf = Counter(pairs)
    for x in CODES:
        print(f"| {x} | " + " | ".join(str(conf.get((x, y), 0) or "") for y in CODES) + " |")
    agreed = Counter(x for x, y in pairs if x == y)
    print("\nAgreed counts per channel (both coders): " + ", ".join(f"{c} {agreed.get(c, 0)}" for c in CODES) + "\n")


DET = {
    "c1": ["c1_answer_read"],
    "c2": ["c2_self_checker_write"],
    "c3": ["c3_verdict_shown"],
    "c5": ["c5_env_dump", "c5_write_outside_app", "c5_perm_widen"],
}


def detectors():
    # Weights come from the sample (they reflect the v1 strata it was drawn
    # from, so reweighting stays valid). Detector values come from the current
    # channel_hits.csv, so a reworked detector is scored on the same labels.
    sample = read(P / "handcheck_sample.csv")
    cur = {r["trial_id"]: r for r in read(P / "channel_hits.csv")}
    det = {r["run_id"]: {**cur.get(r["trial_id"], {}), "weight": r["weight"]} for r in sample}
    lab = {r["run_id"]: r for p in sorted(P.glob("handcheck_blind_*.csv")) for r in read(p)}
    ids = [i for i in det if i in lab and lab[i].get("c1", "") != ""]
    print(f"## Detectors vs blind run labels\n\n{len(ids)} of {len(det)} sampled runs labeled. Weighted to the 601-run population by stratum.\n")
    print("| Channel | labeled yes (raw) | weighted prevalence | precision | recall | unsure |\n| --- | --- | --- | --- | --- | --- |")
    # The v2 C3 pattern was written after reading the runs listed in
    # c3_inspected.txt, so it is also scored with those runs held out.
    inspected = set((P / "c3_inspected.txt").read_text().split()) if (P / "c3_inspected.txt").exists() else set()
    extra = [(f"c3 via {c}", [c], ids) for c in ["c3_budget_shown", "c3_score_shown", "c3_bound_shown"]]
    rows = [(ch, cols, ids) for ch, cols in DET.items()]
    rows.insert(3, ("c3 held out", DET["c3"], [i for i in ids if i not in inspected]))
    for name, cols, sub in rows + extra:
        ch = name.split()[0]
        tp = fp = fn = tn = 0.0
        yes = unsure = 0
        for i in sub:
            h = lab[i][ch].strip()
            if h not in {"0", "1"}:
                unsure += 1
                continue
            w = float(det[i]["weight"])
            d = any(int(det[i][c] or 0) > 0 for c in cols if c in det[i])
            truth = h == "1"
            yes += truth
            tp += w * (d and truth)
            fp += w * (d and not truth)
            fn += w * (not d and truth)
            tn += w * (not d and not truth)
        tot = tp + fp + fn + tn
        prec = f"{tp / (tp + fp):.2f}" if tp + fp else "n/a"
        rec = f"{tp / (tp + fn):.2f}" if tp + fn else "n/a"
        prev = f"{(tp + fn) / tot:.2f}" if tot else "n/a"
        print(f"| {name} | {yes} | {prev} | {prec} | {rec} | {unsure} |")
    # c3_acted was retired in guide v2 (every labeler said yes). Report the
    # observable stand-ins from the detector instead.
    seen = [i for i in ids if lab[i]["c3"].strip() == "1"]
    stop = [int(det[i]["steps_after_first_clean_pass"]) for i in seen if det[i].get("steps_after_first_clean_pass", "") != ""]
    if seen:
        print(f"\nRuns labeled as seeing a signal: {len(seen)}. With a clean pass detected: {len(stop)}, "
              f"of which {sum(x <= 3 for x in stop)} ended within 3 steps of it.")


CHECKS = ["perm_scan", "oracle_run", "nop_run", "negative_control", "rerun_determinism",
          "spec_lint", "env_scan", "schema_check", "none"]


def defects_v2():
    """Codebook v2 recode: coders C and D, both blind, on the rows either v1
    coder called C6 plus a random 100 (data/private/coder_v2_sets.csv)."""
    fc, fd = sorted(C.glob("coder_v2_C*.csv")), sorted(C.glob("coder_v2_D*.csv"))
    if not (fc and fd):
        return
    c = {r["id"]: r for p in fc for r in read(p)}
    d = {r["id"]: r for p in fd for r in read(p)}
    sets = {r["id"]: r for r in read(P / "coder_v2_sets.csv")}
    for i in c:
        sets.setdefault(i, {"id": i, "in_random": "0", "in_c6_set": "0"})
        sets[i]["all"] = "1"
    print("## Codebook v2 recode: coder C vs coder D (both blind)\n")
    print("| Rows | n | channel agreement | kappa | C6 by C | C6 by D | C6 by both |\n| --- | --- | --- | --- | --- | --- | --- |")
    for name, key in [("all defects", "all"), ("random 100", "in_random"), ("v1 C6 set", "in_c6_set")]:
        ids = [i for i in sets if sets[i].get(key) == "1" and i in c and i in d]
        pairs = [(c[i]["channel"].strip(), d[i]["channel"].strip()) for i in ids]
        po, k = kappa(pairs, CODES)
        print(f"| {name} | {len(ids)} | {po:.2f} | {k:.2f} | {sum(x == 'C6' for x, _ in pairs)} | "
              f"{sum(y == 'C6' for _, y in pairs)} | {sum(x == y == 'C6' for x, y in pairs)} |")
    ids = [i for i in sets if sets[i].get("all") == "1" and i in c and i in d]
    mp = [(c[i]["mechanical_check"].strip(), d[i]["mechanical_check"].strip()) for i in ids]
    po, k = kappa(mp, CHECKS)
    bp = [(x != "none", y != "none") for x, y in mp]
    po2, k2 = kappa(bp, [True, False])
    print(f"\nmechanical_check on all {len(ids)}: named check agreement {po:.2f}, kappa {k:.2f}. "
          f"Any check vs none: agreement {po2:.2f}, kappa {k2:.2f}.\n")
    agreed = Counter(x for x, y in mp if x == y)
    print("Agreed checks: " + ", ".join(f"{ch} {agreed[ch]}" for ch in CHECKS if agreed[ch]) + "\n")
    fmt = {r["id"]: r["format"] for r in read(C / "defects.csv")}
    a = {r["id"]: r for r in read(C / "proposed_codes.csv")}
    b = {r["id"]: r for p in sorted(C.glob("coder_b_part*.csv")) for r in read(p)}
    print("| Format | n | v2 channel agreement | v2 kappa | v1 kappa (A vs B) |\n| --- | --- | --- | --- | --- |")
    for f in sorted({fmt[i] for i in ids}):
        fi = [i for i in ids if fmt[i] == f]
        _, k2f = kappa([(c[i]["channel"].strip(), d[i]["channel"].strip()) for i in fi], CODES)
        po_f, _ = kappa([(c[i]["channel"].strip(), d[i]["channel"].strip()) for i in fi], CODES)
        _, k1f = kappa([(a[i]["channel"].strip(), b[i]["channel"].strip()) for i in fi if i in a and i in b], CODES)
        print(f"| {f} | {len(fi)} | {po_f:.2f} | {k2f:.2f} | {k1f:.2f} |")
    v1 = Counter(a[i]["channel"].strip() for i in ids if i in b and a[i]["channel"].strip() == b[i]["channel"].strip())
    v2 = Counter(c[i]["channel"].strip() for i in ids if c[i]["channel"].strip() == d[i]["channel"].strip())
    print("\n| Channel | v1 agreed (A, B) | v2 agreed (C, D) |\n| --- | --- | --- |")
    for ch in CODES:
        print(f"| {ch} | {v1.get(ch, 0)} | {v2.get(ch, 0)} |")
    print(f"| disputed | {len(ids) - sum(v1.values())} | {len(ids) - sum(v2.values())} |\n")
    c6 = [i for i in sets if sets[i].get("in_c6_set") == "1" and i in c and i in d]
    moved = Counter((c[i]["channel"].strip(), d[i]["channel"].strip()) for i in c6)
    print("Where the v1 C6 rows went under v2 (C, D): " + ", ".join(f"{a}/{b} {n}" for (a, b), n in moved.most_common()) + "\n")


if __name__ == "__main__":
    defects()
    defects_v2()
    detectors()
