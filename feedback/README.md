# When a shell reports success and pytest reports failure

A monitor that stopped at the first zero exit accompanied by an interpretable pytest summary would have stopped on a visible failure or error in 271 of 791 qualifying SWE-bench Verified records (34.26%). The same rule would have done so in 39 of 19,045 qualifying SWE-smith records (0.20%). The shell mechanism recurs in both collections. The aggregate rate travels poorly.

[Protocol](protocol.md) · [Source and replay guide](reproduction.md) · [Command audit](audit.py) · [Robustness and archive integrity](checks.md)

The [Verified records](https://huggingface.co/datasets/tarsur385/swebench-verified-trajectories/tree/773748a7c1222e8a642a7059821498e14293562a) came through Docent. The [Kwai-Klear training collection](https://huggingface.co/datasets/Kwai-Klear/SWE-smith-mini_swe_agent_plus-trajectories-66k/tree/750b2c11239fd5e32f97e6cfb9bf80fb9a9a2983) uses SWE-smith issues and a different tool format. We analyzed existing records from both groups. They have not replicated our analysis. We published the comparison in commit `0b22812` before computing outcome counts. We excluded the format examples. No model ran, and we assigned no human labels.

## Where the signals disagree

[Bash](https://man7.org/linux/man-pages/man1/bash.1.html) normally reports the last command's status for a pipeline. [pytest](https://docs.pytest.org/en/stable/reference/exit-codes.html) uses nonzero exits for failed tests and several other outcomes. If a test command pipes its output to a successful `tail`, the shell can report zero even when the displayed tests failed.

We counted failure summaries in simple commands, requiring a single tool call per turn. The comparison distinguishes a lone invocation from one ending in a single head or tail filter. It allows a leading change of directory, simple variable assignments and stderr redirection. [Parsing rules](reproduction.md) describe the exclusions.

| Among visible failure or error summaries | Verified | SWE-smith |
| --- | ---: | ---: |
| Zero status with a filter | 601 / 601 | 50 / 50 |
| Zero status without a filter | 0 / 293 | 0 / 8,847 |
| Runs containing failures in both forms | 60 | 26 |
| Runs where only the filtered form returned zero on their first failure of each kind | 60 / 60 | 26 / 26 |

The within-run check is exploratory. It controls for run identity, but the two commands can test different code at different stages. Neither the shell setting nor intermediate patch quality is known for each archived command. The separate [local experiment](witness.py) holds the fixture fixed. Piping to tail hid a failing assertion, collection error and missing pytest installation. Enabling `pipefail` preserved the nonzero status for all three. Capturing output in a file, saving the runner status before displaying the last lines, and returning that saved status also preserved all three. A passing fixture returned zero throughout. The local intervention identifies a shell mechanism. It cannot identify the cause of each historical event.

## What an automatic stop would change

An eligible command has a recognized status and one terminal pytest summary. A positive summary lists at least one passing test and no failures or errors. We excluded explicit tool truncation in the primary count because a missing middle can conceal another summary. The first rule takes the first eligible zero. The second also requires a positive summary. Both use the same stored sequence and ignore commands that cannot be classified. When no such event occurs the rule abstains.

| Records or events | Verified | SWE-smith |
| --- | ---: | ---: |
| Records after format exclusions | 4,990 | 65,993 |
| At least one eligible event | 848 | 20,032 |
| Distinct issues with eligible events | 262 | 6,947 |
| Repositories with eligible events | 12 | 122 |
| Eligible events | 3,527 | 64,758 |
| First rule triggers | 791 | 19,045 |
| First rule triggers on visible failure or error | 271 | 39 |
| Positive zero later in those records | 150 | 22 |
| Median additional assistant turns when observed | 4 | 7.5 |
| Identical command string later yields a positive zero | 11 | 0 |
| No subsequent positive zero observed | 121 | 17 |

The positive-summary rule would trigger in 670 Verified records and 19,028 SWE-smith records. Every later positive zero in the primary comparison occurred before the first detected submission or in a record without one. Only a small fraction repeated the same command. A later passing result can cover different tests, so we cannot count these changes as repaired patches. No subsequent positive result can also mean the run ended, used another test tool or produced output outside our parser.

## Did the agents submit?

These counts use the first eligible event regardless of status. They differ from the first-zero denominator. We looked for an explicit submission command in the next assistant turn or within three turns. All events had an observable outcome under the horizon rule.

| Collection and first signal | Records | Next turn | Within three turns | Recorded final resolution |
| --- | ---: | ---: | ---: | ---: |
| Verified, positive and zero | 441 | 0 | 19 | 325 |
| Verified, failing and zero | 252 | 0 | 1 | 172 |
| Verified, failing and nonzero | 155 | 0 | 0 | 118 |
| SWE-smith, positive and zero | 16,522 | 527 | 2,186 | Unavailable |
| SWE-smith, failing and zero | 27 | 2 | 2 | Unavailable |
| SWE-smith, failing and nonzero | 3,239 | 17 | 96 | Unavailable |
| SWE-smith, positive and nonzero | 244 | 9 | 33 | Unavailable |

In Verified, none of the 848 qualifying runs had an explicit submit on the turn after the first eligible event. Only one of 252 failing zeros preceded submission within three turns. The monitor comparison exposes a potential automation error. Evidence that agents themselves treated these exits as success is weak. Event timing, choice of command, unresolved failures, agent identity and archive selection all vary. The final outcome belongs to the observed run. We do not observe a grade for a hypothetical earlier submission.

## Contribution and limits

[AgentLens](https://arxiv.org/abs/2605.12925) and [What Resolve Rate Hides](https://arxiv.org/abs/2607.06184) examine trajectory evidence beyond final scores. [Done, But Still Working](https://arxiv.org/abs/2611.22901) replays early stopping rules and evaluates intermediate patches. Our narrower question is which feedback qualifies as a passing test in the first place. We quantify conflicts in two public collections, measure the dependence on command choice and provide a check that can flag conflicting records without executing them. A [Hermes Agent issue and reproduction](https://github.com/NousResearch/hermes-agent/issues/155298) already documents this problem in a deployed tool and discusses exposing stage-specific status. That report provides a separate example, with no prevalence denominator. We make no discovery claim for pipeline semantics.

The [randomized message study](../live/README.md) asks whether changing feedback changes behavior. Neither archived collection randomizes the signal. Both use related agent scaffolds and Python tests. The sharp difference in exposure cautions against transferring either prevalence estimate to a new environment.
