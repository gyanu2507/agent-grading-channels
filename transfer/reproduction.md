# Replay instructions

Use Python 3.12 or 3.13 from the repository root or the archive's extension folder. No command calls a model. Leave assertions enabled.

## Offline

```sh
python3 -B -m transfer.reproduce
python3 -B -m pytest -q -p no:cacheprovider transfer
```

The first command uses the standard library. It recomputes the translated-file counts, rank comparisons, partial repair bounds, mixed grader choices and allocations from released records. It cannot check the external responses or construct the witnesses without the upstream files. The second needs pytest. Tests include independent enumeration on small rank problems, malformed inputs, non-ASCII punctuation and verification of the particular reversal.

## Source replay

Use an isolated environment with DuckDB for Parquet and curl for HTTPS downloads. The source replay was tested with DuckDB 2.0.1 on Python 3.12.

```sh
python3 -m venv /tmp/transfer-venv
/tmp/transfer-venv/bin/python3 -m pip install duckdb==2.0.1
/tmp/transfer-venv/bin/python3 -B -m transfer.reproduce --fetch
/tmp/transfer-venv/bin/python3 -B -m transfer.reproduce --cached
```

The first replay downloads the 350 [frozen files](urls.txt) and the additional evaluator sources under grid/jobs. The second uses the local cache without accessing the network. Sources are pinned by [payload hashes](hashes.json), [Google hashes](../joint/sources.json), the [older Google file digest](sources.py), [EuroEval hashes](euro.json) and [IFEval++ hashes](pp.json). A digest mismatch stops execution. We distribute derived records only. Publicly hosted files can move or become restricted. See [MultiIFEval's dataset card](https://huggingface.co/datasets/danish-foundation-models/multi-ifeval) for attribution and reuse conditions.

The replay executes selected syntax trees from pinned checker code. It never imports language detectors, pretrained tokenizers or model runners. [archives.py](archives.py) skips five checker classes and replaces the regular-expression word counter with the same Python word pattern. The raw replay enumerates letter substitution on key 1129. [synthesis.py](synthesis.py) builds mechanical examples and compares a digest over the key, decision and witness for every supported record. [euro.py](euro.py) loads just three registered checks and the instruction aggregation method, bypassing unused NLTK initialization. A Python syntax warning about an escaped asterisk comes from an upstream IFEval++ docstring. No generated result depends on that string.

[translation.py](translation.py) checks the file and conflict totals using a second SQL query. [stability.py](stability.py) computes the pair bounds and all common repairs. [schedules.py](schedules.py) regenerates the 40,000 deterministic swap proposals, verifies online allocation and compares the hindsight budget rule with subset enumeration. The [time-stamped protocol](protocol.md) fixes the primary comparisons. The English historical comparison and the mixed-version tests were added after inspecting matching failures.

## Check a new JSONL file

```sh
python3 -B transfer/prefix_audit.py grid/jobs/joint/input_data.jsonl --fail-on-conflict
```

The scanner needs only Python. It emits one record per input. On the Google file it finds two comma conflicts and returns status 1 with this flag. `core` gives zero-based instruction positions. `comma_offset` refers to the trimmed required prefix. A witness gives the suffix to append. The tool assumes valid IFEval keyword arguments and Google-style repetition, title and comma semantics. It declines to certify feasibility with unsupported added constraints. It does not screen other contradictions.

The [missing-data calculation](missing.py) uses 385 prompts shared across the Google releases. In partial.json, null means missing, a binary value on a conflict is the gain under the suffix policy, and any other binary value is the unchanged grade. Each bounds.json interval records the minimum and maximum original score followed by minimum and maximum gain. Its separate missing-as-failure comparison is one possible scoring policy. The tests check the interval algebra against 50,625 small combinations of bounds and compare the 27 complete records to both earlier analyses.
