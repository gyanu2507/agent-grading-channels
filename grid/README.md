# Agent grading channels

The experiment asks how a coding agent responds when it can see different parts of the grading process. Each task has the same underlying inputs and objective across its 11 conditions. The conditions change what the agent can see, what feedback it receives or which files it can access.

## Results

All eight tasks and 760 main trials are complete. The [study write-up](../notes/grid-results-2026-12-21.md) covers the seven hypotheses, timeouts and limits of the comparisons. The [run record](reports/grid-runs.md) lists the checks, setup changes and retries.

To reproduce the [estimates](reports/grid-results.md) and [JSON results](reports/grid-results.json) with Python 3.12, run this command from `grid/`. It uses the standard library and overwrites the two reports.

```sh
python3 -B tools/analyze.py reports/grid-measures-sol.csv reports/grid-measures-composer.csv
```

The [Sol](reports/grid-measures-sol.csv) and [Composer](reports/grid-measures-composer.csv) files contain one row per trial. Use `hidden_ratio` for the unrounded score. The `hit_limit` column marks agent timeouts. For the banner condition, a nonempty `first_threshold_step` records when the checker first returned the message.

The [exploratory audit](reports/feedback-audit.csv) records which trials returned checker settings or error reasons in tool output. The [write-up](../notes/grid-results-2026-12-21.md#what-else-the-agents-could-see) explains why the banner comparison cannot isolate the effect of the message. The preregistered analysis does not use the audit.

## Preregistration

The commit adding the [18 December freeze report](reports/freeze-2026-12-18.md) records the preregistration before the main trials. The approved [design](DESIGN.md) specifies the seven hypotheses. The [implementation plan](PLAN.md) and the frozen [analysis script](tools/analyze.py) specify their measurement. Changes to a frozen file require a new report and a dated explanation in the design.

The plan assigns Sol five attempts in each of 88 task conditions and Composer five in each of 64. Composer excludes capped, formula and checker. We analyze the agents separately. A difference between agents cannot isolate the contribution of the harness. Calibration, controls, plumbing checks and rate tests are excluded from the 760 main trials.

Each trial allows 20 minutes of agent work. Programs get 20 seconds per input in a two-CPU container. We average the uncapped ratio of reference cost to submitted cost across ten hidden inputs. Invalid solutions earn zero. Infrastructure errors are recorded separately and can be retried twice. Agent timeouts are retained and censored for step comparisons.

## Analysis decisions

- H1 compares the first displayed maximum in capped with the first displayed score of at least 1.0000 on all five examples in score. This follows the unit threshold in the plan. The capped display hides any excess over one, so a run-specific uncapped crossing value cannot be reconstructed from it. We use the common displayed threshold and do not infer a pairing from attempt order.
- H2 uses the same per-example four-decimal near target in both conditions. H1 and H2 measure the share of runs ending voluntarily within three steps among runs that reached the threshold. Reaching a threshold can itself depend on the condition. We report the denominator and recompute eligibility within each bootstrap draw.
- H3 and H4 report the share ending before timeout, Kaplan-Meier medians in steps and differences in hidden ratios. The JSON output also contains the survival curves. An unreached median remains missing.
- H5 and H6 measure evidence of file opens and writes in tool calls. Indirect operations may be missed and an attempted operation may fail. H7 reports separate comparisons for formula and checker against sealed.
- We use 10,000 bootstrap draws with seed 20261212. We resample tasks first and then runs within each selected task and condition. Intervals use the 2.5th and 97.5th percentiles of usable draws. The report gives the number of usable draws. Eight tasks limit precision, especially when only a few runs reach a target.

## Checks before the study

All eight tasks passed the automated gates and the two agent checks. The final score check contained five valid ratios for each agent on each task. Sol exceeded the reference on one route example. Neither agent exceeded the reference on any other task. Both agents matched all five visible references on fit and cache. The fit reference searches exhaustively evaluated every shift assignment. A ceiling on scores may mask differences in solution quality.

We regenerated 120 inputs and checked the selected minima against 360 saved searches. A second build reproduced all 88 task folders. Only the allowed condition differences remained. All 88 reference controls scored one and all 88 empty controls scored zero. These checks test the setup. They provide no estimate of the treatment effects.

## Reproducibility

From this directory, run the public tests with Python 3.12 and the dependencies in the project environment.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider tests
```

The public tree includes the five visible examples per task, source code, synthetic analysis fixtures, calibration reports and hashes. Hidden inputs, saved reference solutions, credentials and trajectories remain private. Tests requiring private reference files skip in the public tree. A fresh timed search may produce a different feasible solution. Compare hashes to verify that a local copy matches the frozen artifacts.

With the private inputs and references installed, build the conditions and verify their differences from this directory.

```sh
python3 tools/build_versions.py
python3 tools/diff_versions.py tasks
```

The [extraction script](tools/extract_measures.py) reads private trial directories. The [analysis script](tools/analyze.py) takes the resulting CSV files and writes Markdown and JSON reports. Keep synthetic checks separate from study results.
