# A passing test predicts a change of action. How often does it predict submission?

In archived Live-SWE-agent runs, every one of eight configurations requested submission more often after a passing pytest check than after a failing one. Two of the eight rest on very few submissions within three turns (1/103 after a pass against 0/23 after a failure, and 2/56 against 0/15). Five had none after a failure, so the opposite order was impossible there. The [table by configuration](forecast.md) has every count. All eight repeated the identical command less often after a pass. But the submission probabilities we carried over from SWE-smith made worse predictions than one constant probability on both target benchmarks.

The distinction matters for a grader deciding whether to stop an agent. Within five turns of a passing check on Verified, 199 of 380 runs issued a different pytest command before another identical check or a submission. Only 104 requested submission first. On Pro those counts were 30 and four out of 56. Stopping when tests pass would often preempt more testing. We cannot score the patch at that earlier point.

[First analysis plan](plan.md) · [Transfer plan](transfer-plan.md) · [Forecast errors](forecast.md) · [Source audit and replay](reproduction.md)

## Independent behavior and its limits

The [SWE-smith team](https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories/tree/08e109b4a59eaeebf80e4675cd125d42e7ac99a4) and the [Live-SWE-agent team](https://huggingface.co/livesweagent) generated the trajectories independently of our experiments. We analyzed their records. Neither team tested our hypothesis. Agents chose what to test, at what stage and on which code. Test outcomes reveal progress and may also change the next action. No comparison here separates those mechanisms. The [randomized message experiments](../causal/inference.md) still leave the effect of offering a pass message uncertain.

[Termination Lag](https://arxiv.org/abs/2611.14960) tracks work after the first correct patch. [Done, But Still Working](https://arxiv.org/abs/2611.22901) measures the cost and quality of stopping at earlier patches. We ask a different empirical question. If a visible test predicts a submission request in one agent system, how accurately does that probability transfer to another? We separate requesting submission, confirming it and testing something else. The forecast failure limits how a benchmark designer can use the observed association.

## First check before any submission request

Each record contributes at most one check. Passing requires a positive count of passes with no failure or error. Failure includes errors. We require one unambiguous terminal pytest summary after one simple command. We exclude pipelines and clipped output. A submission is an issued request. The window is the next three assistant turns. The denominator counts records with an observable outcome.

| Collection | After pass | After failure | Difference in percentage points |
| --- | ---: | ---: | ---: |
| SWE-smith primary files | 616/1,112 | 26/1,043 | +52.90 |
| SWE-smith ticks sample, unseen trajectory IDs | 23/33 | 0/23 | +69.70 |
| Live-SWE-agent Verified | 94/380 | 4/96 | +20.57 |
| Live-SWE-agent Pro | 2/56 | 0/15 | +3.57 |
| Earlier Kwai-Klear training archive | 2,207/16,121 | 96/3,112 | +10.61 |
| Earlier Docent Verified archive | 13/219 | 0/147 | +5.94 |

We published the [source analysis plan](plan.md) in revision `8d19c77` before counting SWE-smith outcomes. Of 24,100 primary records, we excluded 11 from example issues and found 2,156 eligible histories across 1,438 issues and 100 repositories. One failure had insufficient follow-up. Assigning it either outcome gives +52.81 to +52.91 points. The next-turn difference was +28.26 points and the five-turn difference was +60.18. The [earlier archives](../feedback/README.md) were already studied. We reapplied the plain command restriction and removed duplicate histories within issue. Never pool these rows as independent replications.

The planned XML sample supplied zero unseen trajectory IDs. All 320 eligible histories also appear in the primary files. Among 235 eligible ticks records, 179 shared identifiers with primary records despite different message text. The full ticks comparison was 73/128 versus 4/106, with one censored failure. The full XML comparison was 128/214 versus 6/106. We retained both in the [report](smith_report.json) and separated unseen IDs above.

## How much does the stage of work explain?

Within repository, model, ten-turn band and whether the editor had already been used to write, the SWE-smith submission gap was +53.57 points. This comparison retained 789 passing and 547 failing histories across 75 repositories. Leaving out one repository at a time gave +52.97 to +54.97 points. Further matching on action encoding gave +53.16. Also requiring the same issue in the original groups left only 20 histories. That comparison is too sparse to settle confounding.

We predicted fewer structured editor writes after passing. The three-turn counts were 423/1,112 versus 816/1,043, a difference of -40.20 points and -48.60 after matching. We stopped counting writes at first submission. A write can target a test or temporary file. The matched difference in the three turns **before** the check was +1.07 points. That diagnostic is incomplete because 338 failure histories and three pass histories had fewer than three preceding turns.

For a stricter comparison, start at a failure and wait for the first eligible rerun of the identical command before submission. In SWE-smith the next three turns contained a request in 116/270 after recovery versus 15/327 after another failure, with one censored recovery. The matched gap was +37.91 points. On Live-SWE-agent it was 5/27 versus 0/15 on Verified and 0/7 versus 0/2 on Pro before matching. These comparisons select agents that chose to rerun a command. Code and test contents may have changed between runs.

On Live-SWE-agent Verified the first-check difference was +23.30 points within configuration, repository and ten-turn band. Within the same issues across configurations it was +15.61. On Pro the matched difference was zero across 50 histories. When we allowed simple output filters and required a zero shell exit, the Verified counts were 111/487 versus 1/48. The +20.71 point gap fell to +6.31 after matching. A common status alone does not make the commands comparable.

## Asking to submit and confirming it

In SWE-smith a second request within three turns gave 318/1,103 after passing versus 10/1,042 after failing. The difference fell to +27.87 points. Nine and two records respectively lacked enough follow-up. In the identical-command rerun comparison, the second-request gap was only +1.62 points, with 11 censored recoveries.

Among the 1,098 eventually requesting submission after a first positive summary, 1,050 saw the review prompt, 1,050 requested submission again and six repeated it immediately. Before the second request or end of record, 1,046 issued an explicit removal command, 14 requested editor writes and three invoked pytest. Among 987 eventual requests after a first failure, the corresponding counts were 570 prompts, 882 second requests, 316 immediate repeats, 567 removals, 25 editor writes and eight pytest invocations. The review instructions explicitly ask for cleanup. These actions can overlap and do not prove successful changes.

## What agents did instead

The [transfer plan](transfer-plan.md) in revision `9224691` fixed the three-turn forecast and five-turn repeat check before target counts. On Verified, 6/380 repeated the same command after passing versus 19/96 after failing. On Pro, the counts were 8/56 versus 5/15. The difference is uncertain on Pro. A repeat counts even if another check intervenes.

We then asked which recorded action came first in five turns. This exploratory breakdown counts only simple pytest commands, including simple output filters, and explicit submission requests. Other actions may occur first.

| Panel and result | Different command first | Identical command first | Submission first | None of these |
| --- | ---: | ---: | ---: | ---: |
| Verified pass | 199 | 4 | 104 | 73 |
| Verified failure | 21 | 17 | 6 | 52 |
| Pro pass | 30 | 6 | 4 | 16 |
| Pro failure | 1 | 5 | 0 | 9 |

Flags alone can change a command. Of 199 changed commands after a Verified pass, 101 pairs named interpretable relative Python file paths on both sides. In 79 pairs the next invocation named a new file and in 76 the two lists were disjoint. On Pro these counts were seven and six of 13 comparable pairs. We cannot determine file identity across changing directories, test coverage or the motivation for another check.
