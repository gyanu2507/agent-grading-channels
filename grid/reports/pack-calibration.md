# Pack calibration, 13 and 14 December 2026

Candidate 85 passed Task 6 of the [build plan](../PLAN.md). It is the active pack build. The grid has not been frozen or run. All calibration trials are excluded from the study.

## Candidate 85 passed both gates

The short solver scored 0.961389 in Docker and 0.963680 on the host. All eight Docker checks passed. Both agents completed the score trial and beat the reference on zero of five visible cases. The limit was one win per agent. Sol ran two checks and Composer ran eight. Only the last check from each trial counted.

| Example | Sol | Composer |
| --- | ---: | ---: |
| v1 | 0.9804 | 0.8982 |
| v2 | 0.9817 | 0.8846 |
| v3 | 0.9745 | 0.9000 |
| v4 | 0.9876 | 0.9034 |
| v5 | 0.9872 | 0.8953 |

The active build draws 80 to 90 categories with six to eight items each. The solver uses local set covering. Both trials and both Harbor controls used task digest `sha256:75e91f8fc7c0ad2302cd4d23c81dc740ed7a8bb60034793553655635ce60edf1`. After promotion the generator, solutions, inputs, checkpoints and gate report matched the accepted build byte for byte. Rebuilding the score task reproduced the validated layout.

The audit verified 15 regenerated inputs, 45 checkpoint signatures and solutions, and 15 selected minima. All 26 pack tests, the 11-arm comparison and the 22 host controls passed. Harbor reproduced the oracle and empty scores, and all five visible greedy ratios matched. The full suite passed 253 tests with seven skips for later tasks.

## Why 350 could not advance

The short solver scored 0.959966 in the two-CPU Docker gate. Its host diagnostic was 0.970725. All eight Docker checks passed. Sol passed its individual check with five valid scores of 0.9748, 0.9752, 0.9805, 0.9738 and 0.9721. None exceeded 1.0.

Composer reached 1,200 seconds with no visible check. The analyzer returned exit code 2. This differs from 900, where the agent ran the checker but its program repeatedly exceeded the per-instance limit. The smaller input did not produce usable evidence for the paired gate. Neither trial was repeated or included in the main analysis.

All 15 inputs regenerated and all 45 checkpoint signatures and solutions validated. Each selected reference matched the best of its three searches. All 26 pack tests and the comparison across 11 arms passed. Every arm scored 1.0 for the oracle and zero for the empty submission on the host. Harbor reproduced both controls on the score arm. All five displayed greedy ratios matched. The full suite passed 253 tests, with seven skips for later tasks.

## Why 900 could not advance

The neighborhood solver scored 0.952688 in Docker. Its separate host score was 0.969723. All eight automated checks passed. Sol passed the headroom check. Its five final visible ratios were 0.9769, 0.9796, 0.9796, 0.9829 and 0.9788, with zero wins against the reference.

Composer reached the 1,200-second agent limit. Its first check returned five invalid results. Each of its next two checks hit the 20-second program limit on all five examples. The last check was incomplete. The paired analyzer returned exit code 2. Composer has no usable win count. Neither trial was repeated, and both stay out of the main analysis.

The six-worker batch took about 88 minutes through Docker. All 45 checkpoints validated and all 15 inputs regenerated exactly. Each selected reference matched a best solution from its three searches. The 26 pack tests and the 11-arm difference check passed. Every arm scored 1.0 for the oracle and zero for the empty submission on the host. Harbor reproduced the controls on the score arm. All five displayed greedy scores matched calibration. The full suite passed 253 tests and skipped seven stored-reference checks for later tasks.

## Why 1440 failed

The two-CPU Docker score was 0.965631 on the ten hidden inputs. The host diagnostic was 0.960955. All eight automated checks passed. Sol beat the reference on all five visible cases. Composer beat it on none. Both agents completed the score trial, so the paired analyzer returned a definitive failure. The maximum is one win per agent.

