# Which comparisons can a grader change?

The planned comparison has no pairs. Only one of the 41 [candidate response archives](urls.txt) had 541 distinct matched prompts and nonempty answers for the pinned current Google data. Thirty archives matched 540 prompts, and ten others matched all prompts but lacked at least one nonempty answer. We allowed removal of trailing whitespace. We never treated different text as an exact match. The [primary record](answers.json) retains the failures. The absence of comparable pairs provides no evidence of rank stability.

## A separate comparison on matching prompts

We traced the mismatch to a [Google revision](https://github.com/google-research/google-research/commit/26d8ccdab6fec61b5c83ad6327ea8bda9e580288). The earlier file differs on prompt 2785, which requests one placeholder where the later text requests three. The instruction IDs and checker arguments are identical. We switched to the [older prompt file](https://github.com/google-research/google-research/blob/066e1eda43f4785922e3994e95429e496080231f/instruction_following_eval/data/input_data.jsonl) for an exploratory analysis and kept the pinned Google evaluator. This compares saved responses under one scoring implementation. It does not reconstruct the evaluators used by the uploaders.

Twenty-six complete, distinct answer vectors qualified. Twenty-five came from chiyuanhsiao and one from harpreetsahota. The units are archived configurations. We cannot treat them as 26 independent models. We report raw counts on the same 386 deterministic prompts, with the remaining supported prompt analyzed separately. Scores on the other 154 prompts remain unknown. Names, source hashes and per-prompt decisions appear in the [historical records](historical.json).

We changed only the five impossible English prompts. Require Google's normalized repeat prefix and grade all remaining instructions on the nonempty suffix. For every other prompt, retain the same grade. The Llama 3.1 405B archive gained three passes (321 to 324) and the replay-14 archive gained one (168 to 169). Among 325 pairs there were 318 unchanged strict orders, six persistent ties, one new tie and zero reversals. The same archive remained first. The one new tie also occurred within the 25-entry uploader group. Deleting all five prompts gives the same original ordering because they were failures for every archive. [Counts and subset results](historical_report.json)

## A random instruction

On key 1129, [the letter checker](https://github.com/google-research/google-research/blob/e6890f85757dd84e27ca6df2dd30651dafad28e0/instruction_following_eval/instructions.py#L1335-L1349) substitutes a random letter for the requested exclamation mark. Case folding leaves 26 equiprobable values. We enumerated them. Three saved answers pass the whole prompt for 16, 21 or 22 of the 26 letters. The other 23 fail for every letter. A literal exclamation count, keeping Google's prefix rule, accepts two answers. The IFEval++ grader accepts eight because its repetition rule also differs. The two changes cannot be attributed to letter counting alone.

For each archive i, let b(i) be its count excluding key 1129, R(i,j) its binary gain from fixing conflict j, and Z(i) the set of attainable binary outcomes for key 1129. Choose one common subset S of the five fixes. Each archive can have any attainable draw z(i). The score is

    b(i) + z(i) + sum over j in S of R(i,j).

For a pair i and h, the minimum gap equals the original gap plus min Z(i) minus max Z(h), plus every negative R(i,j) minus R(h,j) difference. Include exactly those fixes to attain the bound. The maximum follows by exchanging signs. These are sharp pairwise bounds. Different pairs may require different subsets. We therefore enumerated all 32 common subsets and eight attainable outcome patterns jointly. Of 325 pairs, 317 stay strictly separated, six always tie and two can change between a strict order and a tie. No pair can flip from one strict direction to the other. All eight patterns yield one new tie when applying the full five-case repair. Enumeration describes possibilities, not equally likely draws.

## Changing checker versions on identical records

Earlier work documents [leaderboard sensitivity to benchmark changes](https://aclanthology.org/2024.acl-long.744/). Here both graders receive the same answer, text, instruction IDs and arguments. The original historical file and IFEval++ fixed file share 351 exact records supported by both checker subsets. We separated key 1129, leaving 350 deterministic records and 9,100 answer decisions. The released graders disagree on 34 decisions across 17 prompts. Six switch to pass and 28 to failure. Comparing the two full versions creates two ties, breaks one and reverses no strict orders.

As a stress test, allow one common choice of grader per changed prompt. The [exact calculation](sensitivity.py) visits every selection by toggling one prompt at a time. For each initially distinct pair, we can ignore it if even the sum of all negative changes cannot make its gap negative. Among the 323 initially distinct pairs, only one can reverse. The replay-14 archive leads merge-ties-replay by 155 to 154 under Google and 153 to 152 under the revised grader. Adopting just the revised checks for 1203 and 3324 reverses that order. Exactly 8,192 of 131,072 combinations reverse this pair. No weighting over these mixed choices is implied. Neither complete grader produced a reversal. [Underlying decisions](version.json)

## How much did the exclusions matter?

This additional sensitivity uses the 385 deterministic prompts common to both versions, excluding 2785 and 1129. We matched all 41 files on these prompts. A missing or whitespace-only response stays unknown. There are 1,152 such entries out of 15,785. With complete responses on these 385 prompts, 27 archives qualify. The suffix rule breaks one tie, preserves six ties and leaves all 344 previously strict orders unchanged. The tie goes in the opposite direction to the historical comparison on 386 prompts. Whether key 2785 is included matters for that pair.

On a prompt outside the five conflicts, each missing answer can add zero or one point to both scores together. On a conflict the original score must be zero, while the repaired response can earn zero or one. This treats absent answers as unknown potential strings, distinct from a policy that grades missing output as failure. We keep every observed answer fixed. We assume no restrictions linking unknown answers across prompts or archives.

For a pair of archives let [l,u] bound their original count difference and [a,b] their difference in gains. These intervals contain every integer between their endpoints because the unknown outcomes enter as separate signed unit increments. They vary independently across the two disjoint prompt groups. A reversal from behind to ahead is possible exactly when l ≤ −1 and min(u,−1) + b ≥ 1. Exchanging the archives gives the converse direction. Using separate unrelated intervals for original and repaired scores would allow missing grades on unchanged items to differ between policies.

| Maximum missing per archive | Archives | Pairs | Pairs allowing reversal | Pairs requiring reversal |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 27 | 351 | 0 | 0 |
| 19 (at least 95% observed) | 32 | 496 | 0 | 0 |
| 74 | 35 | 595 | 0 | 0 |
| 84 | 36 | 630 | 15 | 0 |
| 385 | 41 | 820 | 91 | 0 |

The [full curve](bounds.json) includes each observed missingness level. The break between 74 and 84 was selected after inspection. One archive has no usable response on the selected prompts. Among all 820 pairs, 674 retain a strict order for every completion. Ninety-one could reverse individually. This is an upper bound on simultaneous reversals, with no claim that one completion attains all of them. [Binary responses and missing flags](partial.json) · [Calculation](missing.py)
