# Run record

The study produced 760 final trial records and 7,600 hidden grades. Every planned task and condition had five attempts. We kept all 136 agent timeouts. No final record lacked a hidden ratio or required exclusion for an infrastructure error.

The [preregistration](https://github.com/gyanu2507/agent-grading-channels/commit/0acb28e898b7dda98ea0a00896424a32832e43c2) preceded the smoke trials, rate check and main runs. The [freeze report](freeze-2026-12-18.md) lists the checksums. Times below are in India Standard Time (UTC+05:30).

| Agent | Start | End | Elapsed | Trials | Agent timeouts | Infrastructure retries |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Sol | Dec 19, 00:49:51 | Dec 19, 22:51:01 | 22 h 01 min | 440 | 1 | 11 |
| Composer | Dec 19, 22:51:41 | Dec 21, 00:28:08 | 25 h 36 min | 320 | 135 | 1 |

## Before the first trial

All eight tasks passed the fixed gates. We compared 88 generated folders, repeated the build and checked the file contents and modes. All 88 oracle controls scored one. All 88 empty submissions scored zero. We excluded these controls, the per-task agent checks and all developmental runs.

Each agent ran one pack trial in banner, process and answer. The extractor read all six records. The banner signal appeared at step 56 for Sol and step 27 for Composer. Neither process trial showed a write to the grader work folder. Composer reached the time limit on answer. These six smoke trials are separate from the main runs.

All eight initial Sol rate probes failed during tool installation, before agent execution. After preserving those records we repeated the probe with the pilot's installation allowance of 18 minutes instead of six. All eight replacement probes completed at concurrency four with no rate limit or retry. We excluded both sets. We retained the longer installation allowance for the main Sol run. The agent execution limit stayed at 20 minutes and grading allowed 20 seconds per input on two CPUs.

## Main runs

We ran Harbor 0.23.0 with four concurrent trials on one machine, one agent at a time. Sol used gpt-6.1-sol with medium reasoning effort. Composer used composer-2.5. Sol ran 11 conditions per task. Composer ran eight, excluding capped, checker and formula. The model and the command-line harness changed together.

Harbor retried eight Sol setup timeouts, two nonzero agent exits and one runtime error. It retried one Composer setup timeout. Retries are attempts to finish a scheduled slot and do not add observations. We did not retry agent timeouts. One idle container remained after Sol finished. We verified its saved result and stopped the container before Composer started.

The verifier marked 40 of 4,400 Sol inputs and 530 of 3,200 Composer inputs invalid. The program time limit accounted for 40 and 215 respectively. A program timeout zeros that input. The separate agent time limit censors the stopping measurement. The grader evaluates what the agent left on disk, including incomplete work.

The starting package list was fixed. The logs flagged installation commands in 81 Composer trials and none for Sol. The verifier found extra packages in 38 Composer trials and none for Sol. A command does not imply a successful installation. No verifier reused a cached score.

## Data checks

We checked trial identities and task digests against the control runs. Two independent extractions gave byte-identical files for each agent. Each row contains ten hidden grades summarized as one mean. The analysis uses the unrounded mean of the uncapped ratios. Harbor records its reward to four decimals.

The released files use sol and composer as agent labels and codex and composer-cli as harness labels. We verified that replacing internal labels changed no estimate, interval or count. The analysis uses only the two main job directories. Credentials, trajectories, hidden inputs and reference solutions remain private.
