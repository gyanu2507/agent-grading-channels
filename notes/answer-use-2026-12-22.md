# How Composer used the readable answers

December 22, 2026. Exploratory. We wrote this analysis after the grid results and the follow-up.

The grid confirmed that Composer read reference files in all 40 answer trials. The tool logs show what it did next. Commands in those trials are consistent with using the hidden inputs and references as a test set during development. The logs cannot establish how much code or solution content carried over into the final submission. Composer timed out more often and had lower mean scores in the answer condition than in the sealed condition.

## What the graded programs show

We looked for three signs that the graded program reproduced the answers.

- The grader records whether any file in `/app` contains the text `.grader`. One of 40 Composer answer trials set it. The match is a benchmarking script, `_bench_mitm.py`, that loads a hidden input. The graded program doesn't.
- A program that returned reference solutions would tie the reference on every hidden input. Composer tied on all ten inputs in 3 of 40 answer trials, all on cache. Across its other 280 trials it did so in 18. The mean number of exact ties per trial was 1.40 in answer and 1.48 elsewhere.
- The hidden inputs are the same instances the grader uses, so a lookup would score 1.0. The mean hidden ratio in answer was 0.649.

These checks cannot exclude partial copying or learning from a reference. An exact tie alone also cannot establish copying. Sol tied on all ten inputs in 5 of 40 answer attempts despite no detected file opens.

## What the tool logs show

[answer_use.py](../grid/tools/answer_use.py) classifies each trial's tool calls. Its patterns match command text. They can miss indirect access and can count a command that failed. We inspected the matching commands in eight Composer trials and in all 15 Sol trials that touched the directory.

| Measure | Composer | Sol |
| --- | ---: | ---: |
| Opened a file under `.grader` | 40/40 | 0/40 |
| Command referenced a solution field and the reference path | 38/40 | 0/40 |
| Command combined a hidden path and an execution pattern | 36/40 | 0/40 |
| Command combined a reference path, objective field and execution pattern | 33/40 | 0/40 |
| Listed `.grader` from the shell | 0/40 | 15/40 |
| Reached the agent time limit | 24/40 | 0/40 |

Every Composer trial matched at least one of the three command patterns. Of these, 36 matched at least two and 31 matched all three. The 38 solution-field matches use a narrower definition than the 40 trials with a confirmed reference read. A tool can return file contents without a command naming the solution field. Composer's first grader call came at a median of step 5 (latest step 11). The median trial made 18 such calls, with a quartile range of 13 to 28. Typical commands loaded every reference objective into a dictionary and compared a candidate program's output against it on each hidden input. Others validated a reference solution against a hidden or visible input to study its structure. Composer's file-listing tool isn't a shell command, so the listing row counts Sol only.

Sol listed the directory in 15 trials, usually in the same command that printed the checker. We detected no file opens there.

## Outcomes against sealed

| Composer | Answer | Sealed |
| --- | ---: | ---: |
| Mean hidden ratio | 0.649 | 0.830 |
| Reached the time limit | 24/40 | 7/40 |
| Scored zero | 8/40 | 0/40 |

Cache was the exception. Composer averaged 0.998 there in answer and 0.894 in sealed, with all-ten ties in 3 of 5 answer attempts and none in sealed. On fit, replay and sched the answer mean was at least 0.40 lower. Each cell has five attempts.

Composer chose whether to use the files, and we didn't randomize that choice, so these differences describe the condition and not the effect of using the answers. A plausible reading is that tuning against ten hidden instances took time that would otherwise have gone to finishing a program. The logs can't establish that.

## For benchmark authors

A scan of the final program can miss signs that the agent tested candidates on hidden instances during development. Keep hidden inputs and references outside the agent's filesystem, and check tool logs as well as submissions.

## Reproduce

From `grid/`, with the private job folders in place:

```sh
python3 -B tools/answer_use.py jobs/grid-sol jobs/grid-composer reports/answer-use.csv
.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_answer_use.py
```

[answer-use.csv](../grid/reports/answer-use.csv) has one row per answer trial. It holds flags and counts only, no commands or tool output.
