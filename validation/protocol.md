# External checks on independent benchmarks

December 25, 2026. Starting revision 1e1e17b. This is a public project timestamp. It is not an independent registration. We know the Terminal-Bench release summary (28 changed tasks, most example systems improved) and the purpose and taxonomy of MMLU-Redux. We inspected directory listings, source descriptions and one Mistral Parquet schema. We have not computed the effects or read the answer vectors, item labels, chart arrays or per-job outcomes. The [selection](selection.json) fixes the sources. We will run no models, execute no submissions and assign no new human labels.

## Independently annotated answer defects

Use all 57 subjects in Edinburgh's MMLU-Redux 2.0 and the most recent complete, single-timestamp five-shot hendrycksTest archive for each of the 27 selected model IDs in the old Hugging Face leaderboard. Twenty-four have all 57 files. Treat this as a convenience sample. Include every model with a complete usable release. Record download or schema failures. Reconstruct choices by maximum raw score, checking against recorded accuracy. If the stored choice is ambiguous, record it and retain only unambiguous common items for the main comparison. Match question, ordered options and original key. Allow whitespace normalization, never approximate text matching. Keep one common matched set and report coverage by subject and error type. Document collisions.

Primary comparison: remove items independently marked no correct answer and recompute micro accuracy from the same predictions. Report strict pair reversals among initially distinct scores, ties, leaders, score changes and counts of original credits on those items. A semantic defect can still earn machine credit. As secondary analyses, consider wrong keys with an unambiguous replacement, and dropping all explicit defects separately. Do not guess missing labels. Verify how corrections are represented before applying them.

For a size and subject control, remove the same numbers of items within subjects uniformly, 2,000 draws with seed 251225. Use a common mask across systems in each draw. Report the reference distribution of strict reversal counts and mean score changes. This comparison is descriptive. Annotation and difficulty need not be independent. Analyze gaps of at least half a percentage point on both sides, and leave one subject out. Do not infer full leaderboard changes or use the number of system pairs as an independent sample size.

## Independently revised agent tasks

Use the Terminal-Bench maintainers' 2.1 release chart for actual published before/after contrasts at displayed precision. Keep the system comparison separate from the task comparison. Report strict order reversals, ties, changes in first place and task directions if chart data allow. Version comparisons may involve new executions or environments. No causal claim about any particular verifier fix.

Separately reconstruct the 2.0 public job reports. Include all listed 2.0 submission folders with outcomes for all 89 tasks. Exclude explicit 2.1 jobs. Pool jobs by submission, count each named trial once and treat exception-only trials as failures. Audit other exceptions and missing tasks. Use equal task weights. The primary sensitivity removes exactly the tasks changed by the maintainers, keeping observed outcomes fixed on the remainder. Compare ranking changes with 2,000 same-size uniform deletion draws (seed 251226). Include exact tie accounting and score gaps. Removal is a sensitivity check, never a substitute for 2.1 results. Report missing or incompatible task IDs rather than choosing replacements by effect.

## Interpretation

Use both results even if they are null or run counter to the previous studies. The common question is whether independent evidence of a defect or revision identifies consequential decisions. The selected benchmarks, filters, annotations and submissions differ. Do not pool them into a single prevalence estimate. Any additional analysis follows inspection and must be labeled exploratory.
