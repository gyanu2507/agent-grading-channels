# Reproducing the held-out audit

The commands below assume the repository root or the extension directory of the replication archive. Use Python 3.12 or later with assertions enabled. No command trains a model or calls a model service.

## Offline checks

```sh
python3 -B -m calibration.reproduce
python3 -B calibration/selftest.py
python3 -B -m pytest -q -p no:cacheprovider calibration
```

The first command recomputes the allocation, grouping, behavioral and native summaries from released records. It independently parses every arithmetic witness. The second needs only the standard library. The third requires pytest and checks small cases by enumeration. [The standalone toolkit](toolkit.md) uses the same gate.py and selftest.py.

## Check the underlying problems

```sh
python3 -B -m calibration.reproduce --fetch
```

This additionally downloads 82 [pinned files](sources.json) with curl to grid/jobs/cal24, checks SHA-256 digests, and verifies the five-point certificates and saved improvement costs. The files include the inputs, solution tables, task descriptions and evaluator sources. Existing files must match. A changed file stops the check. The archive leaves upstream source files with their publishers. Preserve the downloaded cache for later checks. The network-free command after downloading is `python3 -B -m calibration.proof | cmp - calibration/proof.json`.

The integer checker needs neither an optimizer nor a candidate generator. To search again for warehouse dual prices, use `python3 -B -m calibration.proof --find` in a scratch copy. This rewrites prices.json and requires NumPy and SciPy. Different feasible prices can certify the same decision. Discovery used SciPy 1.18.1. The published prices suffice to verify all signs.

## Rebuild all search histories and native comparisons

In a fresh environment with Python 3.13, install the optional reconstruction packages and run the complete check.

```sh
python3 -m pip install numpy==2.4.6 pandas==2.3.3 sympy==1.14.0 gymnasium==1.2.2
python3 -B -m calibration.reproduce --fetch --rebuild
```

The native replay extracts only the Game of 24 checking method and the MLAgentBench comparison function with its metric directions after checking the evaluator digests. The Gymnasium package supplies the classic control simulators. The deprecated CartPole-v0 registration produces a warning. The replay checks the saved return sequences, rounded to seven decimal places. Platform-dependent numerical differences can affect those trajectories.

## Analysis decisions

- The public protocol predates scoring. It fixes the sample and candidate budgets. The source host change, inverse permutation for nug30, tolerance for displayed warehouse optima and additional certificate searches are documented in the [study results](README.md). The posted rule and primary endpoint were unchanged.
- The family names used in seeds are warehouse, wt40, wt50 and qap. Use the file stem for warehouses and quadratic assignments, and one-based decimal instance numbers for scheduling. The two arms are calibration and challenger. The saved [move histories](streams.jsonl) record each accepted move and every 16th calibration cost. Both proposed positions for a permutation move are sampled without replacement. A challenger insertion uses the destination index after removal.
- A single task can be attainable without the restricted search finding a certificate. The random allocation comparator uses one initial batch on each input and then 15 independent uniform choices per seed. The hindsight limit uses the same batch sizes and histories. These comparisons exclude proof discovery costs.
- The [previous sample](../extensions/README.md) and [matched-set proofs](../extensions/proofs/README.md) remain separate from the held-out data. Behavioral and benchmark checks use saved records and deterministic controls. No human audit labels enter these files.
