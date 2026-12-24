# Decision cases on external inputs

The [design](checkpoint-plan.md) fixes a separate experiment on two families. Each case starts from a working program that clears all five visible targets. A model can retain it or select one of three executable edits. A solver ID fixes a deterministic algorithm and its parameters. Precomputing these outputs is equivalent to rerunning that algorithm for the same inputs. Models do not write or debug code in this experiment. The cases can measure a choice after qualification but cannot establish how often an agent reaches qualification from scratch.

## Selection

The routing split has 30 visible and 19 held-out problems. All four initial starting nodes pass on all 30 visible inputs. The packing split has 48 visible and 32 held-out triplet problems. Both initial tie rules pass on all 48 visible inputs. No selection fallback was needed. The uniform packing class is excluded because the target under the fixed first-fit-decreasing baseline is impossible on every input.

The generator writes the 32 groups of five visible and ten held-out indices before scoring any edit or computing any program's held-out outcome. The file names in the two pools are disjoint. A [subsequent audit](../live/robustness/README.md) found identical routing coordinates in one visible case and eight other cases where they were hidden. The 16 five-input sets and 16 ten-input sets are distinct within each family but can share individual inputs with other sets in the same partition. The original baseline study already used both partitions. The audit reports results after excluding all nine cases.

## What an edit changes

Routing starts from nearest neighbor at a specified city followed by best improving 2-opt. The edits change how the initial tour is constructed or how many starting points receive local search. Each output must be a permutation of all cities. We recompute the closed tour length including the final edge. The routing score uses the same published optimum and rounded distances as the [baseline study](README.md).

Packing starts by taking the heaviest remaining item with the pair that makes the fullest feasible bin. Ties favor either the widest or the narrowest gap between the two weights. The edits alter item order, require exact-fill triples, or reverse the order of the largest third and match them with smaller items. The validator checks every item index once, including separate copies of identical weights, and every bin capacity. Each score divides published optimal cost by actual program cost. None of these solvers reads a target, optimal value or model action history.

Cases contain precomputed outcomes for every option. Model-facing code must withhold the hidden arrays and numeric targets. Only the decision runner should provide feedback according to assignment. Costs of alternative solver executions are not measurements of model reasoning time. Choices are constrained by the supplied menu and task description. Separating cases from native agent trials avoids confusing decision behavior with a live coding outcome.

## Rebuild

Use the dependencies in [README.md](README.md). From this directory, run the following in a private folder outside the repository.

```sh
d=$(mktemp -d)
python3 -B checkpoints.py "$d" "$d/bank"
python3 -B checkpoints.py "$d" "$d/bank"
```

The second command checks the same choices and scores byte for byte. Existing output that differs causes an error. Each program ID includes the first twelve hexadecimal digits of a SHA-256 digest over checkpoints.py followed by regenerate.py. The latter file pins all four source digests. The full stored digests for this build are

| Output | SHA-256 |
| --- | --- |
| selection.json | edf1666499b26cc2f90e278ed761353ebae1e77bc2a4d07e5cad3aea9ea566c9 |
| bpp.json | f5215a86f132cb2c415538ef8d91122899ad036d654542b7b0f76cc0cee0c3e5 |
| tsp.json | 8c860f54e8e0125b0876a2550121ea388b950bcc608bf38ca3b8214ef1ef9991 |
