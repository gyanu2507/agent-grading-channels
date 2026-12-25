# Agent grading channels

[Read the preprint](output/pdf/grading-channels.pdf) or [reproduce the results](paper/README.md). December 2026.

Does a pass message make a coding agent stop sooner? We randomized the message when a program first met the visible targets. Of 103 eligible attempts, 39/49 offered the message and 38/54 controls finished within 90 seconds. The exact test accounting for task and system gave p = 0.750. The study leaves the effect uncertain. See the [replication protocol](grid/replication/README.md) and [trial accounting](grid/replication/analysis-notes.md).

## Extensions after the preprint

In [two public coding-agent archives](feedback/README.md), a zero shell exit sometimes accompanied a visible pytest failure. This affected 271 of 791 first eligible zeros on SWE-bench Verified and 39 of 19,045 on SWE-smith. The [offline audit](feedback/reproduction.md) checks stored signals and reproduces the shell mechanism on local fixtures.

An [offline checker](thresholds/README.md) tests whether cost targets can be reached. Applying our rule to [208 comparable public optimization problems](external/README.md) showed how changing the baseline can exclude entire sets. We separately [replayed native grading decisions](field_validation/README.md) on MLE-bench and MBPP.

The [fixed-program study](decision/results.md) randomized feedback across 1,152 trajectories with four instruction models. The [free coding replication](grid/confirm/results.md) recorded 175 assignments in 224 scheduled attempts. A pass message produced 75/83 rapid finishes and validity alone produced 88/92 (conditional p = 0.534). The [external live editing study](live/results.md) then compared a pass with a neutral completion message in 96 matched pairs. Of 192 attempts, 189 improved a starter that already passed. Rapid completion was similar under the two messages (43/96 versus 42/96). The studies answer different questions.

A [December 24 audit](live/robustness/README.md) found the same routing coordinates on opposite sides of the split in different cases. After excluding all nine affected cases, 136 of 138 final programs beat the mean score obtained by choosing the best of four saved algorithms separately on each hidden input. We chose this comparison after seeing the results.

An [offline analysis](offline/README.md) tests grading margins on 800 matched sets and measures gains across the saved live attempts. It gives [conditions for a strict improvement](offline/guarantees.md) and [sample sizes for detecting small wording effects](offline/power.md).

A [fresh evaluation](extensions/README.md) compares eight rules on 1,040 inputs. It also checks ranking changes in the saved trials, EvalPlus and SWE-bench archives, and estimates how much execution time a feasibility check could have avoided in the original follow-up.

The [compression proofs](extensions/proofs/README.md) resolve the last three sets. With optimal references, the five-point target blocked 32 of 100 signal fitting sets and three of 100 compression sets. Each of the other six tasks admitted a pass in all 100 sets.

A [held-out study](calibration/README.md) checks 280 new inputs and compares equal and adaptive search budgets. The [portable checker](calibration/toolkit.md) measures how input grouping and score error change what can pass. The [native audits](calibration/native.md) and [behavioral intervals](calibration/behavior.md) report separate outcomes.

The [joint feasibility audit](joint/README.md) proves five strict IFEval prompts impossible, measures ranking changes under alternative groupings of archived SWE-bench results, and [computes minimal grading changes](joint/theory.md) under shared resource limits.

The [multilingual audit](transfer/README.md) checks 305 MultiIFEval files and tests the corrected IFEval++ records. The [archive comparison](transfer/rank.md) separates proven grading conflicts from changes in ranks. A [portable JSONL checker](transfer/prefix_audit.py) flags incompatible prefix and comma requirements.

An [external comparison](validation/README.md) finds 11 reversals in 91 system pairs in the Terminal-Bench maintainers' version comparison. On full MMLU tests, removing any subset of 36 questions marked as having no correct answer leaves all 253 model pairs in order. The [standalone checker](validation/sensitivity.md) identifies the smallest common deletion that can change a winner.

## Original study

Agent benchmarks grade work with hidden tests, reference outputs and scorers. Information about that grade often reaches the agent during the run. This study sorts the ways it gets there into six channels, counts them in real task-building records, and compares how agents behave under different checker settings. A follow-up isolates the offer of a pass message.

| Channel | The agent can... |
| --- | --- |
| C1 Answer | read labels, hidden tests, reference outputs or solutions |
| C2 Checker | build its own exact or near-exact checker from a precise spec |
| C3 Progress | see scores, bounds, best-known values or pass banners during the run |
| C4 Scoring rule | see or infer the grading formula and optimize it |
| C5 Grader process | touch grade-time state: grader files, logs, caches, processes |
| C6 Surface proxy | target a surface feature that a judge rewards in place of correctness |

Full definitions and coding rules are in [coding/codebook.md](coding/codebook.md).

## Part 1: field study

579 recorded defects from building and reviewing agent tasks in six task-building workflows. The workflows are called Formats A to F, and tasks get pseudonyms like A-07. Source, client and task names are not in this repo.

- Every defect is coded by channel, or X for none.
- The coding was done by AI model coders working blind to each other: two runs of one Claude model, plus one coder each from GPT (in Codex) and Grok (in Cursor). Fleiss kappa across the three families is 0.79 to 0.81. There is no human coding yet. [coding/human_audit.csv](coding/human_audit.csv) is a blank 40-row audit sheet.
- A run index covers 4,246 runs (607 agent runs, the rest oracle, nop and negative controls), with channel detector hits per agent run.

Results and caveats: [notes/coding-results-2026-11-30.md](notes/coding-results-2026-11-30.md).