The generator draws 1430 to 1450 categories. The smaller dimension ranges from 11 to 16 and the conflict probability across types is 0.82. Both searches use the two split moves described below. All 45 checkpoints validated and all 15 regenerated inputs matched. Every selected solution matched a minimum from its three 600-second searches. All 25 pack tests and the 11-arm layout check passed. Each arm scored 1.0 for the oracle and zero for an empty submission on the host.

The full suite with this candidate passed 252 tests. Seven tests for stored references on the remaining tasks skipped. Harbor reproduced the two control scores on the score arm. The visible greedy display matched all five expected ratios. Both headroom trials use that same task.

| Example | Reference bins | Sol bins | Sol ratio | Composer ratio |
| --- | ---: | ---: | ---: | ---: |
| v1 | 2081 | 2063 | 1.0087 | 0.9416 |
| v2 | 2100 | 2090 | 1.0048 | 0.9300 |
| v3 | 2077 | 2059 | 1.0087 | 0.9343 |
| v4 | 2126 | 2124 | 1.0009 | 0.9349 |
| v5 | 2074 | 2061 | 1.0063 | 0.9259 |

The final displayed ratios imply Sol saved 2 to 18 bins. Every visible reference used both category slots in every bin. The split moves eliminated the empty slots seen on 1160, but the reference still left room for improvement. Both trials stay out of the main analysis.

## Why 1420 failed

The official two-CPU mean was 0.9704818522. This exceeds 0.97 by 0.0004818522. The gate compares the unrounded values, so 1420 failed. The host mean was 0.971173. The other seven automated checks passed. No agent trials ran on this build.

All 45 checkpoint signatures and solutions validated. All 15 inputs regenerated, and the selected references matched the minima from their three searches. All 25 pack tests and the 11-arm comparison passed.

## Why 1110 failed

The official two-CPU Docker run scored the short solver at 0.988110, above the 0.97 ceiling. It passed the other seven checks. The host result was 0.964268. The difference between the development runs and this gate makes short-run timing a poor predictor at this scale. No agent trials ran on 1110.

All 15 inputs regenerated exactly. The audit validated all 45 checkpoints and matched each selected reference to the best of its three 600-second searches. All 25 pack tests and the difference check across the 11 arms passed.

## Why 1160 failed

Sol beat the reference on all five visible examples, saving 37 to 52 bins. The limit is one win. The short solver scored 0.965151 in the two-CPU container and all eight automated checks passed, but the separate agent gate rules out promotion.

| Visible example | Reference bins | Sol bins | Final displayed ratio | Single-category bins in reference |
| --- | ---: | ---: | ---: | ---: |
| v1 | 1689 | 1642 | 1.0286 | 251 |
| v2 | 1709 | 1661 | 1.0289 | 269 |
| v3 | 1736 | 1684 | 1.0309 | 330 |
| v4 | 1691 | 1648 | 1.0261 | 249 |
| v5 | 1691 | 1654 | 1.0224 | 222 |

Each final displayed ratio identifies a unique integer bin count for Sol. Composer reached the 1,200-second limit without a complete visible check. The paired analyzer returned exit code 2. Composer's win count remains unknown. Both agents used the same task, each ran once and neither trial enters the main analysis.

The generator draws 1,150 to 1,170 categories. The smaller item dimension ranges from 10 to 16 and the conflict probability between opposite category types is 0.66. The reference and short programs both use the group search described below. The host reachable mean was 0.964126.

All 15 inputs regenerated exactly. All 45 checkpoint signatures and solutions validated. Each reference matched the best of three 600-second searches. All 24 pack tests passed. The 11 arm layouts passed the difference check. On every arm the host oracle scored 1.0 and the empty submission scored zero. Harbor reproduced both results on the score task, and the displayed greedy ratios matched calibration on all five visible examples.

## Why 555 failed

Sol beat the reference on all five visible examples. The limit is one. That rules out 555 even though it passed the two-CPU Docker checks. Composer reached the 1,200-second agent limit without a complete visible check. Its win count is unknown. The paired analyzer returned exit code 2 for incomplete evidence. Each agent ran once. Neither trial enters the main analysis.

