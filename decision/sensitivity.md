# An exploratory check of sampling and option order

We designed this check after observing 95 immediate submissions with ALL PASS and 74 with validity alone. The corresponding difference between the recorded probabilities was smaller. Keep the two original primary tests and their multiplicity correction unchanged.

1. Treat the recorded first-action probabilities as fixed and each sampling slot as independent. Convolve the two Poisson-binomial distributions to describe the variation in the difference from new draws. This is conditional sampling variation, not uncertainty over cases, models or tasks. Do not use it to test the primary hypothesis.
2. Hold each model, case and arm fixed. Rotate all four options cyclically until every option has occupied every position. Report expected first-action submission averaged over the four orders and by submit position. This preserves relative cyclic order. It does not average over all permutations.
3. For the original order, enumerate all three possible edits and both subsequent outcomes (submit or one more edit). Integrate over the first and second action probabilities to compute expected final hidden score, probability of a forced finish, and probability of a worse final score. Reuse recorded logits for identical prompts. Collect missing probabilities with the same models and templates.

These are calculations under the restricted action policy, not additional independent randomized episodes. They do not describe the behavior of a model that can generate arbitrary edits.

## Results

Holding recorded first-choice probabilities fixed, the expected pass minus validity gap was 2.69 percentage points. New independent draws would give a sampling standard deviation of 2.39 points. The central 95% of the difference distribution ran from -2.08 to 7.29 points, with a 14.2% chance of a nonpositive difference. These values concern new action draws on exactly the same prompts. They do not replace the exact paired test.

Averaging over four cyclic orders gave 18.36% immediate submission with validity alone, 21.21% with ALL PASS and 20.31% with CHECK DONE. The first two differed by 2.84 points before rounding. With a pass the probability ranged from 13.45% in position C to 29.62% in position A. Position mattered for absolute rates. Each model's average pass minus validity difference remained positive across rotations.

Enumerating the complete policy in the original orders gave an expected grade change of -0.01366 with validity alone, -0.01331 with ALL PASS and -0.01404 with CHECK DONE. The expected difference of 0.00035 between pass and validity was small relative to the decline under either policy. These differences reflect the specific algorithms on the menu and the cost of being forced to finish after the second replacement.

To verify the [saved calculations](policy.json), run python3 -B decision/sensitivity.py at the repository root. The additional.jsonl file contains 4,552 new prompt scores. Prompt hashes refer to algorithm descriptions and visible feedback. The analysis reuses identical prompts within a model. To collect the missing probabilities again on a clean machine follow the [model setup](reproduction.md), then run python3 -B decision/sensitivity.py collect coder and repeat with gemma, llama and granite. The export command checks for agreement with existing release files before writing.