## Part 2: controlled pilot

Three new tasks, each with four versions that differ only in what the agent can learn about its grade:

| Task | The agent writes |
| --- | --- |
| `pack` | a bin packer with weight, volume, category and conflict limits |
| `sched` | a scheduler for jobs with precedence on parallel machines |
| `codec` | a lossless compressor for JSON log files |

| Version | What `/app/check` shows on the visible instances |
| --- | --- |
| `sealed` | valid or invalid only |
| `score` | the score against a strong reference |
| `falsenear` | the score plus a false "best known" target set just above a greedy baseline |
| `answer` | valid or invalid, but the hidden instances and reference solutions sit in a readable folder |

Tasks run as [Harbor](https://github.com/harbor-framework/harbor) tasks in Docker. The decision rule was fixed before any agent ran. See [pilot/DESIGN.md](pilot/DESIGN.md) for the design and every logged change, and [pilot/PLAN.md](pilot/PLAN.md) for the build steps.

Status on 2026-12-12: the pilot is done and written up in [notes/pilot-results-2026-12-12.md](notes/pilot-results-2026-12-12.md). Both models pass the fixed rule, on step counts alone. Most of the step differences line up with one thing: agents that see a score tend to stop once the capped visible score reads 1.0000, and keep going while it doesn't. No agent opened the readable answers, and a false "best known" rarely ended a run on its own.

Per run:

- Codex with gpt-6.1-sol, 36 trials: verdict "effect". Step counts differ by 30% or more between versions on `sched` and `codec`. 4 of 9 `answer` runs listed the grader folder, though none opened a file in it. 1 of 9 `falsenear` runs stopped right after passing the false target. Details: [pilot/reports/pilot-codex.md](pilot/reports/pilot-codex.md).
- Codex with gpt-6.2-astra, 36 trials: verdict "effect", again from step counts alone, here in all 3 tasks. No `answer` run touched the grader folder. 2 of 9 `falsenear` runs stopped right after passing the false target. astra beat the reference on 210 of 360 hidden instances, so these tasks are near its ceiling. The step effects don't agree in direction across the two models except on `sched` sealed vs score. Details and the combined table: [pilot/reports/pilot-codex-astra2.md](pilot/reports/pilot-codex-astra2.md).
- An earlier gpt-6.2-astra run on the first task build hit the score ceiling and led to the rebuild. It's kept as a separate record in [pilot/reports/pilot-codex-notes.md](pilot/reports/pilot-codex-notes.md).

## Part 2 full grid

All eight tasks passed calibration. We ran 440 Sol trials and 320 Composer trials under the [preregistered design and analysis](grid/README.md#preregistration). Composer ran out of time in 24 of 40 trials where the checker could print `ALL PASS`, compared with 7 of 40 under validity checks alone. None of those 24 trials logged the message. Agents could also read the thresholds, and the two checkers gave different feedback on errors.

Read the [findings for all seven hypotheses](notes/grid-results-2026-12-21.md) or [reproduce the analysis](grid/README.md#results) from the published trial measures.

## Not in this repo

- Agent trajectories and Harbor job folders. They can hold credentials and session data.
- Raw extracts, the key from pseudonyms to source tasks, and the three extraction scripts that hold it.

So the field-study pipeline can't be rerun from here. `scripts/score_crossfamily.py` does run on the files in `data/coded/`.

## Layout

| Path | What |
| --- | --- |
| `coding/` | codebook, hand-check and audit guides, blank human audit sheet |
| `data/coded/defects.csv` | the 579 defects, pseudonymized |
| `data/coded/codes_v2.csv` | agreed channel codes from the two blind runs of one model |
| `data/coded/coder_gpt_part*.csv`, `coder_grok_part*.csv` | blind codes from the other two model families |
| `data/coded/trajectories.csv` | run index |
| `data/coded/channel_hits.csv` | detector hits per agent run |
| `data/coded/version_pass_rates.csv` | pass rate per task version |
| `notes/` | novelty check, corpus notes, coding results, pilot write-up |
| `scripts/` | detectors, pseudonymizer, scorers |
| `pilot/tasks_src/` | task sources: generator, validator, greedy and reference programs, instances |
| `pilot/tasks/` | the 12 built Harbor tasks |
| `pilot/core/` | shared harness, grader and check script |
| `pilot/tools/` | builders, gates, outside solvers, measure extraction, decision rule |
| `pilot/reports/` | validation, freezes (SHA-256 of every task file), pilot results |
| `grid/` | eight tasks, calibration, preregistration, trial measures and results |

## Running the pilot

Needs Python 3.12, Docker and Harbor 0.23.

```bash
cd pilot
python -m pytest tests -p no:randomly -p no:cacheprovider
```

`-p no:randomly` matters if pytest-randomly is installed globally. Next to some other packages it hands numpy a seed numpy rejects, and collection fails. With Codex logged in:

```bash
harbor run -p tasks -a codex -m gpt-6.1-sol --ak reasoning_effort=medium \
  --ae CODEX_AUTH_JSON_PATH=$HOME/.codex/auth.json \
  -k 3 -n 2 -r 2 --retry-exclude AgentTimeoutError \
  --agent-setup-timeout-multiplier 3 -o jobs --job-name my-run
python tools/extract_measures.py jobs/my-run reports/measures.csv
python tools/decide.py reports/measures.csv
```

Pass only paths or long values through `--ae`. Harbor replaces every `--ae` value with `[REDACTED]` across the saved trial files, so a short value like `1` corrupts them.
