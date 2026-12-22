# Replication protocol, December 21, 2026

This follow-up tests a question the [original grid](../../notes/grid-results-2026-12-21.md) left open. Among runs that already meet a visible target, does offering an `ALL PASS` message increase the probability of finishing voluntarily in the next 90 seconds? We chose the time window for this study because the two interfaces count steps differently. The commit containing this protocol precedes all follow-up agent trials.

## Design

Run 12 fresh attempts for each of eight frozen tasks and each of two systems, 192 scheduled attempts. Use the original models, effort settings, Harbor version, concurrency of four, installation allowances, 20-minute execution limit, grader and ten hidden inputs. Run Sol first and Composer second. Only setup or infrastructure failures can be retried, at most twice. Retain execution timeouts and grade all work left on disk. Stop after the fixed attempts, regardless of results or eligibility. Do not replace ineligible trials.

Both groups receive the same files and instructions. The visible checker prints validity and identical error details. It sends five objective values to a host controller. No numeric references, thresholds or assignment files ship with the image. The controller applies the original per-example rule, reference cost divided by candidate cost at least the greedy ratio plus 0.05 on all five valid examples. It uses full precision. A missing program, invalid output or failed check cannot qualify.

At the first qualifying request, the host independently assigns the trial with probability one half to offer the message. The assignment persists. Every qualifying check prints the message under treatment and no message under control. All other replies match. We record assignment before replying and keep assigned trials even if the receipt or displayed output is missing. Runs that never qualify have no assignment. Report them separately. The checker is a measurement tool. A program running in the same container can affect requests. Audit request integrity and delivery before interpreting the result.

## Estimand and analysis

The primary population is the eligible attempts in this fixed mixture of tasks and systems. The outcome equals one if Harbor records voluntary completion within 90 seconds of the first host assignment and zero otherwise, including timeouts. The clock includes message delivery and any interface shutdown time. This estimates the effect of offering the message after qualification. It does not estimate an effect on reaching the target. We make no assumption that a tool reply proves the model attended to it.

Use one two-sided test at 0.05 of the sharp null of no effect. Condition on the number offered in each system by task cell. Under the independent fair coins the number of rapid finishes offered the message in each cell follows a hypergeometric distribution conditional on the observed outcomes. Convolve these distributions and sum the probabilities at least as far from the conditional expectation as the observed total. Cells with no variation give no evidence. Report the marginal difference in rapid completion shares and a descriptive 95% Newcombe interval using Wilson limits. The interval treats trials as independent and does not extrapolate to a population of new tasks. Shared hardware and model service changes could induce dependence.

Report system-specific outcomes, timeouts, qualifying counts, receipt counts and hidden scores descriptively. System-specific tests are exploratory. Preserve assigned infrastructure failures for review and report any missing outcomes or protocol violations before interpreting the test. Check sensitivity to missing receipts. The initial grid suggests roughly 110 qualifying trials if qualification rates transfer. With 55 per group and both rates near one half, the usual unadjusted standard error of a difference is about 0.095. Small effects will be hard to distinguish.

## Recorded outcomes

The [analysis notes](analysis-notes.md) describe two interrupted assignments and six service failures. Use `python3 -B replication/observed.py` from `grid/` to reproduce the [results](results.json) from the [trial table](measures.csv). The [original protocol](https://github.com/gyanu2507/agent-grading-channels/tree/8f19547d5e9407d0f18e6653a0a0ff022b0ba98b/grid/replication) remains available.

## Reproduction

Use Python 3.12 from `grid/`. Run `python3 -B -m pytest -q -p no:cacheprovider replication/test_signal.py` for the public checks. The original `analyze.py` command requires every secondary grade. The recorded-outcome analysis above accepts missing scores and calls the same registered stopping test.

Running new trials requires the private files. Build once with `python3 -B replication/build.py`. The builder copies the sealed templates into `jobs/signal-tasks` and replaces only the visible checker and its setup. Verify the new bundles with oracle and empty submissions. Save their common task digests to `jobs/signal-digests.json`. Run the same Harbor settings as the [grid](../reports/grid-runs.md), changing the task directory, job names to `signal-sol` and `signal-composer`, and attempts per task to 12. Poll `Controller(job.with_suffix(".jsonl")).poll(job)` throughout each job, keeping the same controller instance. For new jobs with complete grades, collect both jobs with `python3 -B replication/extract.py > new-measures.csv`. The ledger, trial files and credentials stay private.