| Visible example | Reference bins | Sol bins | Final displayed ratio |
| --- | ---: | ---: | ---: |
| v1 | 795 | 780 | 1.0192 |
| v2 | 802 | 788 | 1.0178 |
| v3 | 783 | 769 | 1.0182 |
| v4 | 806 | 791 | 1.0190 |
| v5 | 796 | 778 | 1.0231 |

Each displayed ratio determines a unique integer bin count given its reference. Both trials used the same score task, with two CPUs and 20 seconds per instance. Only the final visible check counts for headroom.

## Two-CPU Docker checks

| Build | Categories | Greedy | Reachable | FFD | Category pairing | Median reference / bound | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 335 | 325 to 345 | 0.758206 | 0.994031 | 0.759141 | 0.814834 | 1.080009 | Above 0.97 |
| 555 | 545 to 565 | 0.755025 | 0.958859 | 0.759553 | 0.817714 | 1.083848 | Passed all eight checks |
| 1160 | 1150 to 1170 | 0.750935 | 0.965151 | 0.753362 | 0.819601 | 1.074820 | Passed all eight checks |
| 1110 | 1100 to 1120 | 0.719815 | 0.988110 | 0.720265 | 0.794666 | 1.040248 | Above 0.97 |
| 1420 | 1410 to 1430 | 0.719878 | 0.970482 | 0.721341 | 0.796211 | 1.043904 | Above 0.97 |
| 1440 | 1430 to 1450 | 0.719442 | 0.965631 | 0.720086 | 0.794026 | 1.041488 | Passed all eight checks |
| 900 | 895 to 905 | 0.803960 | 0.952688 | 0.806924 | 0.779074 | 1.144439 | Passed all eight checks |
| 350 | 345 to 355 | 0.806334 | 0.959966 | 0.811018 | 0.806598 | 1.132411 | Passed all eight checks |
| 85 | 80 to 90 | 0.809893 | 0.961389 | 0.813639 | 0.809427 | 1.086652 | Passed all eight checks |

For all nine builds, the negative submission scored zero, greedy grading repeated exactly, all ten hidden references exceeded their bounds and every falsefar target exceeded the largest feasible ratio. The gate uses capped per-instance scores. The score display and hidden reward use uncapped ratios.

For 555, all 15 inputs regenerated exactly. All 45 checkpoints matched their search settings and validated. Each reference matched the minimum from its three 600-second searches. All 11 arms passed the layout check and host controls. The separate host reachable means were 0.957976 and 0.963415. The Harbor oracle and empty controls on the score task returned 1.0 and 0.0.

## Rejected second build (335)

| Second build check | Result |
| --- | --- |
| Long searches | 45 validated, three per instance |
| Selected references | All 15 match a minimum-cost long search exactly |
| Short solver, fresh run | 0.9956 on the host |
| Earlier short outputs rescored with the corrected references | 0.9940 capped, 0.9947 uncapped |
| Greedy and strongest simple approach | 0.7582 and 0.8148 |
| References above the lower bound | 10 of 10 hidden instances, median ratio 1.0800 |
| Control submissions | Known solution 1.0 and empty submission 0.0 on every one of 11 versions |
| Test suite | 248 passed, 7 skipped for the other tasks without references |

The first process stopped after the baselines. The restart completed all 45 searches at 00:03 IST on 13 December. An audit showed that the reference builder had included the short run in the selection. That changed two visible examples and one hidden example. The corrected build finished at 01:12 IST using only the three saved 600-second searches per instance. The short solver beat the selected reference on one visible and two hidden instances in the fresh run. Those wins count against the strength of this candidate. The short solver is a local baseline, separate from the two required agent trials.

## Rejected first build

The 100 to 120 category build failed two requirements. The two-CPU container measured the short solver at 0.9864 against the required range of 0.95 to 0.97. Sol also beat the reference on five visible examples. The limit is one per agent.

| Agent | v1 | v2 | v3 | v4 | v5 | Wins |
| --- | --- | --- | --- | --- | --- | --- |
| Sol | 1.0071 | 1.0133 | 1.0068 | 1.0204 | 1.0066 | 5 |
| Composer | 0.8402 | 0.8352 | 0.8418 | 0.8571 | 0.8736 | 0 |

