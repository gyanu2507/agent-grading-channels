# Two grading guarantees

Each input has a positive integer minimum cost M, a valid baseline of cost G, a valid reference of cost R and a validated solution of cost W. Smaller costs are better. The true minimum may be unknown. In a set, assume the qualifying solutions can be used together and all remaining inputs have valid solutions. A shared time limit or one common decision across inputs can invalidate this assumption.

## Largest guaranteed additive margin

Assume exact costs and M ≤ R ≤ G. The grader accepts a valid submission of cost C when R/C ≥ R/G + d for a positive margin d. Let the requested margin be D. Given only G and W, the largest margin up to D that guarantees a pass is

$$
d^* = \min(D, 1-W/G)
$$

when W < G. Otherwise there is no guaranteed positive margin. Here a guarantee means a passing solution exists. It places no bound on the time to find it.

**Proof.** The best possible score gain is R(1/M − 1/G). This is smallest at R = M, where it equals 1 − M/G. Since M ≤ W, it is at least 1 − W/G. In fact the cheaper of the reference and the validated solution suffices. If R ≤ W the reference gains 1 − R/G. If R > W the validated solution gains R(1/W − 1/G). Both gains are at least 1 − W/G. A positive target excludes the baseline and every worse solution. For sharpness, M = R = min(W,G) is consistent with the evidence and makes the bound exact. Further knowledge of attainable costs can improve this bound.

For k of n, take the kth largest positive certified margin. With fewer than k positive margins, abstain. At that margin at least k inputs admit a pass. At any larger margin up to D the worst cases above can occur simultaneously on the separate inputs. This proves the bound under the stated information. Choosing the same margin across multiple sets requires their minimum. When a set has no guaranteed margin, it cannot be silently dropped from the denominator.

The implementation in [guarantees.py](guarantees.py) caps the margin at five points. For four of five, 4/171 (about 2.34 points) is the largest common margin certified by the matched witnesses. The initial fitting sample has a smaller limit of 1/193 (about 0.52 points). A stricter requirement can still be feasible if stronger evidence becomes available. An ordinary cap at score one can admit the baseline when it is optimal. The positive-margin rule instead abstains there.

## Strict improvement under measurement error

Consider a different grader that accepts valid outputs with reported cost at most T. Assume G and W have been verified exactly and a true cost C can be reported anywhere in the closed interval [(1 − e)C, (1 + e)C] for 0 ≤ e < 1. The same error bound applies if the validated solution is submitted.

To accept W in the worst case and force every accepted submission to save at least s integer units over G, a cutoff must satisfy

$$
(1+e)W \le T < (1-e)(G-s+1).
$$

**Proof.** The largest possible report for W gives the lower endpoint. A true cost of G − s + 1 is the smallest integer that violates the saving requirement. Its smallest report gives the excluded upper endpoint. That cost may be absent from a particular task, but without such evidence the boundary is sharp. For strict improvement, s = 1, the counterexample is the baseline itself.

The tightest cutoff that accepts W is T = (1 + e)W. Every admitted true cost is at most the floor of T/(1 − e). Thus the largest guaranteed saving is

$$
G-\left\lfloor\frac{(1+e)W}{1-e}\right\rfloor.
$$

Strict improvement is certifiable exactly when e < (G − W)/(G + W). Equality fails. For G = 101, W = 99 and e = 1%, both the high report for W and the low report for greedy equal 99.99.

| Allowed reporting error | Sets certifying five strict gains | Sets certifying four strict gains |
| --- | ---: | ---: |
| Exact | 792/800 | 800/800 |
| 0.25% | 792/800 | 800/800 |
| 0.5% | 791/800 | 800/800 |
| 1% | 786/800 | 800/800 |
| 2% | 773/800 | 798/800 |

The original tasks use exact costs. These are hypothetical error bounds for a witness-based cost cutoff. They do not describe the fixed five-point score rule. Loss of a certificate can mean that the saved solution is too weak. A stronger one may still work.
