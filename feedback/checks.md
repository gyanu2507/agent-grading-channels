# Exposure, checks and archive limitations

The [protocol](protocol.md) fixed the first qualifying zero, delays, behavior, model and repository coverage, and simple command restrictions. The archive integrity audit, decomposition, exact command repeat, within-run pairing, alternative rules, missing-runner diagnostics, explicit truncation sensitivity and local fixtures followed inspection. The percentages describe the records at these revisions. Repeated commands, tasks and model families make event counts unsuitable as independent sample sizes.

## How command choice changes the rate

| First eligible zero by command | Verified failures / triggers | SWE-smith failures / triggers |
| --- | ---: | ---: |
| Simple, ends with one head or tail | 152 / 306 | 18 / 63 |
| Other single-line command ending with one head or tail | 102 / 206 | 9 / 43 |
| Simple, unpiped | 0 / 182 | 0 / 17,336 |
| Other unpiped single-line command | 0 / 47 | 0 / 1,360 |
| Remaining commands | 17 / 50 | 12 / 243 |

Head or tail filters account for 512 of 791 first zeros in Verified and 106 of 19,045 in SWE-smith. Standardizing to SWE-smith's five command shares with Verified's within-category rates gives 0.71%. The opposite combination gives 16.82%.

The observed gap is 34.06 percentage points. We changed one quantity at a time in both orders and averaged the two contributions. The symmetric decomposition assigns 25.08 points to command shares and 8.97 points to differences within categories. Rounded terms need not add up exactly. Weighting each issue with a trigger equally gives 26.87 and 10.65 points respectively. The five categories have different tasks, models and environments. This is an accounting identity, and mixing categories does not simulate an intervention. [Exact arithmetic](transport.py) · [Results](transport.json)

## Did they run the same command?

We compared the first failing filtered and unfiltered invocations of each identical underlying command in a run. For this comparison only, we strip the single trailing head or tail filter, a trailing stderr redirection (`2>&1`) and outer whitespace. All remaining text, including paths, options and environment settings, must match exactly.

Eleven Verified runs and four SWE-smith runs qualify. All 15 pairs show a zero status only with the filter. In six Verified runs the filter came first. In the remaining five Verified runs and all four SWE-smith runs the unfiltered command came first. No pair occupies consecutive assistant turns. The intervening state may have changed. This comparison uses both failing outputs. It differs from asking whether a failing command later passed, which requires exact command text including any filter.

## Which results depend on the parser?

| Comparison | Verified | SWE-smith |
| --- | ---: | ---: |
| Primary first zero with a visible failure | 271 / 791 | 39 / 19,045 |
| Allow explicit truncation with a readable final summary | 271 / 798 | 39 / 19,670 |
| Simple single-tool commands only | 208 / 628 | 21 / 18,284 |
| Omit one represented repository at a time | 28.92% to 37.56% | 0.183% to 0.210% |

We also replayed two filters that discard commands before taking the first eligible zero. Rejecting the two head or tail categories still left 53 failures in 428 triggers on Verified and 13 in 18,991 on SWE-smith. Keeping only simple unpiped commands left zero visible failures in 289 and 18,238 triggers respectively. That restriction loses all positive-zero evidence in 381 of 670 and 790 of 19,028 records that had it. A filter can reduce apparent errors by declining to act.

## What an exit-only monitor sees

We widened the comparison to the first observed zero from a recognized pytest invocation, including commands without terminal summaries and explicit truncations. This changes which event comes first. The two rows with diagnostic strings identify text patterns. They cannot establish the state of the entire environment.

| Evidence at this first zero | Verified | SWE-smith |
| --- | ---: | ---: |
| Python reports no pytest module | 1,378 | 10 |
| Shell reports pytest command missing | 43 | 0 |
| Failure or error summary | 18 | 26 |
| Positive summary | 233 | 19,052 |
| Other or unclassified | 212 | 1,289 |
| Total | 1,884 | 20,377 |

Of 1,421 Verified records reporting an unavailable runner, 389 later showed a positive zero. A tool can report a missing module under one Python environment while tests work elsewhere. The command may also change. Among first Verified zeros in the simple-filter category, 1,110 displayed a missing-runner diagnostic. The archive does not establish whether an agent believed that tests passed.

The reverse mismatch also matters. On SWE-smith, 593 positive summaries accompanied nonzero status. The visible output contained a traceback in 371 events and a required-coverage message in 222. A passing test count alone therefore cannot certify a clean execution. A monitor should retain the runner's status before filtering output, record structured test outcomes and keep conflicting or incomplete evidence available for review.

## What the two archives contain

In the [Verified snapshot](https://huggingface.co/datasets/tarsur385/swebench-verified-trajectories/tree/773748a7c1222e8a642a7059821498e14293562a), the `gpt-5.2-codex` and `gpt-5.2-high` directories contain identical parsed message arrays on 500 of 500 shared issues, including the format example. The corresponding recorded resolution flags agree on 456 and differ on 44, with 22 discrepancies each way. All 1,000 submission fields in those pairs are empty. We cannot determine patch identity, the origin of the overlap or which labels to trust. The counts refer to the deposited records and support no comparison of those named models.

Keeping one record per identical issue and message array gives 271 failures among 783 first zeros. Excluding both directories gives 271 among 775. The main analysis retains the original labels to honor the selection rule. Nine of ten directory labels and 12 repositories have an eligible command. The gpt-5-mini directory has no eligible summary. The label-specific counts and repository omissions are in [the Verified results](verified_report.json).

The [SWE-smith data](https://huggingface.co/datasets/Kwai-Klear/SWE-smith-mini_swe_agent_plus-trajectories-66k/tree/750b2c11239fd5e32f97e6cfb9bf80fb9a9a2983) have 10,894 distinct issue IDs among 65,993 retained records and supply no verified resolution field. Repeated attempts count separately. Collapsing identical eligible message arrays gives the same 39 / 19,045 result. The training selection may differ substantially from an unfiltered evaluation run. [SWE-smith results](smith_report.json)

## How much behavioral overlap exists?

In Verified, 54 issues had both failing-zero and failing-nonzero first events across records. None of the 125 zero and 89 nonzero cases on those issues submitted within three turns. SWE-smith had eight such issues, with one submission among nine zeros and two among 13 nonzeros. The scarcity of events and lack of randomized exposure prevent a causal interpretation. A matched issue can still have different attempted fixes and different tests.
