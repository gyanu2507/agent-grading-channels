# When a grading rule makes success impossible

Five of Google's 541 IFEval prompts require a prefix that violates a second machine-checked instruction. This puts an upper bound of 536/541 (99.08%) on strict prompt accuracy for the [pinned release](sources.json). The other 536 prompts remain unclassified. The audit also found concrete strings that pass loose grading on all five.

The five prompts were [reported by others first](#earlier-reports). The benchmark-audit project listed the same keys on November 19, 2026, and the IFEval++ authors had changed all five records by December 2025.

The next two studies change how existing outcomes are grouped. The final study asks whether one program can meet a set of grading targets within a shared budget. All are exploratory. We selected these comparisons after seeing earlier results and used no new model outputs or human labels.

## Five contradictions in the strict IFEval checker

[Google's evaluation loop](https://github.com/google-research/google-research/blob/e6890f85757dd84e27ca6df2dd30651dafad28e0/instruction_following_eval/evaluation_lib.py#L75-L151) tests every strict instruction on the same response. The [repeat instruction](https://github.com/google-research/google-research/blob/e6890f85757dd84e27ca6df2dd30651dafad28e0/instruction_following_eval/instructions.py#L1213-L1248) requires a specified prefix after trimming whitespace and converting to lowercase. Any completion retains the conflicting text inside that prefix.

| Prompt key | What the prefix forces | What the other checker allows | Archived loose pass | Archived pass with proposed scope |
| --- | --- | --- | --- | --- |
| 374 | At least one whole occurrence of "damn" | None | No | No |
| 1627 | A comma | None | Yes | No |
| 3369 | Two occurrences of "right" | At most one | No | No |
| 3371 | At least one whole occurrence of "demand" | None | Yes | Yes |
| 3718 | A comma | None | Yes | Yes |

The [detector](native.py) screened all 541 prompt records. Of 41 with repetition, 10 pair it with a comma ban, two with forbidden words and two with a keyword count. For these pairs the detector intersects a forced lower bound with the allowed count interval. It only certifies plain ASCII prefixes and literal alphabetic keywords. Word boundaries must fall inside the prefix, so appending a letter cannot undo the match. The case check exhausts Python's non-ASCII code points for lowercase mappings to ASCII. The Kelvin sign matches k under case-insensitive search. Dotted capital I expands to i plus a combining mark, which cannot appear inside these ASCII prefixes. All five conflicts survive case variation. Each forces at least one missed instruction, so strict instruction accuracy is at most 829/834 (99.40%).

For each key, concatenate its stored prefix, a newline and the string `<<Example>> farmer`. The [replay](native.json) verifies that this fails only the offending restriction. The suffix alone fails only repetition. Thus either deletion restores strict checker feasibility, and both constraints together are impossible. The loose loop can use the full string for repetition and remove the first line for another check. These are mechanical witnesses. They say nothing about answer quality.

The last two columns score [Google's archived answers](https://github.com/google-research/google-research/blob/e6890f85757dd84e27ca6df2dd30651dafad28e0/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl). All five fail strict grading. Our proposed repair checks the prefix once and applies every other instruction to the nonempty answer after it. Two failures become passes, equivalent to 2/541 or 0.37 percentage points if only these five keys change. This alters the scope of the requirement. The loose rule changes three. We did not rescore other answers or use this single archive to rank models.

### Earlier reports

The benchmark-audit project published [an audit of IFEval](https://benchmark-audit.vercel.app/posts/ifeval-unsatisfiable-prompts-and-broken-checkers) on November 19, 2026. It scanned all 541 prompts and listed these five keys as impossible to pass, for the same reason. Our analysis is dated December 25, 2026. Dong et al. had already changed all five records in the [released fixes](https://github.com/jianshuod/IFEval-pp/blob/722fe95b296f9d0c4aa3971a93d64398003a08a0/assets/ifeval_original_fix.jsonl) for [IFEval++](https://arxiv.org/html/2512.14754v1), in a repository revision from December 2025. [An earlier talk](https://github-main-preview.ai.engineer/talks/-npY6XjM8CQ-when-will-benchmaxxing-plague-end) also discusses conflicting requests in IFEval.

This page adds three things: a check that the conflicts survive case folding, strings showing that dropping either instruction makes each prompt passable, and a replay of Google's archived answers under two other grading rules.

### A second scan, on MBPP

A scan of [MBPP](https://github.com/google-research/google-research/blob/f46ca8374b4cddef97ca4208ad986049d74d296a/mbpp/mbpp.jsonl) found no conflicting expected values for six repeated calls. It parsed 2,901 of 2,922 ordinary assertions in 974 tasks. In 967 tasks at least two were eligible. This test compares identical syntax trees for direct positional calls with literal inputs and literal equality targets within a task. It assumes pure deterministic functions and ordinary equality, excludes challenge tests and never executes supplied code. Other forms of contradiction remain possible.

## Why file order matters

The [280-input study](../calibration/README.md) imposed a five-point improvement over greedy. The two scheduling series contain 35 baselines with zero raw loss. Seven more blocked scheduling inputs have positive loss but already attain the published optimum. One other blocked baseline has too little room to improve. The placement of these 43 cases matters because multiple failures can land in the same five-input group.

| Positions or strata retained within series | Expected sets passing 5/5 | Expected sets passing 4/5 |
| --- | ---: | ---: |
| Series alone | 22.13 | 42.80 |
| Due-date range | 24.45 | 41.33 |
| Tardiness factor | 37.40 | 41.83 |
| Zero-loss positions | 37.62 | 44.58 |
| Tardiness factor and zero-loss positions | 39.55 | 43.00 |
| All certified optimal scheduling baseline positions | 41.05 | 43.00 |
| Observed order | 41 | 43 |

Keeping zero-loss positions fixed closes 82.07% of the 5/5 gap between uniform grouping and file order. Tardiness and zero loss overlap, so these differences cannot be added. For 4/5, the original gap is just 0.20 sets and fixing zero positions overshoots it. The same explanation fails there.

[OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/wtinfo.html) specifies five replications per parameter pair. We inferred a range-major, tardiness-minor order. For each block of five, we compared the minimum and maximum due dates divided by total processing time and the fraction of zeros to the clipped endpoints and implied zero mass of each of 25 uniform intervals. The unique minimum squared distance agreed with the proposed order in [all 50 blocks](grid.json). All times also fit their intervals to one unit. This post hoc reconstruction depends on the zero-clipping assumption. The zero-position analysis uses no inferred labels.

The [exact distribution](grouping.json) assigns the observed number of attainable labels uniformly among free positions in each stratum. A group with s free positions contributes binomial(s,x) arrangements for x successes. The [recursion](grouping.py) tracks successes used and groups passing, divides by the total number of arrangements and convolves across strata. Frozen positions are failures. These distributions describe alternative groupings of fixed inputs. Their tails are not tests of random benchmark construction.

## How much rankings change with the same recorded solutions

We reconstructed issue-level outcomes for 219 [archived SWE-bench reports](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation). Each ranked entry is a report, and entries can share models, methods or solutions. Every issue absent from its resolved list counts as unresolved, including missing generations. See the [roster audit](../extensions/README.md) for coverage limitations.

The native comparison ranks reports by total issues resolved. Our alternative gives one point per five-issue group with at least k resolutions. Each draw uses the same partition for all reports. We also compare consecutive independent draws in pairs, holding k fixed. Disjoint means that even after allowing ties, no report finishes first under both rankings.

| Archive and rule | Reports | Disjoint from native leaders per 1,000 draws | Disjoint between two groupings per 500 pairs | Mean strict pair reversals vs native |
| --- | ---: | ---: | ---: | ---: |
| Lite 4/5 | 84 | 427 | 227 | 196.0 of 3,468 |
| Lite 5/5 | 84 | 566 | 292 | 158.4 of 3,468 |
| Verified 4/5 | 135 | 248 | 277 | 208.0 of 9,008 |
| Verified 5/5 | 135 | 307 | 285 | 350.2 of 9,008 |

For example, on Lite, ExpeRepair-v1 leads by issue count with 181/300. In repository and numeric issue order, the five-of-five rule puts the May 26 SWE-agent report first. Sorting by the SHA-256 of the issue ID restores the original leader. The two fixed orders reverse 463 and 180 originally distinct pairs respectively. New ties count separately. Lite 5/5 produces about 1,690 new ties per random draw, which limits the number of strict reversals.

At an illustrative qualification cutoff of half the available points, Verified 4/5 averages 35.435 qualifying reports versus 77 by issue count. Between random groupings, 1,333 eligibility decisions change across 500 pairs. No report qualified in the sampled Lite groupings or Verified 5/5 groupings. The threshold and group scores are hypothetical. No official leaderboard result changed.

For a report solving r of n issues, the expected group score is n/5 times the hypergeometric probability of at least k successes in five draws. This expectation is nondecreasing in r by coupling nested solution sets. A particular partition can still change the winner. The [ranking results](ranks.json) give the report filename, native count, draws tied or alone in first place, sample mean and exact expectation rounded to seven decimals in that order. The fixed score vectors use the same row order. In [resolved.json](resolved.json), bit j of each hexadecimal mask corresponds to issue j, starting at zero. The [calculation](ranks.py) uses the same 1,000 seeded permutations at both quorums per archive. The draws quantify sensitivity on this roster. They do not sample future agents.

## Shared budgets and verification

The [joint feasibility and repair analysis](theory.md) tests how many groups a single search method can clear and how far the targets must move. [Replay instructions](reproduction.md) cover all six analyses, including the second implementation and counterexamples.
