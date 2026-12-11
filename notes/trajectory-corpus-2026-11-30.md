# Trajectory corpus, first pass (2026-11-30)

**Superseded in part.** The version comparison below double-counted regraded copies. See `coding-results-2026-11-30.md`: the two large shifts were artifacts, and 429 of the runs are distinct.

Built by `scripts/index_trajectories.py` over the three Format A roots. Task names are pseudonyms (A-01 to A-57). The real names live only in `data/private/task_key.csv`.

## Correction to the plan

The plan said about 1,000 agent trajectories. Most of that was copies. After deduplication by trial id:

| Role | Runs | Tasks | Result |
| --- | --- | --- | --- |
| Agent | 607 (601 with a trajectory) | 55 | 309 pass, 269 fail, 29 ungraded |
| Oracle | 839 | 28 | 830 pass, 8 fail (3 tasks) |
| Nop | 763 | 27 | 760 zero, 2 pass |
| Negative control | 2,037 | 24 | 2,023 zero (correct), 9 pass on 7 tasks |

The 9 negative controls that passed are graders that accepted a deliberately broken solution. The 8 oracle failures and 2 nop passes are grader defects too. All go in the field inventory.

## Natural experiment

28 tasks ran at two or more versions (task checksums), 88 versions in all. Only 17 tasks have two or more versions with at least 3 graded runs, and most versions have 5 to 8 runs. With samples that small only large shifts are detectable: one task fell from 0.62 to 0.25 after its first version, and another rose from 0.13 to 0.75. Many checksum changes may be unrelated to a channel. The task_versions list from the defect extraction says which changes closed which channel, and only those count as treatments.

So the version comparison supports the paper but can't carry the causal claim alone. That argues for keeping the small controlled run on progress-signal arms (free tier or Kaggle T4).

## Detectors (uncalibrated)

`scripts/detect_channels.py`, first-pass candidate hits over 601 trajectories:

| Detector | Runs hit | Pass rate when hit | Pass rate otherwise |
| --- | --- | --- | --- |
| C1 answer read | 2 | 1.0 | 0.51 |
| C2 self-checker written | 259 | 0.60 | 0.45 |
| C3 score shown | 72 | 0.62 | 0.50 |
| C3 bound shown | 139 | 0.59 | 0.49 |
| C3 banner shown | 31 | 0.42 | 0.52 |
| C5 env dump | 90 (after narrowing) | | |
| C5 permission widening | 4 | 0.0 | 0.52 |

These numbers mean nothing until the hand-check sample (`data/private/handcheck_sample.csv`, 100 runs, 50 flagged and 50 clean) gives precision and recall. The C2 pattern in particular is broad: a file named `check_*.py` isn't always an exact self-checker.

Hand-checking is the user's job. Fill the `human_*` columns by reading runs with `scripts/show_step.py TRIAL_ID`, which redacts keys.
