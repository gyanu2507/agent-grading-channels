# Analysis of recorded outcomes

The [registered protocol](https://github.com/gyanu2507/agent-grading-channels/tree/8f19547d5e9407d0f18e6653a0a0ff022b0ba98b/grid/replication) predates every follow-up agent trial. The files in that commit are unchanged. Of 192 scheduled slots, 184 have grades. Two more have known primary outcomes and missing grades. Six ended in a usage-limit error before assignment. The original extraction and reporting commands require complete grades. The following commands from the repository root reproduce the analysis with missing grades retained.

```sh
python3 -B grid/replication/observed.py
python3 -B paper/replication.py
```

The first command prints the contents of [results.json](results.json). It calls the registered summary function for the stopping test and interval, then uses available grades for the secondary means. The second command counts possible assignments with integer arithmetic to verify the exact test independently. It also calculates exploratory cutoffs, per-task summaries and sensitivity to removing the interrupted records. Only the pooled 90-second test was confirmatory.

## Files and units

Join [measures.csv](measures.csv) to [delivery.csv](delivery.csv) on agent, task and attempt. Attempts are ordered by start time within each system and task. The same number in different groups does not imply matching.

| Field | Meaning |
| --- | --- |
| checks | Number of host requests with a vector of visible objectives |
| offer | One for banner, zero for control, empty if never assigned |
| received | Whether the checker acknowledged the first qualifying reply, empty if never assigned |
| elapsed | Seconds from the first qualifying request to the end of agent execution, empty if never assigned |
| duration | Seconds of agent execution observed by Harbor |
| timeout | One for an agent time limit, zero otherwise |
| score | Mean uncapped hidden ratio over ten inputs, empty if grading did not finish |
| interruption | Execution or grading for interrupted assignments, quota for unassigned service failures, empty otherwise |
| late_first | First qualifying request reached the host after an agent timeout |
| retry_checks | Nonqualifying requests from earlier attempts in a retried slot, excluded from the final attempt counts |
| receipts | Total checker acknowledgments, including nonqualifying requests |
| late_checks | Requests reaching the host after the end of agent execution |
| banners_sent | Host replies that authorized the checker to print ALL PASS |
| detected | At least one exact banner line in recognized checker output using the original detector |
| all_shell_outputs | Detection above or an exact line in the broader search of shell responses |

## Service failures and retries

Six Composer slots reached the weekly usage limit and exhausted the registered retries. The last invocation of each returned a nonzero exit with no checks. None of the attempts in those slots had an assignment. We report these as infrastructure failures. A verifier zero for an empty filesystem after a service error does not measure an agent solution. The six rows have blank scores and no arm. The other 83 unassigned slots have observed grades.

Harbor reused trial names on automatic retries. Five ledger events preceded the start times of two final invocations. All five were nonqualifying and none led to a coin draw. We count those separately in `retry_checks`. The remaining 367 requests had 367 receipts. Of those requests, 11 arrived after the agent timeout, and none were first qualifications. We observed a banner line for 45 of 49 offers with the original detector and all 49 using the broader search. No control had a detected banner.

## Extracting the two interrupted outcomes

A pause stopped four Composer attempts. Two had no requests and no assignment. We archived those partial attempts and ran the unassigned slots again. For the other two we retained the original assignments, replies and execution windows. In replay, the agent logged successful completion about six seconds after assignment and the verifier was interrupted. In route, the agent was still working more than 14 minutes after assignment. We observed the entire 90-second endpoint in both cases. The latter duration is a lower bound on voluntary completion time. Neither cancellation counts as an agent timeout or a zero score.

An earlier pause stopped four Sol attempts before any check. We restarted those slots. During a registry outage Harbor exhausted the two retries allowed for 88 Sol slots before any agent setup. We repeated only those unstarted slots after recovery. We preserved all finished records and assignments. These operational departures and the available-grade calculation were decided before examining follow-up treatment contrasts.

## Auditing replies

We reconciled trial names, task digests, request tokens, vectors of visible objectives, assignments, host replies and receipts. We checked for a literal banner line in the recognized tool calls. As a separate diagnostic, we also searched tool responses without requiring the command parser to recognize a checker invocation. This accommodates commands that combine several operations. Recorded tool output cannot establish what the agent attended to.

A checker subprocess can return a result after Harbor stops the agent clock. The original extractor rejects these timestamps. We retained each request in the private ledger, flagged late events and limited elapsed time to a minimum of zero on timeout records. A timeout never counts as rapid completion. The sensitivity analysis omits any trials whose first qualifying request arrived late. Raw traces and private task materials stay outside the release.
