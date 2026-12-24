# What the original benchmarks require

The three audits use different outcomes. A numeric threshold inside a metric's range does not prove that a valid program can achieve it. We found no example here of a whole native task proved impossible. We did find score boundaries where floating-point and rational comparisons disagree.

## MLAgentBench

We inspected the [reporting code](https://github.com/snap-stanford/MLAgentBench/blob/5d71205cc20a8e95d43aa7cb7120e89ca3323e31/MLAgentBench/plot.py#L174-L183) separately from task prompts and individual graders. The pinned tree has 15 research descriptions and 12 task evaluation scripts. The reporting code derives some baselines from historical runs and also supplies [six baseline constants](https://github.com/snap-stanford/MLAgentBench/blob/5d71205cc20a8e95d43aa7cb7120e89ca3323e31/MLAgentBench/plot.py#L246-L275). We tested each constant in isolation. When baseline rows already exist, appending another row need not change which value the function reads first. We cannot reconstruct every historical threshold from constants alone.

The [comparison](mlagent.py) calls the pinned get_improvement function on synthetic final scores using relative gains of 5%, 10%, 15%, 20% and 30%. For house prices and vectorization, smaller is better. For IMDb, FathomNet, Spaceship Titanic and ogbn-arxiv, larger is better. All 30 probes one percentage point beyond the required relative gain passed. This checks numeric headroom only. We found no algebraic ceiling violation in these probes. The ability to produce qualifying submissions under the real constraints remains unresolved.

At exact rational equality, a strict comparison should fail. With binary floats the function passed 10 of 30 nominal ties. Six of the 30 probes share the same score grid positions across the two 0.5 baselines at the three affected cutoffs. These are structured boundary probes. The fraction is not an estimate of how often a real submission changes grade.

We enumerated all 25,000 positive accuracy values on the [IMDb test grid](https://ai.stanford.edu/~amaas/data/sentiment/) with the 0.5 baseline. The [IMDb grader](https://github.com/snap-stanford/MLAgentBench/blob/5d71205cc20a8e95d43aa7cb7120e89ca3323e31/MLAgentBench/benchmarks/imdb/scripts/eval.py) returns an accuracy. The reporting code filters nonpositive final scores. Across 125,000 comparisons, three changed from failure in exact arithmetic to success in the original function.

| Relative threshold | Correct out of 25,000 | Accuracy |
| --- | ---: | ---: |
| 5% | 13,125 | 0.525 |
| 10% | 13,750 | 0.550 |
| 30% | 16,250 | 0.650 |

For example, (0.525 − 0.5) / 0.5 evaluates to 0.050000000000000044 in this calculation. The five-percent boundary is exact as a fraction. There were no differences at 15% or 20%. We did not inspect private labels or estimate the number of published outcomes affected. [All probe results](comparator.json)

## Game of 24

An exhaustive arithmetic search with early stopping found a qualifying expression for every one of the 1,362 distinct four-number puzzles in the [Tree of Thoughts release](https://github.com/princeton-nlp/tree-of-thought-llm/blob/8050e67d0e3a0fddc424d7fa5801538722a4c4cc/src/tot/data/24/24.csv). The search combines pairs with addition, subtraction, multiplication or division, retaining exact fractions. Each witness passed the pinned [test_output method](https://github.com/princeton-nlp/tree-of-thought-llm/blob/8050e67d0e3a0fddc424d7fa5801538722a4c4cc/src/tot/tasks/game24.py). A separate restricted parser verifies [all expressions](puzzles.json) and their input multisets offline. This proves each puzzle admits a pass. It does not test whether the grader rejects every invalid output or whether an agent could solve the puzzles.

## Gymnasium classic control

We tested the [Gymnasium 1.2.2 registrations](https://github.com/Farama-Foundation/Gymnasium/blob/v1.2.2/gymnasium/envs/__init__.py) using deterministic actions and seeds 0 through 99. Five registrations have numeric reward thresholds. Pendulum-v1 has none. The outcome below is the best mean among the listed controls on these same seeds. A registration threshold alone does not mandate a particular averaging protocol. The fixed-seed check establishes a concrete finite example.

| Registration | Threshold | Best mean return |
| --- | ---: | ---: |
| CartPole-v0 | 195 | 200 |
| CartPole-v1 | 475 | 500 |
| MountainCar-v0 | -110 | -102.50 |
| MountainCarContinuous-v0 | 90 | 94.26 |
| Acrobot-v1 | -100 | -84.35 |

We retained the deprecated CartPole-v0 registration. The two CartPole versions share dynamics. The discrete MountainCar velocity rule averaged -120.02. We then searched a grid of switch times separately for each initial condition and replayed the chosen sequences in the environment. These seed-specific witnesses cannot establish performance on a fresh seed. For continuous MountainCar and Acrobot we tried several fixed coefficients. We chose the controls with knowledge of the environments. [Control code](classic.py) · [Episode returns and switches](episodes.json) · [Audit results](native.json)
