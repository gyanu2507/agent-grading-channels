# Certifying a lower bound on compressed size

All three inputs are blocked under optimal references. The verified lower bound in each row is the weakest across the entire tree, rounded up to whole bytes. We stopped once the lower bounds ruled out a pass.

| Seed | Set | Greedy bytes | Largest passing cost | Proved lower bound | Best saved candidate | Leaves |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 7400343 | 69 | 117,971 | 112,072 | 112,073 | 113,141 | 1,123 |
| 7400401 | 81 | 112,631 | 106,999 | 107,000 | 111,209 | 411 |
| 7400497 | 100 | 123,663 | 117,479 | 117,480 | 121,416 | 32,416 |

These inputs occur in three different five-input sets. Of 100 sets per task, 32 in signal fitting and three in compression are blocked. The other six tasks each have 100 feasible sets. All 800 sets have a decision at five points. The [revised counts](panels.json) also give the changes at stricter margins. The proof does not resolve all other margins.

In the last 90 sets, 26 were blocked only for fitting and one only for compression. The [planned comparison](../../paper/panels/extension.md) had already treated the three cases as blocked. The one-sided binomial tail, multiplied by seven, remains 0.00000146. The proof removes uncertainty about their classification without changing the test. The lower bounds here are too small to settle whether all references no worse than greedy would also block a pass.

The [original audit](../../paper/panels/compression.md) reported three inputs whose status was uncertain. The later search uses the same generators, costs, greedy dictionary, and five-point rule. These are post hoc proofs about the inputs. They provide no new observations about agent behavior.

## How to verify

Run these commands from the project root. The first regenerates the instances and verifies the compressed proof files with a C++17 compiler. The second applies the saved bounds to the original matched sets. Use Python 3.12 or newer with assertions enabled. Reduce the worker count to limit CPU use.

```sh
python3 -B -m extensions.proofs.verify --workers 4
python3 -B -m extensions.proofs.panels | cmp - extensions/proofs/panels.json
```

The first command prints the seed and a JSON object per line for comparison with [results.json](results.json). To check one seed, add its number. The slower `--python` option replaces the C++ search with the [original integer search](../../paper/panels/codec_bound.py). It is practical for spot checks. Neither verifier uses an optimization library or network access.

## Why a certificate suffices

Write G for the greedy cost and M for the minimum. With an optimal reference the best score is one. Gaining five points over M/G therefore requires M at most floor(19 G / 20). If every branch has a lower bound strictly larger than that integer, the entire input is blocked. Integer rounding comes last. This proves a lower bound, not the exact minimum. For references between M and G the score can exceed one. Ruling out every such reference would require the stronger inequality 21 M > 20 G under the [uncapped scoring rule](../../thresholds/theory.md).

We used prices from a linear relaxation to find candidate proofs. Each group's dictionary choices are columns. The relaxation chooses a mixture per group subject to shared slot capacities. Searching each group for a cheaper column under current prices lets us add only selected columns. When the bound is weak, we branch on a slot shared by groups. The proof files contain the resulting tree and nonnegative prices. Verification needs no optimizer state, tolerances, branch heuristics or claim of convergence.

### Coverage

The gzip files contain JSON lines in preorder. An array [s, j] introduces a branch on slot s and group j. Its first subtree forbids that slot in group j. Its second forbids that slot in every other path group. Any legal dictionary either avoids the slot in group j or uses it there, in which case the other groups cannot use it. A slot left unused can appear in both subtrees. All bans accumulate down the path. The reader requires both subtrees and rejects missing and trailing records.

A leaf normally maps slot numbers to nonnegative integer prices, with zero for missing prices. Prices and costs use thousandths of a byte. The [original derivation](../../paper/panels/compression.md) explains the fixed header, trace and path terms. If H(s) bounds the largest net trace saving in a slot, subtract every H(s) initially. Then charge 9 bytes plus H(s) and the slot price for each chosen path phrase. Within each group, minimize these charges plus 15 bytes per missed label, enforcing all bans and slot collisions. Subtract the sum of all prices once. A valid dictionary pays each price at most once, and replacing its groups by separate minima can only lower the cost.

The [C++ search](groups.cpp) branches on the 16 subsets of the four phrase variants for each of eight labels. For a fixed subset it counts misses by matching the earliest available separator. Omitting undecided labels splits the path into runs. A solution on a full path restricts to feasible choices on those runs. Thus an independently optimized suffix and the cost for decided labels give a lower bound even when they ignore conflicts across the split. The checker prunes only when that lower bound cannot improve a known cost.

### Trace overlaps

One strengthened leaf has fields `prices` and `penalty`. A trace phrase consists of two hex digits. Selecting two phrases can make their individual maximum savings incompatible. We count adjacent starts only for phrases with unequal digits, so occurrences of the same phrase cannot overlap each other.

For each unordered pair of such phrases u and v let e be the number of adjacent occurrences. When both are selected, at least one occurrence per edge must go unused. One unused occurrence can cover at most two edges over all pairs. Each costs three bytes in lost savings. Thus we may subtract t times the product of their selection indicators from the upper bound on savings for any t between zero and 1.5 e bytes. For binary indicators x and y,

$$
-txy \le t-tx-ty.
$$

We reduce each phrase's individual reward by t for every incident pair and add the sum of t once to the bound on savings. We then take the best nonnegative adjusted reward per slot as H(s). The checker rebuilds the edges from the generated traces and enforces the limit for every pair. [Tests](test_proof.py) check every phrase subset on a short example, compare group minima across all ten groups of each seed and reject malformed trees.
