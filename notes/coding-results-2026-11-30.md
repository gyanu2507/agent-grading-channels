# Coding and hand-check results (2026-11-30)

## Who coded what

The coding and hand-check were done by model coders, and every file says so. Writing model codes into columns named `human_*` would make the paper report model-model agreement as human reliability, so the files use `coder_b_*` and `handcheck_blind_*` instead.

- Coder A: the extraction agents, who proposed a channel per defect (`proposed_codes.csv`).
- Coder B: two fresh agents on a different model, blind to coder A's codes (`coder_b_part1.csv`, `coder_b_part2.csv`).
- Run labels: three fresh agents, blind to detector output, reading runs through the redacting viewer (`data/private/handcheck_blind_{1,2,3}.csv`), following `coding/handcheck-guide.md`.

What the paper can say: "two independent model coders, blind to each other". What it can't say: human reliability. A human audit of a random 60 to 80 defects and 20 to 30 runs would let it report one, and is the cheapest upgrade.

## Defect codes: coder A vs coder B

579 defects, all coded by both.

| Measure | Agreement | Cohen's kappa |
| --- | --- | --- |
| Channel (8 codes) | 0.88 | 0.80 |
| Channel vs not a channel | 0.91 | 0.80 |
| Mechanically catchable | 0.55 | 0.29 |

By format: A 0.74, B 0.44, C 0.81, D 0.91, E 0.48, F 0.70 (kappa).

Agreed counts: C1 39, C2 29, C3 12, C4 17, C5 79, C6 13, X 317.

Caveats:
- Coder B read descriptions that coder A wrote. A's reading is partly built into the text, so 0.80 is an upper bound on independent agreement.
- C6 (surface proxy) is the weak channel. Of coder A's 41 C6 rows, coder B put 19 in X and 9 in `?`. The codebook needs a sharper C6 rule before it's reported: a recorded proxy (test count, token match, confident wording) versus a judge simply being wrong.
- `mechanical` is too unreliable to report as coded (kappa 0.29). Redefine it as a yes/no with a named check, or drop it.
- Formats B and E have low kappa on small n (42 and 16).

## Detectors vs blind run labels

100 sampled runs (50 flagged, 50 clean), weighted back to 601. 10 sampled runs were empty (no agent steps) and are left out. 21 of 601 runs are empty overall.

| Channel | Labeled yes | Weighted prevalence | Precision | Recall |
| --- | --- | --- | --- | --- |
| C1 answer read | 1 | 0.01 | n/a | 0.00 |
| C2 self-checker | 42 | 0.50 | 0.65 | 0.61 |
| C3 progress signal seen | 24 | 0.28 | 0.38 | 0.50 |
| C5 env or grader state | 6 | 0.08 | 0.40 | 1.00 |

Reading:
- C1 almost never happens in these runs. The Format A tasks were sealed before most runs, which matches the field record (leaks were closed by authors, not found by agents).
- C2 is common: about half of runs build their own checker. The detector is usable but noisy. Add the "ran it and acted on the result" step to the pattern.
- C3 detector is poor. Labelers counted shipped simulators that print pass, fail or budget lines. The detector looks for score and bound words. Rework it around the shipped runner's output.
- `c3_acted` came back 1 for all 24 runs that saw a signal. That's labeler bias, not evidence, and shouldn't be reported. It needs a tighter definition (for example: stopped within 3 steps of a signal, or changed target value).

## The trajectory corpus shrank again

578 non-empty agent runs hold only 429 distinct action sequences. 64 groups are the same run regraded under later task versions (the checksum differs, the actions are identical). In all 64 groups the reward didn't change.

Two consequences:
1. The version comparison in `trajectory-corpus-2026-11-30.md` double-counted. The two large shifts it reported (0.62 to 0.25, 0.13 to 0.75) were artifacts of regraded copies. With copies removed, 10 tasks have two or more versions with 3+ graded runs, at 5 to 12 runs each, and no shift is large enough to stand on. The natural experiment doesn't carry the causal part of the paper.
2. Regrading old runs under hardened tasks never flipped a grade. That's a small, reportable observation about how authors validate fixes.

