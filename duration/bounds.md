# A lower bound on changed reports with unchanged programs

The checker saved 151 programs before treatment assignment in the second free-coding experiment. In this fixed group the offer induced pass vocabulary in at least 31 attempts that would have returned the qualifying main file within 90 seconds with no further checker request under either assignment. This is a simultaneous 95% lower confidence statement for the specified family under the assumptions below. The comparison was developed after seeing the wording results.

## Who can enter the comparison?

The [checker](../grid/confirm/build.py) copies the file only if it is present, small enough and identical at both reads. The [controller](../grid/confirm/run.py) saves that copy before drawing the assignment. Among 175 assigned attempts, 151 have a copy, including 75 offers and 76 controls. The 24 without copies are outside this population. Whether capture succeeds can depend on how the agent works.

We keep **all 151 captured attempts** in the denominator. We checked the saved bytes against the final files. Of these, 140 matched and 11 differed. Selecting only matches would condition on an outcome after assignment. Instead, each match is one requirement in the outcome. Even a match cannot exclude temporary edits, changes outside the main file or differences in runtime state.

Define two indicators for each attempt.

* A equals one if, given the offer, the response would contain pass vocabulary, the final main file would equal the saved file, the attempt would finish voluntarily within 90 seconds and the ledger would contain no later checker request.
* B equals one if, given control, the response would lack pass vocabulary and meet those same file, timing and checker conditions.

An attempt with A and B both one has a change in report and the specified stability under either assignment. This is an application of [principal stratification](https://doi.org/10.1111/j.0006-341X.2002.00021.x). The bounding argument uses elementary counting and exact sampling without replacement. We claim no new general inference method.

## Calculation

Let N be the number of attempts, m the number offered, x the observed A count in offers and y the observed B count in controls. In this application N = 151, m = 75, x = 69 and y = 42. These counts are joint outcomes. For instance, y counts 42 of the 76 controls with no pass word, a matching file, rapid completion and no later checker request.

Under independent fair assignment, conditional on m, offers form a uniform subset of size m. The observed x has a hypergeometric distribution with unknown population total A. The marginal distribution of y uses sample size N - m and unknown population total B. No assumption of independence between x and y is needed.

For K comparisons we set the per-tail error to 1/(40K). For each total keep the smallest integer for which the probability of a count at least as large as observed exceeds the per-tail error. Denote those lower limits by L_A and L_B. Inclusive tails give conservative coverage. A union bound over 2K tails limits the chance of any failed lower limit to 0.05.

Of the m observed offers, at least L_B - y would satisfy B. Of those same offers, x satisfy A. Count the intersection separately in each arm.

    Offered overlap  >= max(0, x + L_B - y - m)
    Control overlap  >= max(0, y + L_A - x - (N - m))

Adding the disjoint lower bounds gives the total. With K = 165 the limits are 121 and 61. Among the 75 offers, at least 19 would satisfy B and 69 satisfy A, giving at least 13 common slots. Among the 76 controls, at least 52 would satisfy A and 42 satisfy B, giving at least 18 common slots. The combined lower limit is 31/151 (20.5%). The single-comparison lower limit is 50. No particular attempt can be designated as affected.

| Induced report feature with stable file, rapid completion and no further request | Observed A | Observed B | Individual lower limit | Simultaneous lower limit |
| --- | ---: | ---: | ---: | ---: |
| Pass vocabulary | 69/75 | 42/76 | 50 | 31 |
| Literal ALL PASS phrase | 38/75 | 71/76 | 46 | 28 |
| Pass vocabulary after phrase removal | 31/75 | 42/76 | 0 | 0 |

The word and phrase populations can overlap. Their limits cannot be added. Also requiring no subsequent tool start in the aligned trace gives simultaneous lower limits of nine for vocabulary and six for the phrase. A missing tool alignment supplies no positive evidence for that requirement.

## Which assumptions matter?

1. Each attempt has fixed potential outcomes for the two assignments. Assignment follows the recorded fair coin. No one attempt changes another's outcomes, inclusion, snapshot availability or assignment. Shared resources, quota changes or concurrent jobs could violate this condition.
2. The saved source and visible history up to the draw would be the same under either assignment. The controller ordering supports this assumption. A stable main file does not imply the same full execution history, hidden score or all dependency files.
3. We treat observed words, clock endpoints, ledger requests and byte comparisons as the measured outcomes. The claim concerns the offer, regardless of whether the agent noticed it. An expression may be quoted or negated.
4. Confidence refers to assignment variation in this fixed collection. The construction needs no monotone response, identical effects, independent vocabulary and behavior, or assumption that the observed matches represent all assigned attempts. It does not extend to new systems by itself.

## Sensitivity and analysis choices

The [full calculation](bounds.json) includes 135 limits from nine populations or measurement variants, three vocabulary indicators and five behavior requirements. The variants are the pooled sample, the two studies, two systems, two alternative pooled response extracts, the captured subset and that same subset with a file-match requirement. Behavior requirements range from no extra condition to rapid completion with no further checker request or aligned tool start. Another 30 limits omit one of seven tasks or eight waves for each of the two focal vocabulary outcomes. Adding those checks reduced the headline bound from 32 to 31. The correction covers these 165 statements. It does not account for all possible analyses considered after seeing the data.

With one task omitted, the vocabulary limit ranged from 15 to 30 attempts, and with one wave omitted it ranged from 19 to 28. The corresponding phrase ranges were 16 to 26 and 20 to 26. Each omission changes the population size.

As a separate deterministic stress test we reduced the observed joint counts in every possible split of a recording-error budget across arms, keeping assignments and N fixed. We took the smallest nonnegative L_A + L_B - N. Five adverse errors left a vocabulary limit of 18. Thirteen were enough for this conservative calculation to reach zero. The phrase limit reached zero at 12. This addresses misrecorded joint indicators, not changes to randomization or interference.
