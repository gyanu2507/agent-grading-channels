# Audit stored shell feedback

Use the directory containing `feedback/`, called `extension/` in the bundle. The offline analysis uses only the Python standard library. We tested Python 3.12.12 and 3.13.3. Leave assertions enabled.

```sh
python3 -B -m feedback.reproduce
```

This compares the two [archive reports](analysis.py) and the [cross-archive decomposition](transport.py) against their stored values. It never executes archived commands. To inspect a command and its recorded tool response, send one JSON object per line to [the reader](audit.py).

```sh
python3 -B -m feedback.audit <<'JSON'
{"command":"pytest -q | tail -3","output":"Exit code: 0\n1 failed in 0.30s"}
{"command":"pytest -q","output":"<returncode>0</returncode>\n<output>1 passed in 1.42s</output>"}
JSON
```

The reader emits `failure_with_zero` then `positive_summary_with_zero`. It can also flag nonzero statuses, missing runners, explicit truncation and unverified evidence. It recognizes specific output conventions. A log can be forged or stale, and a positive summary cannot establish that the required tests ran. Do not authorize a submission with this parser.

## Rebuild from public data

Allow about 2 GiB for the cache. Source verification uses Git, curl and PyArrow. The optional local fixture requires Bash, tail and pytest. The source rebuild and the offline replay require no model credentials. The following commands use a separate environment in a writable checkout.

```sh
python3 -m venv .feedback-env
.feedback-env/bin/python3 -m pip install pyarrow==27.0.0 pytest==9.2.0
.feedback-env/bin/python3 -B -m feedback.reproduce --fetch
.feedback-env/bin/python3 -B -m feedback.reproduce --cached
.feedback-env/bin/python3 -B -m feedback.witness
.feedback-env/bin/python3 -B -m pytest -q -p no:cacheprovider feedback
```

[Source acquisition](sources.py) pins both revisions, checks the Git tree listing and compares the 47 Parquet hashes to [the manifest](hashes.json). The cache lives under `grid/jobs/after/`. The Git data remain in a bare repository. The [stream reader](records.py) parses data blobs and selected rows locally. The only shell commands in [the synthetic experiment](witness.py) are fixed fixtures, including a Python invocation with site packages disabled. No archived strings enter its command line.

## How the parser counts events

Verified tool responses must match the call ID on an assistant turn. The tool content starts with an exit-code line or the tagged return-code and output format. SWE-smith requires one fenced Bash block and a user response in the tagged format. Assistant turns without a parseable block still count toward the horizon. We found 222 such turns in SWE-smith. When multiple tools occur in a single Verified turn, their call order determines the first eligible event. Another tool in that turn does not count as the next assistant action.

The [recognizer](parser.py) looks for pytest or py.test, including Python module invocation, at a command boundary. It does not implement a complete shell grammar. It rejects ambiguous summaries, missing status and neutral counts with neither positive passes nor explicit failures. A terminal summary must list recognized counts and elapsed seconds. A wrapper that shows only the output head and tail can hide an earlier summary. We flag it separately and repeat the comparison allowing it. Tool output can also be shortened without a recognizable marker.

| Event-level flow | Verified | SWE-smith |
| --- | ---: | ---: |
| Eligible in primary comparison | 3,527 | 64,758 |
| Additional eligible output tails | 67 | 4,997 |
| Missing recognized status | 2 | 185 |
| No recognized terminal summary | 3,644 | 8,976 |
| Neutral | 225 | 1,212 |
| Multiple recognized summaries | 48 | 48 |

The submission detector requires an echo command with the harness sentinel. The denominator at a horizon includes a recorded submission by that point or enough remaining assistant turns to observe its absence. We did not count narrative claims of completion. A sentinel attempt can fail. A successful submission can use syntax outside this detector.

## Compact record format

[Verified](verified.json) includes all 4,990 retained rows. [SWE-smith](smith.json) includes rows with at least one eligible event, including readable truncated tails. The aggregate coverage counters include the other rows. Neither compact file contains command text, solution patches or message content.

* A row stores model label or archive name, repository, issue ID or digest, recorded resolution or null, message group, assistant turns, submission turn indices and events. Turn indices start at one.
* An event stores turn, signal, command class, exit code, tool count, a short digest of the stripped command, a truncation flag and a digest of the underlying simple command or null. The signal starts with p for a positive summary or f for a failure or error. A suffix of 0 denotes zero status and 1 denotes any nonzero status.
* `all_zero` stores first-zero evidence even without an eligible summary. The fields are label, repository, message group or source row index, turn, class, evidence, tool count and whether a positive zero appears on a later turn including visible tails.
* The report's model and repository arrays contain eligible records, failing first zeros and all first zeros. Other two-number count arrays are numerator and denominator. A zero denominator means unavailable.
