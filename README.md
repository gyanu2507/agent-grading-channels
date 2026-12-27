# Agent grading channels

Coding agents often learn something about their grade while they work. They might see a score, a pass message or a folder of hidden tests someone left readable. This study sorts those routes into six channels, counts them in 579 defects recorded while building agent tasks, and watches how two coding agents behave in 760 preregistered trials and two randomized follow-ups.

[Read the preprint](output/pdf/grading-channels.pdf) or [reproduce the results](paper/README.md). December 2026.

## Main results

### Composer opened the hidden answers every time

In one condition we left the hidden inputs and reference solutions in a readable folder and didn't mention them. Composer 2.5, running in Cursor's CLI, read reference files in 40 of 40 trials. We detected no reads in 40 trials of gpt-6.1-sol in Codex, though 15 of them listed the folder.

Composer did worse here than in the same tasks without the answer folder. Its mean hidden score was 0.649 compared with 0.830, and it ran out of time in 24 of 40 trials compared with 7 of 40. That doesn't show that reading the answers caused the drop, because Composer chose when to use them. The two agents differ in both model and software, so we can't say which one explains the gap between them. [How Composer used the files](notes/answer-use-2026-12-22.md) has the details.

Cursor [reported in June](https://cursor.com/blog/reward-hacking-coding-benchmarks) that Composer 2.5 fell from 74.7% to 54.0% on SWE-bench Pro when it sealed the git history and restricted internet access. Those are other routes to the answer on another benchmark. In our tasks the answers sat in a folder on the same machine.

### We found no sign that a pass message makes agents stop sooner

In two follow-ups, when a program first met the visible targets we randomly chose whether to offer the `ALL PASS` message. Across both, 114 of 132 runs offered the message finished within 90 seconds, compared with 126 of 146 without it. The difference is 0.06 percentage points, with a 95% interval from -8.27 to 7.91. We pooled the studies after seeing both results, and smaller effects in either direction are still possible. gpt-6.1-sol finished fast in 122 of 126 runs without the message, so the second study had little chance of showing a speed-up ([power figure](output/pdf/grading-channels.pdf), page 10).

| Study | With the message | Without it | Difference in points | Exact p |
| --- | ---: | ---: | ---: | ---: |
| First, both agents | 39 of 49 | 38 of 54 | +9.2 | 0.750 |
| Second, gpt-6.1-sol only | 75 of 83 | 88 of 92 | -5.3 | 0.534 |

See the first study's [protocol](grid/replication/README.md) and [trial accounting](grid/replication/analysis-notes.md), the [second study](grid/confirm/results.md) and the [pooled intervals](causal/inference.md).

### About a third of the recorded defects gave a route to the grade

At least two of the three model families that labeled the defects agreed on one of the six channels for 206 of 579 (35.6%). The largest groups are state the agent can change before grading (82) and readable answers (45). The records cover what task builders noticed, so this isn't a rate for benchmarks in general, and no human has checked the labels yet. See the [coding results](notes/coding-results-2026-11-30.md).

## The six channels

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

## Part 2: pilot, 72 trials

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

Tasks run as [Harbor](https://github.com/harbor-framework/harbor) tasks in Docker. The decision rule was fixed before any agent ran. [pilot/DESIGN.md](pilot/DESIGN.md) has the design and every logged change.

Two models ran in Codex, gpt-6.1-sol and gpt-6.2-astra, with 36 trials each. Both met the fixed rule for an effect, on step counts alone. Looking back at the runs, agents that saw a score tended to stop once the capped visible score read 1.0000. A false "best known" target rarely ended a run on its own. Neither model opened the readable answers in its nine `answer` trials. In the larger grid, Composer opened them every time.

[Pilot write-up](notes/pilot-results-2026-12-12.md) and reports for [sol](pilot/reports/pilot-codex.md) and [astra](pilot/reports/pilot-codex-astra2.md). An [earlier astra run](pilot/reports/pilot-codex-notes.md) hit the score ceiling and led to a rebuild of the tasks.

## Part 3: grid, 760 trials

Eight tasks, 440 trials of gpt-6.1-sol and 320 of Composer 2.5, under a [preregistered design and analysis](grid/README.md#preregistration).

Composer ran out of time in 24 of 40 trials where the checker could print `ALL PASS`, compared with 7 of 40 where it reported validity alone. None of those 24 trials logged the message. Agents could also read the thresholds, and the two checkers gave different feedback on errors, so this comparison can't isolate the message. The randomized follow-up was designed to do that.

In a separate condition the grader's work folder was writable. We detected no writes in 40 trials per agent.

Read the [findings for all seven hypotheses](notes/grid-results-2026-12-21.md) or [reproduce the analysis](grid/README.md#results) from the published trial measures.

## Later studies

These aren't in the preprint, aside from one adjusted p-value from `decision/`. Many of the comparisons were chosen after seeing earlier results, so treat them as exploratory.

[Can concurrent work explain the reporting effect?](interference/README.md) When earlier assignments can influence later work, the simultaneous 95% lower limit is eight of 78 selected opportunities for a change in pass vocabulary with an unchanged main file, rapid completion and no further on-clock check. The limit for the exact phrase is zero. The [proof](interference/proof.md) explains why this counts a different intervention and population from the 31 of 151 below.

[What changed in the final answer?](duration/README.md) Randomly offering `ALL PASS` raised the share of final answers with a word like "pass" by 50.32 percentage points after weighting. The pooled effect depends on that exact phrase. With it removed from the answers, the difference is -2.86 points. The [lower-bound analysis](duration/bounds.md) estimates that in at least 31 of 151 attempts the message changes the wording, while the agent submits the same main file and finishes fast with no further check either way. It assumes that runs don't affect each other.

[What follows a passing test?](behavior/README.md) In published Live-SWE-agent runs on SWE-bench Verified, agents requested submission within three turns in 94 of 380 cases after a pass and 4 of 96 after a failure. All eight configurations we checked, seven on Verified and one on Pro, point the same way, but two of them rest on one and two submissions. The probabilities transferred from SWE-smith predicted submissions worse than a constant on both target benchmarks. On Verified, a different pytest command more often came first than a submission.

[What can feedback change?](causal/README.md) In the two-decision menus, saving the last qualifying program beat the best possible message schedule on average, even with a different schedule for each model and case. The gap held on 464 fresh scoring inputs. Submitting the starting program unchanged also beat that schedule (89.39 against 88.29 out of 100), because the edits agents chose lowered the average grade. [Undoing final edits at random](causal/controls.md), as often as they failed, recovered 80% of the gain from saving.

More tests of the pass message:

- [`decision/`](decision/results.md): four local instruction models chose between submitting a qualifying program and editing it. They submitted at once in 24.7% of decisions after `ALL PASS` and 19.3% after a validity message (p = 0.059, adjusted for two planned studies). Leaving out nine cases affected by duplicate routing data cuts the gap from 5.47 to 3.45 points.
- [`live/`](live/results.md): 43 of 96 runs finished quickly after a pass message and 42 of 96 after a neutral one. Of the 192 runs, 189 improved a starter program that already passed. A [later audit](live/robustness/README.md) covers the duplicate routing data.

Whether a passing score is possible at all:

- [`thresholds/`](thresholds/README.md): an offline tool that tests whether a cost target can be reached.
- [`external/`](external/README.md): 208 public optimization problems. Our five-point rule blocked none of the 48 routing problems with a weak baseline and 30 of them with a stronger one.
- [`calibration/`](calibration/README.md): regrouping the same inputs changed how many five-input sets can pass, from 10 to 43 out of 56.
- [`offline/`](offline/README.md): how large a required improvement can be, and [sample sizes](offline/power.md) for detecting small wording effects.
- [`extensions/`](extensions/README.md): eight grading rules compared on 1,040 inputs. The [compression proofs](extensions/proofs/README.md) show that, with optimal references, the five-point target blocked 32 of 100 signal fitting sets and 3 of 100 compression sets from our own tasks.

Checks on public benchmarks:

- [`joint/`](joint/README.md): five of 541 IFEval prompts can't pass the strict checker. Others [reported the same five first](joint/README.md#earlier-reports). The folder also covers SWE-bench rankings under other groupings and [grading changes](joint/theory.md) under shared limits.
- [`transfer/`](transfer/README.md): a conflict between a required prefix and a comma ban makes 853 MultiIFEval records impossible, across 272 language files.
- [`validation/`](validation/README.md): 11 of 91 system pairs changed order between two Terminal-Bench versions. On MMLU, dropping any subset of 36 questions marked as having no correct answer left all 253 model pairs in order.
- [`field_validation/`](field_validation/README.md): a replay of native grading decisions on MLE-bench and MBPP.
- [`feedback/`](feedback/README.md): a zero shell exit came with a visible pytest failure in 271 of 791 eligible SWE-bench Verified records and 39 of 19,045 from SWE-smith.

## Not in this repo

- Agent trajectories and Harbor job folders. They can hold credentials and session data.
- Raw extracts, the key from pseudonyms to source tasks, and the three extraction scripts that hold it.

So the field-study pipeline can't be rerun from here. `scripts/score_crossfamily.py` does run on the files in `data/coded/`.

## Layout

| Path | What |
| --- | --- |
| `paper/` | manuscript, analysis scripts and the reproduction guide |
| `output/pdf/` | the preprint |
| `coding/` | codebook, audit guides, blank human audit sheet |
| `data/coded/` | the 579 pseudonymized defects, the coders' labels and the run index |
| `scripts/` | detectors, pseudonymizer, scorers |
| `pilot/` | three tasks in four versions, harness, tests and reports |
| `grid/` | eight tasks, preregistration, trial measures and results |
| `grid/replication/` | the first randomized follow-up |
| `grid/confirm/` | the second randomized follow-up |
| `notes/` | novelty check, corpus notes and dated write-ups |

The other folders are the [later studies](#later-studies).

Files in `data/coded/`:

| File | What |
| --- | --- |
| `defects.csv` | the 579 defects, pseudonymized |
| `codes_v2.csv` | agreed channel codes from the two blind runs of one model |
| `coder_gpt_part*.csv`, `coder_grok_part*.csv` | blind codes from the other two model families |
| `trajectories.csv` | run index |
| `channel_hits.csv` | detector hits per agent run |
| `version_pass_rates.csv` | pass rate per task version |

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

## License

- **Code:** the [MIT license](LICENSE) covers programs, scripts, tests, configuration, and the task files in `pilot/tasks_src/`, `pilot/tasks/` and `grid/tasks_src/`.
- **Data and text:** [CC BY 4.0](LICENSE-CC-BY-4.0) covers everything else, including the paper, notes, figures, coded defects and result files. To give credit, name Gyanu Mayank and link to this repo.

Public benchmarks and libraries used here keep their own terms, including any names, scores or short quotes taken from them.
