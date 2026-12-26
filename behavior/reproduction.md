# Reproduce the behavioral comparisons

From the repository root or the bundle's `extension/` directory, run the offline check with Python 3.12 or 3.13. It uses only the standard library. Keep assertions enabled.

```sh
python3 -B -m behavior.reproduce
```

The source rebuild requires Git, curl and PyArrow. We used Python 3.12.12, PyArrow 27.0.0 and pytest 9.2.0. Run in a writable copy with several GB free.

```sh
python3 -m venv .behavior-env
.behavior-env/bin/python3 -m pip install pyarrow==27.0.0 pytest==9.2.0
.behavior-env/bin/python3 -B -m behavior.reproduce --fetch
.behavior-env/bin/python3 -B -m behavior.reproduce --cached
.behavior-env/bin/python3 -B -m pytest -q -p no:cacheprovider behavior
```

The verifier compares integer counts exactly and floating-point values within 1e-12. It reads archived commands as text. It never runs those commands, loads model weights or requests inference. The [separate source check](../feedback/reproduction.md) covers the two earlier comparisons.

## Provenance

* The [SWE-smith archive](https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories/tree/08e109b4a59eaeebf80e4675cd125d42e7ac99a4) supplies the eight tool shards and the first shard each of ticks and XML. [Source hashes](source.json) fix all ten downloads and the three example issues. We use the files at this revision. The [paper](https://arxiv.org/abs/2504.21798) describes an earlier training experiment. Its training counts are not our denominators.
* The [Live-SWE-agent releases](https://huggingface.co/livesweagent) and [paper](https://arxiv.org/abs/2511.13646) identify the second project. [Repository names and revisions](live_sources.json) fix all eight trees. Git reads blobs without checkout. Two smaller Git LFS payloads are checked against their SHA-256 pointers. We excluded the first trajectory in each tree after reading it for syntax. A third LFS object, Sonnet Verified issue sphinx-doc__sphinx-9320, was 1,779,143,231 bytes. We inspected its retry-error header and partial content, stopped the full download and treated that record as missing. The [sensitivity analysis](forecast.md) allows every possible cell for it. This size exclusion was unplanned.
* The selected trees contained 3,500 Verified and 731 Pro histories. After exclusions, 3,492 and 730 remained. No duplicate issue and message digest remained to remove. Of those, 476 and 71 met the primary criterion. The test-user subset is highly selected. Pro's 71 records come from just three repositories. Treat the other histories as outside the comparison.
* The archives share benchmark problems with earlier research. In particular the two Verified collections can share issues and the two SWE-smith collections can share generated tasks. No claim requires disjoint benchmark problems or independent sampling of every trajectory.

## What is counted

[Extraction](extract.py) decodes tool calls, XML actions or fenced commands. In the primary SWE-smith files, 14,977 retained histories used XML and 9,112 used structured calls. No two retained histories shared both issue and message digest. The parser could not classify 956 of 760,958 assistant turns. The primary files contained 3,305 passing and 2,906 failing summary events. We discarded 819 clipped, 572 unrecognized, 173 complex and 16 neutral test events. These counts precede the first-event restriction.

[Live extraction](live.py) requires one fenced bash block followed by a readable return-code wrapper. It uses the [earlier parser](../feedback/parser.py) for simple commands and summaries. We count an explicit submission request even if it fails. The tool detector looks for submit, the bash detector for the harness sentinel. A missing or malformed action consumes an assistant turn and can conceal an event. A test filename alone, a narrative statement of success and a zero return code alone never qualify. An identical command matches the stripped text including arguments. A different working directory or changed test suite can change its meaning.

[Comparison code](analysis.py) counts each landmark once per history. If fewer than the required turns remain, success is observed when the event occurred. Otherwise we censor an incomplete window, except when submission ended the opportunity for a prior write or rerun. For matching, each group with both results receives weight n_positive times n_failure divided by their sum. A group without overlap contributes zero. In Live-SWE-agent the same-issue comparison spans models since each configuration gives at most one record per issue. The [follow-up](followup.py) identifies literal relative Python paths, ignores a small list of flags and strips pytest node suffixes. It abstains on directories, absolute paths, parent traversal and unsupported options.

## Compact data

The [SWE-smith file](smith.json) retains issue and trajectory digest lists for overlap checks. Eligible rows contain model, repository, issue digest, history digest, recorded resolution, total turns, lists of submission, review, write, removal and pytest turns, encoding, trajectory digest and events. Events contain turn, signal and command digest. Resolution belongs to the archived final run only. A recorded write or removal command can fail.

The [Live file](live.json) contains repository, issue digest, history digest, total turns, submission turns, test calls and events. Calls contain turn, command digest and path digests. Events add the command class and return code after the turn, signal and command digest. Turn indices start at one. A signal of p means pass and f means failure or error. In both reports, arrays under p and f give the number with the outcome, the number observed and the number censored. No patches, command bodies or model messages are included.

The two resampling streams use seeds 8213 and 8214. Each uses 4,000 draws and retains order statistics 101 and 3,900 when all draws contain both signals. The analysis reports the number of usable draws. The [tests](test_behavior.py) check every eligible Live submission and repeat window, the source probabilities, file rules, incomplete horizons, matching weights and the forecast identity across small binary tables.
