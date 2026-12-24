# Reproduce the six analyses

Run these commands from the repository root or the extension directory in the research archive. Use Python 3.12 or 3.13 with assertions enabled. The study scripts need only the standard library and curl for downloads. They make no model calls.

```sh
python3 -B -m joint.reproduce
python3 -B -m joint.reproduce --fetch
python3 -B -m joint.reproduce --cached
python3 -B -m pytest -q -p no:cacheprovider joint
```

The first command needs no network. It rebuilds the conditional distributions, ranking simulations, repair tables and generated controls. It also checks [the independent results](independent.json) for 800 matched, 208 development and 56 held-out groups at both quorums. It uses the existing three compression lower bounds. It does not repeat their search. For the two fixed leaderboard partitions it recomputes the grouped scores, strict pair reversals, new ties and leaders with sets instead of packed integers. It independently enumerates common-program repairs at 320 moves.

The second command also downloads the [Google inputs and checker sources](sources.json), the required [optimization inputs](../calibration/sources.json) and [SWE-bench reports](../extensions/hashes.json) under grid/jobs. It checks file digests before analysis. The Git tree supplies paths for the pinned experiments revision. Each report is checked against its existing digest. Native grading executes only selected classes and functions extracted from the pinned checker files. No benchmark submission code runs. The third command repeats the source checks using these caches offline. The last command requires pytest.

The independent raw replay reconstructs baselines, reruns the two deterministic local search algorithms and verifies all 107,520 proposals through exact agreement on accepted steps and saved costs. It checks the warehouse dual prices and assignment permutations, and uses published scheduling optima for negative decisions. The original implementation instead searches backward to reject scheduling targets. Both use the same pinned public files. The second implementation imports no analysis module from this project. The [earlier source replay](../calibration/reproduction.md) documents the original checks.

The Open LLM Leaderboard detail archives we tried required access. We did not use them or impute missing scores. The IFEval analysis uses a single archived response file from Google. The ranking study uses the separately pinned SWE-bench archives. Results on those issues cannot establish model ranking effects on IFEval.
