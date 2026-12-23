# When can an agent earn a pass?

A stronger reference can make an additive improvement target impossible, even with the input, baseline and true optimum fixed. With a five-point margin, this effect is confined to a narrow band if the reference is at least as good as the baseline. The larger problem is that some baselines leave too little room for **any** such reference.

## 1. A sharp test without an optimal reference

Consider one input. Let $M$ be its positive minimum cost, $G$ the cost of a valid baseline, $R$ the cost of a valid reference and $C$ the cost of a valid submission. The score is $R/C$, with no ceiling. Let $b=\min(1,R/G)$. The rule requires $R/C\ge b+d$ for $0<d<1$.

**Proposition.** Assume only $M\le R\le G$. With $x=M/G$ the three exhaustive cases are

| Range | Feasibility of the additive rule |
| --- | --- |
| $x\le 1-d$ | Every such reference admits a pass. |
| $1-d<x\le 1/(1+d)$ | The optimal reference blocks a pass. A reference equal to the baseline admits one. |
| $x>1/(1+d)$ | No such reference admits a pass. |

**Proof.** The best available submission has cost $M$. For $R\le G$ it can pass exactly when

$$
M \le A(R,G)=\frac{GR}{R+dG}.
$$

The right side increases with $R$. Evaluating at the two attainable endpoints $R=M$ and $R=G$ gives the first and second boundaries. Each endpoint is the cost of an actual valid solution, so no interpolation or dense cost spectrum is needed. Equality passes at each boundary. If $M=G$, no strictly positive margin works under the assumption. If $R>G$, then $A=R/(1+d)$, which also increases with $R$. This preserves the positive certificate for every valid reference but removes the upper bound needed to declare universal failure.

The ambiguous band's width is $d^2/(1+d)$. At $d=1/20$ this is $1/420$, about 0.238 percentage points on the $M/G$ scale. A narrow band can contain many inputs when costs are discrete. Its width alone says nothing about frequency.

For five points the three tests use integers. If $20M\le19G$, a pass is feasible for every valid reference. If $21M>20G$, the input is blocked for every $R\le G$. Otherwise reference quality can change eligibility. A validated upper bound $U$ on $M$ suffices for the positive test with $20U\le19G$. A proved lower bound $L$ suffices for the negative test with $21L>20G$. Failing both tests with loose bounds leaves the case open.

**Relative improvement.** Replacing $b+d$ by $b(1+d)$ gives $M\le G/(1+d)$ for every $R\le G$. It removes dependence on reference choice in this range. It still cannot admit a solution when the greedy baseline is already optimal. An inclusive ceiling of one on the target permits the reference itself, at the cost of admitting ties. It does not guarantee eligibility under a strict comparison.

## 2. Uncertain calibration and measured costs

The [implementation](model.py) also covers absolute score targets, strict inequalities, measurement error and interval information. It assumes positive integer true costs. Write $T(R,G)$ for the chosen target, optionally capped at a positive constant, and $A(R,G)=R/T(R,G)$ for the reported-cost boundary. The largest passing integer cost is $\lfloor A\rfloor$ for an inclusive test and $\lceil A\rceil-1$ for a strict test.

Suppose the true greedy and reference costs are known only in intervals $[g_0,g_1]$ and $[r_0,r_1]$. Both represent feasible solutions. Let $L$ be a proved lower bound and let $U$ be the minimum of $g_1$, $r_1$ and any additional valid solution cost. Only calibrations with $L\le M\le U$, $G\ge M$ and $R\ge M$ are compatible. A reported candidate cost may differ from its true value by a multiplicative factor in $[1-e,1+e]$ with $0\le e<1$. These are simultaneous deterministic bounds. Repeated measurement variation or marginal confidence intervals do not by themselves supply such bounds.

For each of the supported targets, $A$ is nondecreasing in both arguments and homogeneous of degree one. For the additive rule use the preceding proof and monotonicity in $G$. The relative rule gives $A=\max(G,R)/(1+d)$, a fixed positive target $t$ gives $A=R/t$, and applying a target cap $h$ changes $A$ to $\max(A,R/h)$.

Let $Z=A(R,G)/(M z)$ with $z$ the cost multiplier. Its extreme values over compatible scalar calibrations are

$$
Z_{\min}=\frac{A(\max(g_0,U),\max(r_0,U))}{U(1+e)},\qquad
Z_{\max}=\frac{A(g_1,r_1)}{L(1-e)} .
$$