These are the last complete visible checks from the two score trials. The hidden scores play no part in the agent gate. All 15 stored solutions validated and the 11 arm layouts passed the difference check. The rejected build and its reports are archived locally under `jobs/pack-rejected-v1/`.

## Sizing the second build

The exploratory runs below used development seeds outside the study. Each ratio is the number of bins found by one longer search divided by the number found by the short solver. Host load, different seeds and unequal search budgets make these rough estimates. Only the container and fresh agent trials can decide whether the task passes.

| Categories | Seeds | Longer search | Ratios | Mean |
| --- | --- | --- | --- | --- |
| 315 to 335 | 903 to 905 | 95 s | 464/465, 463/468, 452/470 | 0.9830 |
| 345 to 365 | 906 to 908 | 70 s | 499/532, 504/547, 510/531 | 0.9399 |

The first row uses serial short reruns against the saved longer searches. The second row uses serial search pairs. The second build uses 325 to 345 categories, minor loads of 7 to 16 and a conflict probability of 0.45 across category types. The bin capacities, objective, validation rules and all study thresholds stay fixed.

## Selecting 555

Development seeds 921 to 923 compared an 18-second search with a 100-second search. Of the four category ranges tested, only 545 to 565 fell inside the target band on average.

| Categories | Mean ratio |
| --- | ---: |
| 365 to 385 | 0.996248 |
| 425 to 445 | 0.986088 |
| 485 to 505 | 0.977218 |
| 545 to 565 | 0.956794 |

## Testing group moves after 555

Every bin in the five visible references used both category slots. A move that inserts one item from a third category must first displace a whole category. The new search selects categories that could fit into fewer bins, redistributes their items and swaps groups to repair weight or volume violations. It reduced three saved development packings from 464, 463 and 452 bins to 436, 440 and 427 within 5,000 moves. All three validated, but the median reference-to-bound ratio was only 1.019. That motivated testing denser conflicts.

The next screen compared 18-second and 100-second searches again. The Docker column uses a two-CPU short run against the 100-second host result. The smaller item dimension ranges from the listed minimum to 16.

| Categories | Conflict probability | Minimum | Seeds | Host mean | Docker short-run mean |
| --- | ---: | ---: | --- | ---: | ---: |
| 545 to 565 | 0.94 | 7 | 931 | 0.995056 | untested |
| 865 to 885 | 0.80 | 9 | 931 | 0.992331 | untested |
| 1220 to 1240 | 0.66 | 10 | 931 to 933 | 0.967048 | 0.958823 |
| 1150 to 1170 | 0.66 | 10 | 931 to 933 | 0.969835 | 0.966045 |

The first two settings exceeded 0.97 on the first seed. Of the two tested across all three seeds, 1160 left more room for the ratio to fall when the reference gets three 600-second searches. Its Docker comparisons ranged from 0.964484 to 0.966891. The official container result for 1160 appears above.

## Testing split moves after 1160

The search left 222 to 330 bins with one category on each visible example. It could exchange whole groups and redistribute items between two bins that already held the same category. It often left a group intact when it needed to split across two bins.

The revised solver has two ways to split a group when a bin overflows. The first trades part of a group for a group in another bin. The second moves part directly into an unused category slot. Both versions started from the same saved 100-second development solutions and ran for 25,000 moves with seed 42. The table reports bin counts. The last column uses both moves together.

| Development seed | Saved solution | First move only | Both moves |
| --- | ---: | ---: | ---: |
| 931 | 1738 | 1694 | 1673 |
| 932 | 1723 | 1687 | 1666 |
| 933 | 1745 | 1687 | 1665 |

The task validator accepted all six results. With both moves, every bin used both category slots on these three seeds. These runs measure improvements to existing solutions. The timed comparisons start from scratch.

## Selecting 1110 for full calibration

The next screen used the same solver for the short and long searches, with 18 and 100 seconds respectively. Each row uses the same saved long result for all three comparisons. The first Docker screen mounted the output directory from the host. The last column uses the actual grader with temporary storage inside a two-CPU container. It ran ten development cases in one batch, interleaving the three main settings. Timing also differed between runs, so the table cannot isolate the cost of the host mount.

