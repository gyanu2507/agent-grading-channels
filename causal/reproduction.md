# Reproducing the causal analyses

Run from the directory that contains `causal/`. In the bundle this is `extension/`. The ordinary replay uses Python 3.12 or 3.13 and the standard library. It checks the original draws and every stored action, then recomputes the policy reports, transfer results and randomization intervals. It reads public files only, never loads weights and makes no model calls.

```sh
python3 -B -m causal.reproduce
```

For the new cost calculations, run in a writable copy with curl, NumPy and pytest. We used NumPy 2.5.5 and pytest 9.2.0. The optional download is the [TSPLIB data archive](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/ALL_tsp.tar.gz). The reader verifies its digest against the [existing source pin](../external/regenerate.py) and reads members without extracting them. It caches the file at `grid/jobs/causal/fresh/tsp.tar.gz`.

```sh
python3 -m venv .causal-env
.causal-env/bin/python3 -m pip install numpy==2.5.5 pytest==9.2.0
.causal-env/bin/python3 -B -m causal.reproduce --fetch
.causal-env/bin/python3 -B -m causal.reproduce --cached
.causal-env/bin/python3 -B -m pytest -q -p no:cacheprovider causal
```

The source replay also reconstructs all 464 new problems. It compares integer counts and costs exactly and floating-point results to absolute tolerance 1e-12. Do not disable assertions. The analysis reads the experiment's public case summaries and tool counts. Verifying their extraction from the private environments is outside this replay.

## Inputs and outputs

* [Menu replay](menus.py) joins [recorded turns](../decision/actions.jsonl) and [additional scores](../decision/additional.jsonl) by model and prompt digest. It checks the original arm assignments, action labels, first-choice draws and second-choice draws where observed. For unchosen branches it regenerates the second draw from the published sampler. All 384 model-case pairs use the original option order.
* [Late feedback](late.py) evaluates the second message while holding the first fixed. [Four-part decomposition](channels.py) mixes stopping probabilities and conditional replacement distributions at both stages. Those artificial mixtures need not correspond to a prompt the models saw.
* [Message bounds](ceiling.py) optimize the terminal score separately at each state. [Retention](rollback.py) keeps the most recent visible qualifier. [Observed replay](observed.py) separately walks each stored path backwards to the first qualifying program. [Fresh payoffs](transfer.py) use the same action probabilities with new hidden grades. [Cost records](costs.json) preserve the routing source name, slice number, zero-based node indices, optimum, program costs and one optimum tour. Packing records give the seed index, optimum and costs. In both tables the last three costs are the three alternative algorithms. The preceding costs cover the starter variants in index order.
* [Rollback and stopping controls](controls.py) use the same action probabilities and all three payoff panels. [Tests](test_controls.py) check 98,816 stopping rules across 512 model-case and payoff combinations, plus 4,608 comparisons of matched rollback against a separate pass/fail calculation.
* [Generation](fresh.py) uses the [original algorithms](../external/checkpoints.py). For routing, a state is a visited subset and its last city. Extending the shortest path to each predecessor and adding the return edge gives the exact tour cost. We validate the reconstructed tour and each candidate's cost and coverage. The 3,712 sampled node positions have 33 repeated coordinate occurrences across slices, with none repeated within a slice. We also exclude all 52 affected slices. Packing uses 40 planted triples of weight 1,000. Their total weight proves that no fewer than 40 bins suffice. All 232 sorted weight multisets are distinct.
* [Free-coding inputs](free.py) join assignments with the [first](../grid/replication/post-reply.csv) and [second](../grid/confirm/activity.csv) tool tables by agent, task and attempt. [Inversion](invert.py) enumerates assignment counts for binary outcomes. [System checks](systems.py) retain both systems and their unequal trial counts.

The [policy tests](test_policies.py) check the dynamic program against 41,472 deterministic rule evaluations (81 per combination of case and payoff panel). They also exhaust small grade couplings, enumerate menu permutations on four triples and compare exact tour costs against all tours through nine cities. The [interval tests](test_invert.py) enumerate every assignment and binary table through eight slots, check interval coverage on ten slots for three arm sizes and brute-force the marginal tail calculation through 15 slots.
