# External checker replay and field evidence, December 23, 2026

This is a follow-up after seeing the eight-task study, its field archive totals and prior reports that some MBPP examples have problems. It is exploratory. We wrote the following plan before computing these replay outcomes. This local plan alone does not establish prospective registration.

## Native tests

Use Google's [Mostly Basic Python Problems](https://github.com/google-research/google-research/tree/f46ca8374b4cddef97ca4208ad986049d74d296a/mbpp) at revision f46ca8374b4cddef97ca4208ad986049d74d296a. Include every task in the official test split (11 through 510) in the original and edited releases. Keep the intersection for paired descriptions. Do not substitute challenge tests or apply our five-point rule. Check the releases' own supplied solutions against their own test lists with their own setup code or imports, in a fresh Python 3.12 process per task, under two fixed hash seeds (0 and 1). Run in a network-disabled disposable container. Report passes, failed assertions, syntax errors, other runtime errors, unavailable dependencies, timeouts and any changes across seeds. Preserve any failures in the denominator. Check how results depend on running individual tests independently. For a failed case on a paired ID, compare changes in tests, solution, and setup, without treating edits as randomized.

Look for a strict contradiction separately. Search for equal calls to the same function with the same literal arguments required to return incompatible built-in values by exact equality. This only covers deterministic functions with ordinary value semantics. A failing supplied solution, an environment mismatch, or a missed search proves no impossibility. Do not generalize a finding in MBPP to real agent trajectories or any specific official leaderboard.

## Field inventory

Use only the recorded defect descriptions, contexts and trajectory metadata already present in this repository at 877d9d7. Do not use coding labels or audit data. Count unique records, collapse identical normalized descriptions and check task-level concentration. Screen for references to impossible targets, benchmark solutions failing, or plausible false rejections. Distinguish documented threshold arithmetic from narrative reports. Check non-agent reference and negative controls against recorded rewards. Use conservative task-level summaries to avoid treating copies as independent. Do not infer that these records sample benchmark failures at random or that a failing reference rules out all solutions.

Report only aggregates and methods for the field archive. Keep raw data, private identifiers and examples out of new artifacts. Any work beyond these checks is exploratory.
