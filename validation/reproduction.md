# Reproduce the external analyses

Run from the directory containing `validation/` (`extension/` in the offline bundle). The offline path uses the Python standard library. We tested Python 3.12.12 and 3.13.3. Keep assertions enabled.

```sh
python3 -B -m validation.reproduce
python3 -B validation/leader.py validation/scorecard.csv
```

The first command recomputes the scorecard and seven sets of results from compact records. The second returns a three-task witness. The optional unit tests use pytest.

```sh
python3 -B -m pytest -q -p no:cacheprovider validation
```

## Rebuild the compact records

The raw path needs curl, network access on first use and about 550 MiB for the cache. Run it in a writable copy. We used Python 3.12.12 with PyArrow 27.0.0. External hosts can throttle or remove files. Retrying reuses completed downloads. The cache lives at `grid/jobs/independent/raw/`.

```sh
python3 -m venv .replay
.replay/bin/python3 -m pip install pyarrow==27.0.0
.replay/bin/python3 -B -m validation.reproduce --fetch
.replay/bin/python3 -B -m validation.reproduce --cached
```

The [source reader](sources.py) resolves the [pinned archives](selection.json) and [additional trial names](folders.json). Both raw modes verify [2,674 file hashes](sha256.json) before parsing, then compare all four compact records and replay the offline calculations. The source collection comprises 1,368 selected model files, 57 earlier model files, 57 original key files, 57 annotation files, 244 job summaries, 890 trial results and one chart. Only the public inputs use the network. The reader treats downloaded content as data. It never runs chart code, submissions, models or graders.

## MMLU inclusion and checks

Of 27 selected model IDs, three lacked a complete directory at one timestamp. Of the remaining 24, the pinned Llama-2-7b-hf release had only 570 rows. The other 23 matched all 14,042 source rows with multiplicity. The [join](mmlu.py) checks rendered question and ordered options after collapsing whitespace. It rejects ambiguous matches and conflicting keys. We added the original MMLU source because some archived files omit gold labels. All archived accuracies agreed with the first maximum option score. A recorded accuracy tie-break does not establish a unique choice.

Of 5,700 annotated questions, 26 collided in the annotations and 18 lacked a unique source match. Of the remaining 5,656, 1,616 had tied highest scores in at least one system. The 4,040 retained items cover 32 to 95 questions per subject. The larger sensitivity set covers 78 to 100. The labels include explicit defects in question clarity, option clarity, original key, number of correct answers (multiple or none), plus `ok` and `expert`. We leave the last two categories unchanged. Key replacement requires a single letter A through D after trimming, different from the original key, an explicit wrong-key label and no tied model choice. We exclude numeric corrections because the inferred index convention could change the outcome.

The [matched records](matched.json) and [earlier release comparison](earlier.json) store rows as subject, zero-based annotation index, label, original credit mask, replacement credit mask or null, and top-score tie mask. Bit i denotes the model at zero-based position i. The files also store full-test totals, per-model checks and exclusion reasons. The [main](main.json), [ties included](ties.json) and [24-model recovery](recovery.json) results include label counts, subject coverage, omissions, leader lists and pair changes. Subject controls draw one common mask with seed 251225. Including the August 29 Llama archive in place of its incomplete September release gives 3,986 primary rows, 280 credits in 432 flagged responses and zero reversals in 276 pairs. The earlier timestamp was selected after inspection.

## Terminal-Bench inclusion and checks

Of 245 folders across 75 submissions, one job explicitly used 2.1, Crux had no usable job-level trial lists, and WozCode lacked `result.json` at job level (index 141). The [parser](terminal.py) pools 242 jobs across 72 submissions by folder, counts named trials once and checks for conflicting explicit rewards. Three summary counts differ from the union of named trials. We use the union. We infer the 89 canonical IDs by occurrence in at least half the submissions. Five submissions used `install-windows-3-11` in place of `install-windows-3.11`. The 67 complete records include 666 exception-only trials, counted as failures, and 544 explicit passes with an exception, counted as passes. A separate [recovery](supplement.json) uses all 445 individual trial records each for Crux and WozCode. These rules reconstruct the public reports without certifying their execution conditions.

The [job records](trials.json) store four counts per task in order of pass without exception, pass with exception, explicit failure, and exception only. Chart arrays hold both endpoints and the published difference in thousandths of a unit score. The [primary results](terminal.json) use seed 251226 for uniform deletions. [Exact comparisons](effects.py) use integer-scaled rational scores before rounding. A reversal requires opposite strict signs. The half-point check requires both absolute gaps to reach 0.005 on a unit scale.

The [extensions](extensions.json) include the full MMLU sensitivity, recovered submissions, within-model contrasts and [minimum deletion counts](bounds.py). [Difficulty matches](matching.json) come from [matching.py](matching.py). [Split results](repeat.json) come from [repeat.py](repeat.py). The [sensitivity note](sensitivity.md) defines the controls and reports both folds.