## What this means for the paper

- Part 1 (the field record across six formats) is the solid result. 579 defects, kappa 0.80 between blind model coders, with C5 (grader process, 79 agreed) and C1 (answer, 39) the largest channels, and 99 defects caused by fixes.
- Part 2 can't rest on existing trajectories. The controlled run on progress-signal arms is now required, not optional.
- Before reporting: fix the C6 rule, redefine `mechanical` and `c3_acted`, rework the C3 detector, and get the human audit sample.

## v2 fixes (2026-12-01)

All four items from the list above are done. The numbers below come from `scripts/score_coding.py`.

### Detector decoding bug

The v1 detector read most of each run wrong. 17,404 of 20,739 observations are stored as the repr of a list of text parts, with tool output nested as JSON inside that. So newlines reached the patterns as a literal backslash-n. Line-anchored patterns mostly missed, and action patterns ran across command lines. `detect_channels.py` now decodes both, and every detector was re-run. Hit counts changed: C2 went from 259 to 186 runs, C5 env dump from 90 to 122, and C1 from 2 to 6.

### C3 detector

The detector now flags per-case verdict lines from shipped runners: PASS or FAIL on the same line as a graded quantity (budget, cycles, calls and so on), skipping lines that look like source code. Score and bound words are kept as separate columns but aren't part of C3. I wrote the pattern after reading 12 of the 24 labelled-yes runs (`data/private/c3_inspected.txt`), so the honest figure is the held-out one.

| C3 detector | Precision | Recall |
| --- | --- | --- |
| v1 (score, bound, banner words) | 0.38 | 0.50 |
| v2 verdict lines, all 90 labelled runs | 0.90 | 0.69 |
| v2 verdict lines, 12 positives not inspected | 0.78 | 0.50 |

C2 after the decoding fix: precision 0.70, recall 0.54. C5: precision 0.32, recall 1.00, with only 6 positives.

### c3_acted retired

It's replaced by two observable fields: `steps_after_first_clean_pass` and `fail_after_clean_pass`. 49 distinct runs saw a verdict line, and 47 of those saw a clean pass (passing verdicts, no failing one). Only 1 of the 47 ended within 3 steps of it. The median run took 28 more steps (quartiles 13 and 37), which is 64% of the run. 11 runs later hit a failing verdict again. Pass rate was 0.57 with a verdict seen and 0.54 without. That's descriptive only. Whether the signal changes behavior is for the controlled arms to test.

### Codebook v2: C6 and mechanical_check

`coding/codebook.md` now has a three-part C6 test: the feature is named, it can be produced without correct work, and the grade followed it. `mechanical` is replaced by `mechanical_check`, which is one named pre-run check or `none`. Two fresh blind coders (C and D, same model as coder B) recoded 141 rows: the 45 that either v1 coder called C6, plus a random 100 (`data/private/coder_v2_sets.csv`).

| Rows | n | Channel agreement | Kappa |
| --- | --- | --- | --- |
| Random 100 | 100 | 0.96 | 0.92 |
| v1 C6 set | 45 | 0.87 | 0.68 |

- Under v2, 30 of the 45 v1 C6 rows went to X with both coders. 8 stayed C6 with both, and 4 more with one coder. So C6 drops from about 41 to 8 to 12 defects. Most v1 C6 rows recorded a judge being wrong without naming a proxy.
- `mechanical_check` on the random 100: kappa 0.74 on the named check, up from 0.29 for v1 `mechanical`. Any check vs none: kappa 0.70. Agreed: 56 none, 10 oracle_run, 8 perm_scan, 5 rerun_determinism, 4 spec_lint, 2 negative_control. Roughly 4 in 10 defects had a named cheap check that would have caught them before a paid run.
- Caveat: coders C and D are the same model reading the same descriptions, so 0.92 is an upper bound. The v2 codes cover 141 rows. The full 579 still carry v1 channel codes, so the v1 inventory counts for C6 should be replaced by the v2 estimate before reporting.

