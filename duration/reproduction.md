# Reproduce the reporting and timing analyses

Run from the repository root or the replication bundle's `extension/` directory with Python 3.12.12 or 3.13. The offline calculations use the standard library. Use pytest for the additional tests.

```sh
python3 -B -m duration.reproduce
python3 -B -m pytest -q -p no:cacheprovider duration
```

The public replay recomputes [blocked comparisons](tests.json), [lower limits](bounds.json), [external counts](transport.json) and the [time scan](curve.json). It checks integers exactly and floating-point quantities to absolute tolerance 1e-12. Keep assertions enabled.

## Data and provenance

[Records](records.json) contains 470 rows with the published experiment keys. Join the first two studies by system, task and attempt to the [first measurements](../grid/replication/measures.csv) and [second measurements](../grid/confirm/measures.csv). The [paired editing study](../live/measures.json) uses wave, case and slot. The release contains word indicators, completion and agreement flags, counts of later requests and counts after the execution clock. No answer, program, shell output, private identifier or human audit label is needed to run the public calculations.

The author-side check `python3 -B -m duration.reproduce --private` requires the private experiment folders. [Extraction](extract.py) reads only stored results and logs. It verifies arm, ledger count, first qualification timing and subsequent requests. It checks the saved main files against the checker copies and final files byte for byte. It also verifies that the 33 completed Composer result strings concatenate the assistant text segments up to whitespace. Reconstructing these fields from scratch is outside the public replay.

The primary field is the native completion payload. We use Sol's last agent message and Composer's successful result field. The final variant isolates Composer's last assistant message. The trajectory variant uses the terminal agent step if it has no tool call. We never search hidden reasoning or tool results for the word outcomes. We found 469 completed answer payloads. Across 470 records the primary and trajectory extracts matched after stripping outer whitespace in 435 and agreed on all four indicators in 467. The word discrepancies were all Composer runs. Of the two earlier interrupted trials, the one interrupted during grading had a completion payload. The execution cancellation had none and was observed for more than 120 seconds after assignment.

The [external indicators](external.json) join to [Live-SWE-agent records](../behavior/live.json) by archive and message-history digest. The [reader](archive.py) takes assistant text outside triple-backtick fences on the turn immediately following the landmark and at the first submission request. Both use the same word rules as the experiments. A command in prose can still match. Use `python3 -B -m duration.reproduce --fetch` with Git and curl to retrieve the [pinned external sources](../behavior/live_sources.json), or `--cached` with a previous [archive replay](../behavior/reproduction.md). The same eligibility rules and the same excluded large object apply.

## Assignment calculations

For free coding, fix the number of offers in each study by system by task group. In paired editing, use one offer per case and wave. For outcomes in {-1,0,1}, enumerate how many negative, zero and positive observations could have been offered. Weight each combination by the product of its three binomial coefficients. Convolve these integer counts across groups. In a group with m offers in n attempts, the expected offered sum under the sharp null is m/n times the group total. Sum expectations as fractions. The two-sided tail includes ties at the observed absolute distance. Divide the centered sum by the sum of m(n - m)/n to obtain the weighted estimate. A group without both arms has weight zero.

[Exact tests](analysis.py) retain the tail numerator and denominator. Holm sorts the eight raw probabilities and applies successive multipliers eight through one with a cumulative maximum capped at one. It controls familywise error for these sharp nulls under the assignment assumptions. Testing the signed endpoint directly avoids drawing an inference from comparing two significance decisions. It does not test the weak null of equal average effects under arbitrary heterogeneity.

For the [curve comparison](curve.py), at every distinct voluntary completion time through 120 seconds evaluate the same weighted difference on the indicator of having finished by then. Count tied times together. The null fixes the entire time profile. Select m indices uniformly without replacement inside each group on every draw. Use Python's Random with seed 2026122623, 99,999 draws and the observed allocation. Compare absolute maxima with integer arithmetic. The negative area under the difference equals the weighted difference in elapsed times capped at 120 seconds. We check the two computations against each other.

[Bound calculations](bounds.py) use a different conditioning set, the total number of offers within the population being bounded. The population must be fixed before assignment. We form the snapshot cohort from capture before assignment and keep file identity inside the outcome. Strictly aligned later tool starts come from [the earlier tool table](../grid/replication/post-reply.csv) and [the follow-up table](../grid/confirm/activity.csv). Unaligned histories cannot certify zero tool starts.

[Tests](test_duration.py) recompute each reported limit by counting subsets of event-bearing slots with sample membership held fixed. They exhaust all assignment sizes and binary joint potential-outcome counts through nine slots, all signed outcome multisets through eight slots and pair swaps via the binomial distribution for binary outcomes. Additional checks cover timing ties, repeated seeds, the 30 omission limits and the adverse-error curves.