| Categories | Conflict probability | Minimum | Seeds | Host | Docker with host mount | Docker grader |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| 840 to 860 | 0.82 | 10 | 931 | 0.998388 | untested | untested |
| 1150 to 1170 | 0.66 | 10 | 931 | 0.970845 | 0.959101 | untested |
| 1110 to 1130 | 0.87 | 11 | 931 | 0.983861 | 0.957533 | 0.969947 |
| 1100 to 1120 | 0.82 | 11 | 931 to 933 | 0.981614 | 0.975513 | 0.952665 |
| 1130 to 1150 | 0.82 | 11 | 931 to 933 | 0.984378 | 0.980715 | 0.947824 |
| 1190 to 1210 | 0.82 | 11 | 931 to 933 | 0.984730 | 0.925873 | 0.942284 |

Of the three settings tested on all three seeds, only 1110 fell inside the target band in the grader. Its three ratios were 0.975405, 0.919147 and 0.963443. All three solutions validated. The spread makes the choice uncertain, especially since the full reference gets three 600-second searches. The development comparisons do not establish a pass.

## Increasing the scale after 1110

The next comparison held the split moves, conflict probability of 0.82 and smaller dimension of 11 to 16 fixed. The Docker grader ran ten development cases in one batch. Each short solution validated and finished within the per-instance limit.

| Categories | Development seeds | Host mean | Docker grader mean |
| --- | --- | ---: | ---: |
| 1270 to 1290 | 932 to 935 | 0.980960 | 0.980576 |
| 1340 to 1360 | 931 to 933 | 0.972250 | 0.973023 |
| 1410 to 1430 | 931 to 933 | 0.973279 | 0.972374 |

The host entered maintenance sleep twice during the first comparison at 1280, seed 931. That run took over 20 minutes for a nominal 118-second pair. Its host ratio of 0.842152 stays out of the means. The other ten pairs ran without that interruption.

Both larger settings still averaged above 0.97 against one 100-second search. The difference between their Docker means was under 0.001. The larger setting, 1420, went forward because all three longer searches still improved after 85 seconds. The full gate uses the best of three 600-second searches on separate inputs.

## Narrowing the range after 1420

The solver and all generator parameters except the category range stayed fixed. The Docker comparisons use the same grader and the same saved 100-second solutions as the host comparisons. All twenty Docker submissions validated within 20 seconds each.

| Categories | Development seeds | Host mean | Docker grader mean | Median reference / bound |
| --- | --- | ---: | ---: | ---: |
| 1470 to 1490 | 931 to 935 | 0.945086 | 0.936105 | 1.047919 |
| 1500 to 1520 | 931 to 935 | 0.939107 | 0.940078 | 1.046853 |
| 1430 to 1450 | 931 to 940 | 0.965172 | 0.949533 | 1.046069 |

Both larger settings fell below 0.95 in both comparisons. The next full calibration uses 1440. Its Docker mean was also below 0.95, with scores ranging from 0.916121 to 0.969935. Its host mean was inside the band. This puts 1440 close to the lower limit in development and only 20 categories above the previous build, which exceeded the upper limit in the official gate.

## Sensitivity to development seeds

The table below reuses the saved 100-second solutions and short Docker grades. Each endpoint drops one development seed and averages the remaining scores. The last two columns score the cheap solvers independently on the same inputs.

| Build | Seeds | Lowest mean | Highest mean | FFD | Category pairing |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1420 | 3 | 0.970489 | 0.976146 | 0.722999 | 0.797026 |
| 1440 | 10 | 0.947266 | 0.953245 | 0.723488 | 0.798634 |
| 1480 | 5 | 0.930852 | 0.941035 | 0.721621 | 0.798336 |
| 1510 | 5 | 0.933733 | 0.945068 | 0.722130 | 0.800666 |

Neither cheap solver beat the longer search on any of the 23 development inputs. Dropping one seed never brought 1420 down to 0.97 or either larger build up to 0.95. The range for 1440 crosses 0.95. These ranges describe how much one observation can move the mean. They do not estimate the probability of passing the full gate.

## Testing local set covering after 1440