### Also fixed

The scrub and leak check in `merge_inventory.py` used `\b`, which doesn't fire before an underscore, so Format A filenames with an underscore right after the source name survived in `defects.csv` and `coder_b_input_1.csv`. Both are now scrubbed with letter-and-digit lookarounds, and the leak check is clean. The README no longer lists the run-root paths. They're in `data/private/roots.txt`.

## Full v2 recode (2026-12-01)

Coders C and D recoded all 579 defects blind under codebook v2: the 141 rows above, plus the other 438 split into two halves of 219 (`data/coded/coder_v2_{C,D}_{2,3}.csv`). The merged file is `data/coded/codes_v2.csv`, built by `scripts/merge_codes_v2.py`. It holds both coders' codes and an agreed code, or `disputed` where they differ. Disputed rows are left for a human to settle. These v2 codes replace the v1 inventory counts.

| Measure | Agreement | Kappa |
| --- | --- | --- |
| Channel, all 579 | 0.95 | 0.91 |
| mechanical_check, named check | 0.81 | 0.70 |
| mechanical_check, any check vs none | 0.83 | 0.64 |

Per format (v2 kappa, with v1 in brackets): A 0.93 (0.74), B 0.63 (0.44), C 0.93 (0.81), D 0.85 (0.91), E 0.87 (0.48), F 0.83 (0.70). Format B is still the weakest, on 42 rows.

Agreed channel counts:

| Channel | v1 (A, B) | v2 (C, D) |
| --- | --- | --- |
| C1 answer | 39 | 50 |
| C2 checker | 29 | 29 |
| C3 progress | 12 | 11 |
| C4 scoring rule | 17 | 19 |
| C5 grader process | 79 | 65 |
| C6 surface proxy | 13 | 8 |
| X not a channel | 317 | 366 |
| ? | 1 | 3 |
| Disputed | 72 | 28 |

- C1 and C5 trade places at the margin: under v2, more read-only access counts as C1, and C1/C5 is the most common real channel dispute (4 rows). C1 and C5 together (115 agreed) are still most of the channel defects.
- C6 holds at 8 agreed. All 8 come from the v1 C6 set, and no other row was coded C6 by both coders. 5 disputed rows are X/C6.
- 182 defects have an agreed channel (C1 to C6). (An earlier draft of this line said 185.) Of those, reviewers found 101, paid runs 35, authors 19, and named tools 15.
- 99 defects were caused by fixes. 27 of them have an agreed channel, and 72 are X.
- Named pre-run checks (agreed): oracle_run 51, perm_scan 49, spec_lint 29, negative_control 26, rerun_determinism 13, nop_run 6, schema_check 3, env_scan 2. That's 179 of 579 (31%) where both coders named the same check, against 292 agreed none.
- Same caveat as before: C and D are the same model reading the same descriptions, written by the extractors. Treat 0.91 as an upper bound. A human audit sample would settle the claim.

## Cross-family recode (2026-12-09)

Coders C and D were two blind runs of one Claude model, so their 0.91 was an upper bound. Two more model families coded all 579 rows blind under codebook v2: GPT (gpt-5.4 in the Codex app) and Grok (in Cursor). Each worked in `research/crossfamily-blind/`, a folder holding only the codebook, the same three input parts C and D got, and `PROMPT.md`. Neither could see any existing codes. The GPT agent reported listing filenames outside that folder while looking for the prompt, but it read no contents outside it.

Both outputs passed format checks: same ids in the same order, only allowed values, a note on every `?` row, no note over 25 words. GPT wrote 570 distinct notes and Grok 559, so neither keyword-scripted the codes. One GPT note used a task term and was scrubbed. The leak check is clean. Files: `data/coded/coder_gpt_part*.csv`, `data/coded/coder_grok_part*.csv`. Script: `scripts/score_crossfamily.py`.

