# Prospective checks on archived responses and scheduling inputs

December 25, 2026. Starting revision 3a4de4a. We know the five Google conflicts, one archived response file, public descriptions of IFEval++, schemas, row counts and earlier results. We have not scored or inspected the new payloads. This project timestamp does not constitute an independent preregistration. No inference, generation, manual grading or tuning on the new cases.

## Archived answers

Use the [frozen URLs](urls.txt). These are convenience samples. The four uploaders with individual English response columns and 541 rows contribute 41 candidate archives. Match by exact Google prompt, allowing final whitespace normalization only if unique. Require 541 distinct matched prompts and nonempty string answers for the primary comparison. Report exclusions and duplicate answer vectors. Do not treat configurations as independent models. For the primary analysis retain one copy per unique complete answer vector, first in URL order.

Score the same subset in every archive using the pinned Google strict functions. Exclude whole prompts needing language detection, sentence tokenization or capital-word tokenization. Use the equivalent word regex for word counts. Record unsupported rows and any checker exceptions. No full-benchmark ranking claim. Keep the previously studied Google file separate.

The primary endpoint is the number of strictly ordered pairs whose order reverses when the non-repeat checks on exactly five impossible prompts apply to the nonempty suffix after a valid required prefix. Keep all other grades. Report ties separately, counts of affected answers, winners and exact limits on possible reversals. Count an unparseable prefix as unresolved and bound its contribution. Compare within uploader as a sensitivity. Removing the five uniformly failing prompts must preserve ranks. Zero changes are informative.

## Prior art and transfer

Compare the pinned IFEval++ original, fixed and augmented assets for the same three kinds of repeat conflicts. Report incompatible schemas separately. Credit prior diagnoses. Check every frozen MultiIFEval language file for required prefixes containing a literal ASCII comma paired with a no-comma rule. It is invariant to case conversion. Report files with any such pair, affected rows, distinct source keys where available and missing fields. This is a structural test under Google's strict semantics. Translations of a common prompt are dependent. Do not infer prevalence on unrelated benchmarks.

## Locked test of allocation on larger schedules

Use all 125 OR-Library wt100 instances in file order, five per set. Keep the wt40 and wt50 earliest-due-date baseline, one-unit cost shift, swap stream, seed format, 16-move warm-up and adaptive policy from the [earlier protocol](../calibration/protocol.md). Compare against 64 moves per input with the same total of 320 per set. A hit requires a witnessed cost of at most 95% of the shifted baseline. This certifies the existence of a sufficiently good optimum. It does not assume published best-known values are optimal. The primary contrast is adaptive minus equal counts of sets with four or more hits. Also report five hits, the best allocation in hindsight under the same warm-up, zero raw baseline positions, and the conditional grouping expectations for equal-budget hits. A missing witness leaves feasibility open unless a separate lower bound rules it out. No policy revision on these inputs.
