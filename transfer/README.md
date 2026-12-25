# Which grading defects change a result?

A single incompatible pair of requirements affects 853 records in 272 MultiIFEval language files. We can prove the maximum attainable score for every one of the 3,035 records containing this pair. The evidence for rank changes is weaker. Only one answer archive met the planned inclusion criteria, so the primary ranking comparison is unavailable. A separate comparison using a matching earlier English release found one new tie and no strict reversals.

The [protocol](protocol.md) was pushed in revision 59b0ec2 before opening the new payloads. It fixed the archive selection, the multilingual comma scan and the 100-job comparison. The extra grader, witness construction, historical release, random-letter analysis and rank bounds are exploratory. [Replay and file guide](reproduction.md) · [Standalone audit](prefix_audit.py) · [Rank sensitivity](rank.md)

## What was already known

Dong et al. discuss incompatible instructions and revise affected records in [Revisiting the Reliability of Language Models in Instruction-Following](https://arxiv.org/html/2512.14754v1). Their [released fixes](https://github.com/jianshuod/IFEval-pp/blob/722fe95b296f9d0c4aa3971a93d64398003a08a0/assets/ifeval_original_fix.jsonl) change all five English cases in our [earlier analysis](../joint/README.md). Four remove an instruction. Key 3369 permits two occurrences of "right" instead of one. The benchmark-audit project [listed the same five keys](https://benchmark-audit.vercel.app/posts/ifeval-unsatisfiable-prompts-and-broken-checkers) as impossible on November 19, 2026. [Google Research issue 3427](https://github.com/google-research/google-research/issues/3427) also documents random substitution in the letter checker. We claim none of these discoveries. The new evidence measures how often the conflict appears after localization, constructs passing strings or impossibility proofs and bounds consequences for scores and ranks.

## An exact result for a multilingual subset

Dan Saattrup Smart's [MultiIFEval](https://huggingface.co/datasets/danish-foundation-models/multi-ifeval/tree/1c1bc2ba1b2f300711e8922908e115da503d7043) contains 158,668 records across the 305 pinned files, including English. We selected every record requiring repetition and banning ASCII commas. All 3,035 had usable arguments. Each also required either a title or nothing else. The selection uses instruction IDs, independent of the prefix text.

A checker requires the response, after trimming whitespace and lowercasing, to begin with the given prefix. A second predicate rejects any ASCII comma anywhere. The pair is impossible exactly when the prefix contains an ASCII comma. Lowercasing and trimming cannot introduce that comma. For the converse, append a newline and `<<x>>` to a comma-free prefix. This passes repetition, any title requirement and the comma ban. The same string on a conflicting record misses only the ban, so the maximum number of satisfied instructions there is exactly one less than the number requested.

| English source keys | Records with both checks | Impossible | Passable |
| --- | ---: | ---: | ---: |
| Two keys with a comma in English | 607 | 453 | 154 |
| Eight keys without one in English | 2,428 | 400 | 2,028 |
| Total | 3,035 | 853 | 2,182 |

The exact maximum is 2,182/3,035 (71.89%) on strict prompt accuracy and 5,824/6,677 (87.22%) on pooled instruction accuracy for this subset. We replayed [Google's predicates](../joint/sources.json) and [EuroEval's registered functions](https://github.com/EuroEval/EuroEval/blob/8f2e7496cfe6a8897c0b2df284f619bf1192894d/src/euroeval/metrics/ifeval/constraints.py#L1154-L1172), including the [instruction aggregation](https://github.com/EuroEval/EuroEval/blob/8f2e7496cfe6a8897c0b2df284f619bf1192894d/src/euroeval/metrics/ifeval/metric.py). We pooled counts across files. These are mathematical ceilings when each record can be answered separately. We have no evidence that an official leaderboard used this exact snapshot or aggregation.

The 853 cases constitute 0.54% of the whole release and 28.11% of the selected records. Other records may have unrelated defects. Of the 853, 400 share keys that were compatible in English. Checking only the original two defective keys would miss them. Conversely, deleting every translation of those two would remove 154 compatible records. The files share ten original prompts. Rates describe this release, with no assumption of independent languages or independent tasks. [Per-file records](translated.json) · [Counts](aggregate.json)

## Choosing what the grader should enforce

The [IFEval++ repeat checker](https://github.com/jianshuod/IFEval-pp/blob/722fe95b296f9d0c4aa3971a93d64398003a08a0/src/instructions.py#L647-L673) removes ASCII punctuation when comparing the prefix. In a transfer test, removing commas from the prefix and adding the same title yielded a pass on all 3,035 records. Adding a leading exclamation mark to each of those strings also passed all 3,035 under this rule. All 3,035 of those extra-mark controls failed Google's strict full-prompt test. The authors did not develop their evaluator for this multilingual experiment.

For a benchmark that wants exact copying and a comma-free answer, [the alternative](prefix_audit.py) checks the literal trimmed prefix first, then checks for a nonempty comma-free suffix. It accepts all 3,035 unaltered prefixes with the title suffix and rejects all 3,035 leading-mark controls on the original prefixes and all 3,035 comma-in-suffix controls. This changes the scope of the ban and requires case-sensitive copying. Authors must specify that scope in the prompt too. The tool checks this pair only. It cannot establish semantic answer quality or recover the author's intent.

## English mechanical feasibility

We constructed strings directly from the instruction arguments and rechecked them with the relevant [pinned source](reproduction.md). A failed construction alone never counts as a proof. Exclude prompts requiring a language detector, a sentence tokenizer or capital-word tokenization. On Google key 1129 the same constructed string passes for every random letter. The last two rows use the revised checker and its own argument semantics. Matching counts across versions need not cover exactly the same prompts.

| Release | Total | Passing string | Impossible | Outside scope |
| --- | ---: | ---: | ---: | ---: |
| Google IFEval | 541 | 382 | 5 | 154 |
| IFEval++ original copy | 541 | 382 | 5 | 154 |
| IFEval++ corrected | 541 | 389 | 0 | 152 |
| IFEval++ verified variants | 5,410 | 3,890 | 0 | 1,520 |

The original copy overlaps Google. Variants derive from the same underlying prompts. The [constructor](synthesis.py) was refined after inspecting failures on these records, so the [witness counts](synthesis.json) establish existence on the given files. They cannot estimate success on new records.

## Does adaptive search help on larger instances?

We kept the [earlier scheduling policy](../calibration/protocol.md) fixed on all 125 [OR-Library 100-job instances](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/wtinfo.html). Both methods used the same swap streams with 320 attempted moves per set. A hit means the observed shifted cost is at most 95% of the baseline. We made no optimality assumption about historical best-known costs.

| Required hits | Equal | Adaptive | Best allocation in hindsight |
| --- | ---: | ---: | ---: |
| Four, primary | 19/25 | 19/25 | 19/25 |
| Five, secondary | 17/25 | 19/25 | 19/25 |

The policies tied on exactly the same sets for the primary endpoint. Adaptive search found three additional individual witnesses (98 versus 95) and gained sets 1 and 12 at five of five. The best allocation assumes the same 16-move warm-up and batch grid. It can see future moves. Eighteen zero-loss baselines cannot improve. Other failures to find a witness remain open.

Under uniform grouping of the 95 equal-budget hits, the expected five-of-five count is 6.18. Holding zero-loss positions fixed raises it to 11.45, still below the observed 17. The earlier 82% gap reduction concerned mathematical attainability in another collection. Here the corresponding reduction is 49% for observed search hits. The two percentages answer different questions. [Allocation records](schedules.json)