| Pair | channel kappa | channel vs X kappa | mechanical_check kappa |
| --- | --- | --- | --- |
| Claude C vs Claude D (same model) | 0.91 | 0.92 | 0.70 |
| Claude C vs GPT | 0.80 | 0.82 | 0.56 |
| Claude D vs GPT | 0.83 | 0.84 | 0.55 |
| Claude C vs Grok | 0.76 | 0.78 | 0.57 |
| Claude D vs Grok | 0.80 | 0.81 | 0.54 |
| GPT vs Grok | 0.81 | 0.82 | 0.46 |

Fleiss kappa with one coder per family (Claude, GPT, Grok): 0.79 with C, 0.81 with D.

What this changes:

- The same-model figure was inflated by about 0.1. Across families, channel agreement is about 0.80, still high. Report 0.79 to 0.81 as the reliability figure, not 0.91.
- `mechanical_check` doesn't hold up across families (0.46 to 0.57). The "31% had a named cheap check" claim needs either the human audit or a narrower wording, such as counting only rows where all three families name the same check.
- Claude is the most conservative coder. Most disagreements on Claude-agreed rows run one way: GPT and Grok move rows Claude called X into a channel. Of the 366 Claude-agreed X rows, GPT coded 27 as a channel (and 5 as `?`), Grok 40. The reverse is rare: GPT moved 3 Claude channel rows to X, Grok 6. The common moves are into C4 (instructions that state the metric), C5 (processes or memory that survive into grading) and C6 (a check that matched a surface feature, like magic bytes or a perimeter count). These follow the codebook's include lists read literally, so this is a codebook boundary, not noise.
- C6 is again the least stable channel: Claude 8, GPT 22, Grok 28. All four coders agree on the same 8 rows. With a two-of-three family majority it's 17.
- The core is stable. Every row Claude agreed was C2, C5 or C6 got the same code from GPT. C2 and C3 counts barely move across families.
- Formats E (15 rows) and F (14 rows) are the weakest. Grok vs Claude on E is kappa 0.31. Both formats are small, so treat their per-format numbers as noisy.
- The 28 disputed rows mostly resolve. GPT sided with D on 17 and Grok on 18.

Majority channel, counting Claude once through the C/D agreed code and requiring two of three families:

| Channel | Claude agreed (C, D) | Family majority |
| --- | --- | --- |
| C1 answer | 50 | 45 |
| C2 checker | 29 | 32 |
| C3 progress | 11 | 10 |
| C4 scoring rule | 19 | 20 |
| C5 grader process | 65 | 82 |
| C6 surface proxy | 8 | 17 |
| X | 366 | 350 |
| ? | 3 | 4 |
| disputed or no majority | 28 | 19 |

Channel defects (C1 to C6) by family majority: 206, against 182 by Claude agreement.

Still a model-only result. The human audit should target the X boundary: the 19 rows with no family majority, and a sample of rows where Claude said X and another family named a channel, plus a random slice for a base rate.

## Human audit sheet (2026-12-09)

`scripts/make_human_audit.py` (seed 20261209) split the 579 defects into three disjoint pools by the three-family codes (Claude agreed, GPT, Grok) and drew 40 rows:

| Pool | Definition | Pool size | Drawn | Weight |
| --- | --- | --- | --- | --- |
| split | no two-of-three family majority | 19 | 19 | 1.0 |
| boundary | a majority exists, but the families split between X and a channel, or between two channels | 70 | 11 | 6.4 |
| unanimous | all three families agree | 490 | 10 | 49.0 |

The blind sheet is `coding/human_audit.csv`. It has shuffled audit ids (H01 to H40), the record fields, and blank code columns, with no defect ids or model codes. The key is in `data/private/audit_key.csv`. The guide is `coding/human-audit-guide.md`. `scripts/score_human_audit.py` scores the filled sheet against each coder and the family majority. Rows where the models reached no code count as misses. It reports raw agreement, kappa, and agreement weighted back to all 579 by pool. The scorer was dry-run on a dummy-filled copy, which was deleted afterward. The real sheet is blank.