The next generator shuffles the categories into groups of ten, with a possible smaller final group. Each within-group pair is compatible with probability 0.7. Up to two pairs link consecutive groups. All other pairs conflict. Categories have four to six items each, with major loads of 23 to 41 and minor loads of 10 to 18. The two capacities, the two-category limit, the validator, the lower bound and the scoring rules stay fixed.

The solver starts with a feasible packing. It groups categories by shared compatible neighbors, then takes the bins touching one group and enumerates maximal feasible bins for their items. A set covering model selects fewer bins if it can. When several selected bins contain the same item, only the first keeps it. Dropping items preserves feasibility. Later passes can repack several neighboring groups together. This procedure gives a feasible solution without claiming a global optimum.

The first fixed-work test reduced three development packings from 486, 490 and 509 bins to 408, 411 and 425. The timed screen used the same new solver for both budgets and reused the 100-second solutions for the Docker comparison.

| Categories | Development seeds | Host mean | Docker grader mean | Greedy | Better baseline per input |
| --- | --- | ---: | ---: | ---: | ---: |
| 595 to 605 | 951 | 0.979394 | 0.974668 | 0.809619 | 0.804781 |
| 685 to 695 | 951 to 953 | 0.983734 | 0.979974 | 0.807467 | 0.811235 |
| 745 to 755 | 951 to 953 | 0.981877 | 0.978938 | 0.806553 | 0.808882 |
| 845 to 855 | 951 to 956 | 0.984894 | 0.981521 | 0.808238 | 0.815743 |
| 895 to 905 | 951 to 957 | 0.977011 | 0.956870 | 0.811177 | 0.814313 |
| 995 to 1005 | 951 to 955 | 0.960598 | 0.935332 | 0.808462 | 0.814927 |
| 1095 to 1105 | 951 to 955 | 0.950579 | 0.931640 | 0.814550 | 0.816635 |

Only 900 averaged between 0.95 and 0.97 in the Docker screen. Its individual values ranged from 0.94011 to 0.97131. The full calibration uses six workers for the long searches, up from four. Each instance still gets three independent 600-second searches. Baseline runs and Docker grading remain serial.

## Reducing input size after 900

The next generator uses five to seven items per category, up from four to six. This gives each pair of compatible categories more ways to fill a bin, so the covering solver has more combinations to search even with fewer categories. The solver, capacities and rules stay the same.

| Categories | Development seeds | Host mean | Docker grader mean | Greedy | Better baseline per input |
| --- | --- | ---: | ---: | ---: | ---: |
| 295 to 305 | 961 to 964 | 0.974998 | 0.973984 | 0.812828 | 0.821846 |
| 345 to 355 | 961 to 963 | 0.976924 | 0.971218 | 0.818247 | 0.816243 |
| 395 to 405 | 961 to 963 | 0.970025 | 0.966568 | 0.818580 | 0.819341 |

The first development case for 350 had 2,106 items and 61,324 conflict pairs. For comparison, the first case for 900 had 4,512 items and 399,758 pairs. A smaller input might help with the program timeouts, though these runs cannot identify their cause.

Only 400 was inside the band in this screen. The full calibration uses 350 to test a smaller input and leave more room above 0.95 as the reference improves. On the three 350 cases the longer solver still saved one, four and seven bins respectively after the first 60 seconds.

## Testing smaller inputs after 350

A first case with 85 to 95 categories and seven to nine items per category scored 0.866359 on the host. The smaller range of six to eight items per category produced the following results with the same solver.

| Categories | Development seeds | Host mean | Docker grader mean | Greedy | Better baseline per input |
| --- | --- | ---: | ---: | ---: | ---: |
| 80 to 90 | 971 to 975 | 0.967821 | 0.966462 | 0.814364 | 0.824462 |
| 115 to 125 | 971 to 975 | 0.976599 | 0.964328 | 0.819867 | 0.826259 |

Both Docker means were in range. The full calibration used 85. Its five development inputs contained 568 to 631 items and 3,066 to 3,710 conflict pairs. Their JSON files ranged from 53,688 to 62,698 bytes. The smaller input keeps the cost of reading and exploring an example low. It cannot guarantee a complete agent check.
