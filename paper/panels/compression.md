# Bounds on three compression inputs

December 24 follow-up. [New certificates and a verifier](../../extensions/proofs/README.md) now rule out all three targets under optimal references. This page preserves the earlier intervals and the derivation used in both checks.

These cases remain open. Each row gives the minimum cost interval supported by the lower bound and a validated candidate. The threshold column gives the largest cost that certifies a pass is possible with an optimal reference. A lower bound above that threshold would prove impossibility. A valid solution at or below it would prove feasibility.

| Seed | Greedy bytes | Lower bound | Threshold | Candidate bytes |
| --- | ---: | ---: | ---: | ---: |
| 7400343 | 117,971 | 91,934 | 112,072 | 113,141 |
| 7400401 | 112,631 | 91,478 | 106,999 | 111,209 |
| 7400497 | 123,663 | 87,203 | 117,479 | 121,416 |

Run `python3 -B codec_bound.py` from the folder containing the script. It regenerates the inputs and checks the integer bounds without an optimizer. The three candidate dictionaries are in witnesses.jsonl. The original generator's lower bounds were 56,055, 55,980 and 55,477 bytes. This post hoc calculation narrows each interval without changing the planned conservative analysis.

## Derivation

Each literal costs two bytes. A dictionary reference costs one byte and defining a phrase of length k costs k + 1 bytes. Each slot permits one phrase. The verifier checks the specific record structure and vocabulary before applying the following argument.

1. Each of three fixed strings has a dedicated slot. One can include all three in an optimum. No other phrase crosses their outside boundaries, and using one token per occurrence saves more than the entry cost. Charge the entry count byte, the three definition costs and three tokens per line.
2. An eight-character trace costs 16 bytes as literals. A two-character phrase saves at most three bytes per nonoverlapping occurrence, less three bytes for its definition. For each slot s, let H(s) be the largest such net saving over its trace phrases or zero if larger. Subtract the sum of H from the literal trace cost. This overcredits savings because different phrases can overlap. Restore H(s) whenever a path phrase occupies that slot.
3. A path has n seven-letter labels with n + 1 separators. A path phrase covers a label and either adjacent separator. With n matches the path costs n + 2 bytes. Each unmatched label adds 15 bytes. A selected path phrase costs nine bytes to define. Combining these costs gives a lower bound before enforcing shared slots across groups.
4. The paths split into ten groups of eight labels. A label belongs to only one group. Assign a nonnegative price to each slot. Within each group minimize the cost of unmatched labels plus 9 + H(s) + price(s) for each selected phrase. Enforce the slot limit within each group. Sum the ten minima and subtract the sum of all slot prices once. For any valid global dictionary, a slot is charged at most once, so the subtraction cancels or exceeds all price charges. Minimizing groups separately can only lower the result. Add the fixed costs in steps 1 to 3.

The slot prices came from a linear relaxation. We added group choices that violated the current price inequalities and adjusted the prices. The verifier needs only nonnegative prices, so the proof does not rely on optimizer convergence, floating-point tolerances or a claim that the prices are best. It uses thousandths of a byte and rounds the final lower bound up to a whole byte.

## Checking a group minimum

Each label has four possible phrases. The search considers all 16 subsets, rejecting slot collisions. Given the chosen phrases, all matching intervals have equal length. Taking the earliest finishing available interval maximizes the match count by exchange. This means taking the preceding separator if possible, then the following separator, then recording a miss.

The implementation uses one bit per label occurrence. A match on the right occupies the next left separator. Binary addition propagates this dependency through successive positions with available right matches. A zero bit separates records. During search, an undecided label breaks the run. This relaxes both adjacent constraints. Unavoidable misses on decided runs and the least cost for each remaining label considered alone give a lower bound for pruning. The tests compare the bit calculation with explicit parsing and the search with exhaustive small dictionaries.