To see why, divide both cost arguments of $A$ by $M$. For fixed $M$, the least possible normalized arguments are $\max(g_0/M,1)$ and $\max(r_0/M,1)$. Both decrease weakly with $M$, so choose $U$. The largest normalized arguments occur at $L$. The error extremes give the denominators. Each endpoint is possible under just these interval constraints. Extra restrictions such as a discrete set of attainable reference costs can narrow the range.

If $R=M$, substitute $R=U$ and $R=L$ in the two respective formulas. If $M\le R\le G$, substitute $R=U$ and $R=g_1$. If only $R\ge M$ is known, keep $R=U$ in the first formula and use an unbounded maximum in the second. These three modes omit $r_1$ from the construction of $U$.

An inclusive pass is guaranteed attainable when $Z_{\min}\ge1$. It is impossible even with favorable errors when $Z_{\max}<1$. Otherwise the tool abstains. For a strict rule use $Z_{\min}>1$ and $Z_{\max}\le1$. A guaranteed pass means that the optimal solution passes even under the adverse error bound. No probabilities for the measurement noise are assumed.

## 3. Separable panels and shared decisions

Suppose every input must have a valid output and at least $k$ of $n$ inputs must meet their targets. If $f$ inputs are certified feasible and $b$ proved blocked, the maximum attainable pass count lies in $[f,n-b]$. Certify the panel if $f\ge k$ and reject it if $n-b<k$. Otherwise retain the unresolved label.

Positive certification assumes the choices can be combined on distinct fixed inputs and the other inputs have valid solutions. A shared time budget, one global hyperparameter or a cross-input consistency rule can violate this assumption. The negative implication survives additional restrictions. With two objectives and limits $(4,4)$, attainable costs $(3,5)$ and $(5,3)$ meet both objectives separately but fail jointly. The joint checker requires one common vector. It reports a failure only if the candidate list is declared exhaustive. A partial list with no winner leaves the answer open.

## 4. Risk when drawing inputs

Let $B_i$ be the indicator that input $i$ is blocked. A panel is blocked when $\sum_i B_i\ge t=n-k+1$.

- For independent inputs with different blocking probabilities $p_i$, the exact distribution follows by multiplying $\prod_i(1-p_i+p_i z)$ and adding coefficients of powers at least $t$. The implementation combines all higher powers in one tail bin. With identical probabilities and $k=n$, the risk is $1-(1-p)^n$.
- For $n$ inputs sampled uniformly without replacement from $N$ with $D$ blocked, the exact probability is $\sum_{j\ge t}\binom Dj\binom{N-D}{n-j}/\binom Nn$. Comparing this to recorded groups of consecutive seeds measures sensitivity to regrouping the same finite sample.
- With known marginal probabilities and arbitrary dependence, use [Rüger's bound (1978)](https://link.springer.com/article/10.1007/BF02204362). Sort probabilities in descending order. For any $0\le j<t$, discard the largest $j$. The remaining inputs must contribute at least $t-j$ failures on the event of interest. Taking expectations gives the upper bound below. Apply the same argument to the complement for the lower bound.

$$
U(p,t)=\min\left(1,\min_{0\le j<t}\frac{\sum_{i=j+1}^n p_i}{t-j}\right),\qquad
1-U(1-p,k)\le \Pr(\text{blocked})\le U(p,t).
$$

The upper bound is sharp. For $0<U<1$, let $j$ achieve the minimum. Comparison with adjacent choices of $j$ gives $p_i\ge U$ among the first $j$ and $p_i\le U$ among the rest. On an event of probability $U$, take the first $j$ always and choose exactly $t-j$ of the others with conditional marginals $p_i/U$. These sum to $t-j$. Such a distribution exists because a vector in the unit cube with integer sum is a mixture of binary vectors with that sum. One can split any two fractional coordinates in opposite directions until at least one becomes integral, preserving both sum and expectation. Off the event take only members of the first group, with probabilities $(p_i-U)/(1-U)$. This realizes the stated marginals and tail probability. When $U=0$ the upper bound suffices. When $U=1$ the sum of marginals is at least $t$. The same splitting argument, then randomizing any last fractional coordinate, realizes at least $t$ successes surely.

The equal-marginal all-pass range reduces to $[p,\min(1,np)]$. Plugging in an observed rate describes a design scenario. The result is not a confidence interval. These distributional calculations use established probability results. The empirical question is how often a particular scoring rule excludes a panel.
