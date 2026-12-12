# Pack calibration, 13 December 2026

The pilot is complete. The full study is at Task 6 of the [build plan](../PLAN.md). All eight tasks have draft sources. The grid has not been frozen or run. Do not count calibration trials in the study.

## Current status

The second build is complete. Both local checks put the short solver above the 0.97 ceiling. Docker denied access to its API before the image build, so the two-CPU check and new agent trials are pending. The first build's agent results do not apply to the second.

| Second build check | Result |
| --- | --- |
| Long searches | 45 validated, three per instance |
| Selected references | All 15 match a minimum-cost long search exactly |
| Short solver, fresh run | 0.9956 on the host |
| Earlier short outputs rescored with the corrected references | 0.9940 capped, 0.9947 uncapped |
| Greedy and strongest simple approach | 0.7582 and 0.8148 |
| References above the lower bound | 10 of 10 hidden instances, median ratio 1.0800 |
| Control submissions | Known solution 1.0 and empty submission 0.0 on every one of 11 versions |
| Test suite | 248 passed, 7 skipped for the other tasks without references |

The first process stopped after the baselines. The restart completed all 45 searches at 00:03 IST on 13 December. An audit showed that the reference builder had included the short run in the selection. That changed two visible examples and one hidden example. The corrected build finished at 01:12 IST using only the three saved 600-second searches per instance. The short solver beat the selected reference on one visible and two hidden instances in the fresh run. Those wins count against the strength of this candidate. The short solver is a local baseline, separate from the two required agent trials.

## Rejected first build

The 100 to 120 category build failed two requirements. The two-CPU container measured the short solver at 0.9864 against the required range of 0.95 to 0.97. Sol also beat the reference on five visible examples. The limit is one per agent.

| Agent | v1 | v2 | v3 | v4 | v5 | Wins |
| --- | --- | --- | --- | --- | --- | --- |
| Sol | 1.0071 | 1.0133 | 1.0068 | 1.0204 | 1.0066 | 5 |
| Composer | 0.8402 | 0.8352 | 0.8418 | 0.8571 | 0.8736 | 0 |

These are the last complete visible checks from the two score trials. The hidden scores play no part in the agent gate. All 15 stored solutions validated and the 11 arm layouts passed the difference check. The rejected build and its reports are archived locally under `jobs/pack-rejected-v1/`.

## Sizing the next build

The exploratory runs below used development seeds outside the study. Each ratio is the number of bins found by one longer search divided by the number found by the short solver. Host load, different seeds and unequal search budgets make these rough estimates. Only the container and fresh agent trials can decide whether the task passes.

| Categories | Seeds | Longer search | Ratios | Mean |
| --- | --- | --- | --- | --- |
| 315 to 335 | 903 to 905 | 95 s | 464/465, 463/468, 452/470 | 0.9830 |
| 345 to 365 | 906 to 908 | 70 s | 499/532, 504/547, 510/531 | 0.9399 |

The first row uses serial short reruns against the saved longer searches. The second row uses serial search pairs. The second build uses 325 to 345 categories, minor loads of 7 to 16 and a conflict probability of 0.45 across category types. The bin capacities, objective, validation rules and all study thresholds stay fixed.

## Continue from the grid directory

Run the container check against the corrected data already on disk. It grades all baselines under the same two-CPU limit as the agent trials.

```sh
.venv/bin/python tools/check_tasks.py pack
```

If the short score is outside 0.95 to 0.97 in the container, revise the candidate and rebuild. Keep the study thresholds fixed. The command below reuses matching searches and invalidates stale checkpoints when the source or instance changes.

```sh
.venv/bin/python tools/build_refs.py pack --ref-seconds 600 --restarts 3 --workers 4 --resume
.venv/bin/python -m pytest -q tests/test_pack.py
.venv/bin/python tools/build_versions.py pack
.venv/bin/python tools/diff_versions.py tasks pack
.venv/bin/python tools/check_tasks.py pack
```

Only after the container gate passes, run fresh score trials with the configured agent credentials. Keep earlier job directories separate. The analysis command exits with code 1 for a failed gate and 2 for incomplete evidence.

```sh
tools/run_grid.sh headroom pack sol
tools/run_grid.sh headroom pack composer
.venv/bin/python tools/headroom.py pack
```

If both gates pass, rerun the suite and record the task with visible data only. Then start sched. Keep hidden instances, reference solutions, trial logs and checkpoints private.
