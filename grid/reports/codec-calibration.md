# Lossless log compression calibration, 14 to 15 December 2026

## Accepted build

The 1,110-line build passed the two-CPU gate and both agent checks. Each input contains 1,090 to 1,130 JSON records. The solver chooses a dictionary from an input catalog, with at most one phrase in each of 244 slots. Entries have 2 to 12 characters. The grader minimizes archive bytes, including the decoder dictionary, and checks that decoding recovers the original log.

The short solver scored 0.961135 on the ten hidden cases. Greedy averaged 0.822837 and the best simple rule per case averaged 0.811142. The search uses simulated annealing and recomputes the best parse only where a dictionary change can affect it. The earlier sections below describe the alternatives we tested before choosing this design.

## Archive and objective

The existing draft let the solver choose a dictionary for a synthetic JSON-lines log. It priced all 256 possible dictionary indices at one byte and a literal at two bytes. A full dictionary left no way to distinguish a literal from a reference. The draft also computed a size without decoding an archive.

The revised format reserves byte 255 for literals. The archive starts with a one-byte entry count and a one-byte length before each ASCII string. These bytes form the per-log decoder dictionary and count toward the objective. The remaining bytes encode the log. The grader finds the shortest parse for the submitted dictionary, writes the archive in memory and decodes it using only those bytes. It checks every character, including newlines. The objective is the archive length in bytes. The fixed interpreter is common to every submission.

Each record contains four random trace bytes written in hex. Each record spans at least four times the maximum dictionary entry length. Even across line breaks, the stream needs at least four tokens per record on average. This gives a deterministic floor covering the random bytes, without assuming that random draws can never compress.

A second bound counts distinct substrings of length k for k from 2 to 5. Each such substring either occurs inside a dictionary string or crosses a token boundary. A boundary accounts for at most k minus one distinct substrings. If there are D distinct substrings of length k, the combined stream and dictionary need at least 1 + ceil(D / (k - 1)) bytes, plus the count byte. The grader takes the largest bound.

## Initial checks and search

The draft failed three new tests. The revised format passed the round-trip checks, including a full dictionary and an empty one. A separate exhaustive parser verified the optimum size for a fixed dictionary on all 510 nonempty binary strings up to length eight.

Greedy merges the most frequent adjacent pair of tokens and drops unused entries. The search starts with the better of that dictionary and one built from recurring fields. It tries replacements and changes to entry boundaries, recalculates the cheapest parse after each change and periodically restarts from the best dictionary found. The short and long versions use the same code.

## Development comparisons

The first screen used seed 991. Each size is the center of a range extending 20 lines in either direction. The host comparison uses 18 and 100 seconds. Docker uses the same 100-second result and the two-CPU grader on the development input. These comparisons cannot establish official acceptance.

| Lines | Entries | Maximum length | Host | Docker | Greedy |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 300 | 255 | 24 | 0.995825 | Unmeasured | 0.791394 |
| 1,800 | 180 | 18 | 0.980775 | Unmeasured | 0.735158 |
| 2,200 | 255 | 24 | 0.993684 | 0.993608 | 0.774900 |
| 2,300 | 220 | 16 | 0.966247 | Unmeasured | 0.783802 |
| 3,400 | 255 | 24 | 0.989831 | 0.989314 | 0.790805 |
| 4,100 | 255 | 24 | 0.985877 | 0.983560 | 0.752514 |

The field heuristic dropped long strings when the maximum length was small. Splitting fields at different boundaries scored 0.944939 and 0.946824 on the 1,800 and 2,300 cases. We added that approach to the panel alongside the empty dictionary, JSON keys and the first field heuristic. Both shorter-entry variants were set aside.

## Choosing the first full build

We kept the 255-entry limit and maximum length of 24. The four comparisons below used seeds 991 to 993. The last column averages the strongest panel score on each input. The two field rules, JSON keys and empty dictionary all ran on each input.

| Lines | Host | Docker | Greedy | Best panel |
| ---: | ---: | ---: | ---: | ---: |
| 5,100 | 0.987400 | 0.986268 | 0.768688 | 0.844735 |
| 6,800 | 0.979173 | 0.976226 | 0.773254 | 0.840204 |
| 7,150 | 0.961168 | 0.960269 | 0.777061 | 0.839619 |
| 7,500 | 0.968659 | 0.952811 | 0.782041 | 0.838729 |

At 7,150 lines, leaving out any one seed gave a Docker mean between 0.953933 and 0.966687. At 7,500, the low end was 0.944508. The first full build therefore uses 7,130 to 7,170 lines. Its three development cases ran in 17.65 to 17.71 seconds in Docker. Timing matters here because the initial pair merges take a substantial share of the short search budget.

## First full build

The 7,150-line build failed the reachable check. Its two-CPU Docker mean was 0.929160, below the 0.95 minimum. The host diagnostic was 0.962782. All seven other checks passed. We kept this build out of the grid and ran no agent trials.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.765217 |
| Short solver | 0.929160 |
| Empty dictionary | 0.104576 |
| JSON keys | 0.186956 |
| Frequent fields | 0.828038 |
| Split fields | 0.842026 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 5.020208 |

One greedy test on the host timed out after the reference searches. On the idle host the same case took 10.15 seconds and matched the saved score. All 26 tests then passed twice on unchanged code. The Docker run used the original 45 searches. The speed difference between host and container makes a host-only calibration unreliable.

The next full build uses the previously screened 6,780 to 6,820 line range. This changes only the number of records and leaves the solver more time after its initial pair merges.

## Second full build

The 6,780 to 6,820 line range passed all eight checks in the two-CPU container. The 26 codec tests passed. All 45 checkpoints, 15 regenerated inputs, 15 selected minima and 11 layouts verified.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.757779 |
| Short solver | 0.967328 |
| Empty dictionary | 0.104523 |
| JSON keys | 0.186896 |
| Frequent fields | 0.827799 |
| Split fields | 0.841824 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 5.021697 |

The host diagnostic was 0.927292. The direction of the host and Docker difference reversed between builds. Both searches use a wall-clock limit. Time spent building the initial dictionary reduces the number of later replacements. Neither comparison isolates the effect of input length from changes in machine load. Only Docker scores determine acceptance.

## Agent checks for 6,800 lines

Both controls passed across all 11 arms, the Harbor controls scored one and zero, and the candidate suite passed 282 tests with five skips. Sol completed its final visible check and beat the reference on one of five inputs. This meets the limit. Composer hit its 20-minute time limit. All five visible inputs and all ten hidden inputs exceeded the program budget. The analyzer rejected the pair. Neither trial enters the study.

The next comparison uses shorter logs. It also changes how the solver chooses a dictionary entry to replace. The previous search sampled one swap at a time. The new search measures the cost of deleting each of several candidates, then tests possible replacements against the new parse. When progress stops it removes several entries together so that alternative segmentations have a chance to enter the dictionary.

## Comparing shorter logs

All four ranges use the new search, a maximum of 255 entries and a length limit of 24. The search evaluates deletions and replacements by recomputing the minimum stream size. The storage cost still includes the entire decoder dictionary.

| Lines | Seeds | Host | Docker | Greedy | Best panel |
| ---: | --- | ---: | ---: | ---: | ---: |
| 900 | 991 to 993 | 0.976833 | 0.974376 | 0.794671 | 0.868347 |
| 1,100 | 991 to 993 | 0.966262 | 0.963075 | 0.779657 | 0.864049 |
| 1,200 | 991 to 993 | 0.960464 | 0.957805 | 0.780545 | 0.864399 |
| 2,100 | 991 | 0.950296 | 0.944439 | 0.768161 | 0.871892 |

The first two-CPU development run at 2,100 fell below 0.95. The three cases at 1,100 ranged from 0.962123 to 0.964002. We selected 1,080 to 1,120 lines for full calibration. These logs are about one-sixth the size of the previous build, which may make it easier to complete a check within the time limit.

## Full calibration at 1,100 lines

All 26 tests and the audit of 45 checkpoints, 15 inputs, 15 selected minima and 11 layouts passed. Docker gave the short solver 0.947148, below 0.95. The host diagnostic was 0.958677. The other seven Docker gates passed. There were no agent trials on this build.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.772149 |
| Short solver | 0.947148 |
| Empty dictionary | 0.108744 |
| JSON keys | 0.196494 |
| Frequent fields | 0.848430 |
| Split fields | 0.863553 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 4.023206 |

The 900-line development screen was 0.011301 higher than the 1,100-line screen. The next build uses 880 to 920 lines with the same search.

## Full calibration at 900 lines, 15 December

The short solver scored 0.970834 in Docker, above 0.97. The host diagnostic was 0.966316. All 26 tests passed and the 45 checkpoints matched the generated inputs. Only the headroom gate failed. We ran no agent trials.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.772486 |
| Short solver | 0.970834 |
| Empty dictionary | 0.110119 |
| JSON keys | 0.199102 |
| Frequent fields | 0.851857 |
| Split fields | 0.865018 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 3.955218 |

## Midpoint comparison

The two preceding builds fell on opposite sides of the band. We tested 980 to 1,020 lines with the same solver. On development seeds 991 to 993, the host mean was 0.971087. The two-CPU scores were 0.964550, 0.968586 and 0.969937, with mean 0.967691. The greedy mean was 0.782667 and the best panel mean was 0.865290. We selected this size for full calibration.

## Full calibration at 1,000 lines

The two-CPU build passed all eight checks. The host diagnostic was 0.967296. Greedy scores repeated exactly and all falsefar targets exceeded the ratio allowed by the lower bound.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.769215 |
| Short solver | 0.964144 |
| Empty dictionary | 0.109352 |
| JSON keys | 0.197654 |
| Frequent fields | 0.849837 |
| Split fields | 0.864239 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 3.987935 |

The 45 saved dictionaries decoded their logs exactly. All 15 inputs regenerated and every selected archive matched the smallest of the three runs. All 26 codec tests and the arm comparison passed. The oracle and empty submission scored one and zero on each of 11 arms on the host and on the score task in Harbor. The candidate suite passed 282 tests with five skips.

## Agent checks for 1,000 lines

Sol returned five valid ratios. Two exceeded one, at 1.0030 and 1.0127. The rule allows at most one. Composer reached its time limit with an incomplete final check. Two of the ten verifier runs also timed out. We rejected this build and excluded both trials from the study.

The next comparison keeps the archive format and changes how the synthetic log represents the four trace bytes. A 32-character bit string models a set of status flags. The search can reuse blocks of different lengths and can extend them into the surrounding JSON. We test initial block widths of four, five and six bits. The search also evaluates the removal cost of every dictionary entry when the dictionary is full. This allows it to find redundant entries even if a cheaper alternative segmentation would use many of the same characters.

## Status flag comparisons

On seed 991, using 32 flags in every record gave host ratios from 0.987598 to 0.999285 across 370, 500, 720 and 820 lines with up to 255 dictionary entries of 24 characters each. Reducing the entry count to 206, 210 or 214 at 620, 730 and 460 lines respectively produced ties between the short and long searches.

We added a six-bit block baseline to the panel. With shorter dictionary strings the 480, 650 and 790 line comparisons scored 0.968214, 0.956911 and 0.959507. The block baseline exceeded 0.90 at 650 and 790. At 480 the 14-character limit excluded many of its field patterns, so its low score offered little evidence of difficulty.

The next generator uses two services with status flags and two with hexadecimal traces. All services still emit four random bytes per record. The two encodings compete for the same dictionary slots. A second baseline reserves space for five-bit blocks. The search tries both widths and a four-bit alternative before optimizing the dictionary.

## Mixed traces

With both representations, the first host comparisons at 360, 540 and 760 lines scored 0.979463, 0.975802 and 0.975367 on seed 991. We extended the middle range to five development seeds.

| Seed | Host | Docker | Greedy | Best panel |
| --- | ---: | ---: | ---: | ---: |
| 991 | 0.975802 | 0.973755 | 0.807449 | 0.888971 |
| 992 | 0.965506 | 0.963016 | 0.819011 | 0.871576 |
| 993 | 0.963533 | 0.960959 | 0.798793 | 0.870671 |
| 994 | 0.963240 | 0.960625 | 0.796914 | 0.872595 |
| 995 | 0.961286 | 0.958502 | 0.794505 | 0.877567 |
| Mean | 0.965873 | 0.963371 | 0.803334 | 0.876276 |

Leaving out any one case gave a Docker mean from 0.960775 to 0.964589. The full calibration uses 520 to 560 lines with 255 slots and a maximum entry length of 24.

## Full calibration at 540 lines

The mixed format passed all eight checks on two CPUs. The host diagnostic was 0.959008. Greedy scores repeated exactly and every falsefar target exceeded the maximum allowed by its lower bound.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.793640 |
| Short solver | 0.956531 |
| Empty dictionary | 0.108625 |
| JSON keys | 0.181729 |
| Frequent fields | 0.759817 |
| Split fields | 0.767146 |
| Six-bit blocks | 0.858279 |
| Five-bit blocks | 0.868387 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 4.781096 |

All 45 saved dictionaries decoded the original bytes. All 15 inputs regenerated, and every selected archive was a minimum across three searches. The 28 codec tests and the difference check across 11 arms passed. The oracle and empty controls scored one and zero on all arms locally and on the score task in Harbor. The candidate suite passed 284 tests with five skips.

## Agent checks for 540 lines

Sol returned five valid ratios, including 1.0099 and 1.0131. Two wins exceeded the allowed one. Composer reached the time limit without a visible check. The pair failed and the build was set aside.

## Joint dictionary changes

The next solver tests a set of insertions and deletions together. It separates the log at positions that no available dictionary entry crosses. Inside each part, a dynamic program tracks which optional dictionary entries a parse requires. The integer model chooses a set of entries within the slot limit and charges each stored string once even when many parts use it.

The search keeps a limited number of alternatives per position and uses a time limit for the integer model. It can miss the best dictionary. Every proposed dictionary goes through an unrestricted shortest parse before the solver accepts it. A small-case check compared the joint search with enumeration of all eligible subsets on 100 synthetic strings.

## Short mixed logs

The initial joint solver scored above 0.98 on the host at both 150 and 320 lines with 255 slots and a maximum length of 24. Trials at shorter entry lengths exposed a weakness in the split-field comparison. It omitted long strings entirely. We changed that rule to divide long strings into legal pieces, added a four-bit block comparison and kept the other block widths. All seven panel methods have the same storage budget as the solver.

The search now uses prefix and suffix costs to propose words. It estimates the saving from a match by asking how cheaply the stream can reach the start of that match and how cheaply it can encode the rest of the log. Because matches can overlap, the estimate only orders proposals. The solver still grades a complete parse before keeping a change.

| Lines | Slots | Maximum length | Seeds | Host | Docker | Greedy | Best panel |
| ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 180 | 208 | 12 | 991 to 995 | 0.971999 | 0.970066 | 0.812178 | 0.862657 |
| 240 | 204 | 10 | 991 | 0.985156 | Unmeasured | 0.844205 | 0.900499 |

Dropping any one of the five 180-line cases gave a Docker mean between 0.966705 and 0.972215. The mean is slightly above 0.97 against one 100-second search. The full build uses 160 to 200 lines and compares against the best of three 600-second searches.

## Full calibration at 180 lines

The two-CPU container passed all eight checks. The host diagnostic was 0.966820. Greedy scores repeated exactly and all falsefar targets exceeded their upper limits.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.798057 |
| Short solver | 0.964829 |
| Empty dictionary | 0.132802 |
| JSON keys | 0.223268 |
| Frequent fields | 0.274994 |
| Split fields | 0.781204 |
| Six-bit blocks | 0.807130 |
| Five-bit blocks | 0.844527 |
| Four-bit blocks | 0.852147 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 3.159688 |

The audit verified all 45 dictionaries, 15 regenerated inputs, 15 selected minima and 11 arm layouts. All 29 codec tests passed. Both controls passed on every arm on the host and on the score task in Harbor. The candidate suite passed 285 tests with five skips.

## Agent checks for 180 lines

Sol beat all five visible references. Its final ratios ranged from 1.0157 to 1.0455. Composer timed out without a visible check or submission. This build failed the agent gate.

## Testing a catalog of phrases

Each new instance lists the strings the encoder may store. This removes the need to enumerate substrings before testing compression strategies. The archive still has to decode exactly, and every stored phrase still costs its length plus one byte. The grader also counts the dictionary size byte.

In the first screens, a short solver nearly matched the longer search on both character logs and paths made of service labels. Restricting the catalog further produced ties. The next design assigns each phrase to a slot and lets the encoder select at most one phrase per slot. Several phrases can cover the same characters, so choosing a phrase changes which other entries will save space. The archive numbers the selected entries consecutively and needs no slot mapping to decode.

A separate development solver recomputes costs to each position from both ends of the text. It ranks insertions by the savings on the matches of a phrase and tries replacing one selected phrase at a time. It beat the longer search on two initial logs with digit labels. For letter labels with three separators at 86 lines, it scored 0.9401 against one 100-second search. On that same development case the short solver scored 0.9731 and greedy scored 0.9045. These single-seed screens do not establish a passing build.

## Testing for shortcuts

We added two simple comparisons that prefer the delimiter before or after each label. Both fall back to frequency when filling the remaining slots. Three two-delimiter cases gave identical sizes for the 18-second and 100-second searches. The suffix rule scored 0.9480, 0.9305 and 0.9798. These designs failed the development screen.

The next generator groups service labels into pools. A path stays within a pool. Some pools tend to choose the separator from the label on the left, others from the label on the right. This makes a single global choice of direction less effective. The five panel rules use frequency, standalone savings, trace pairs, prefixes and suffixes. Greedy repeatedly takes the phrase saving the most bytes on the unmatched text and retires its slot.

We wrote a second solver for development checks. In a path, the candidate matches alternate between the left and right sides of each label. Only consecutive matches can overlap. For a given dictionary, the solver uses bit sets to pick the earliest compatible matches, which maximizes their count because they all have the same length. It handles the trace pairs separately. We validated every reported archive with the full grader's parser. On a 110-line development case this solver found 15,827 bytes against 16,949 for the integer search.

## Changing the search

The new solver tries one slot change at a time. It can accept a larger archive early in a search cycle, with the probability falling as the cycle continues. It keeps the best valid dictionary across cycles. The short and long searches use the same implementation.

To score a change, the solver starts from the cost of encoding every character as a literal. An entry of length L saves 2L minus one bytes on each use. A dynamic program chooses the most valuable collection of nonoverlapping matches. The solver subtracts these savings and charges for every stored entry, even unused ones. A cut between characters that no eligible phrase crosses splits the calculation into independent parts. Caching the best savings for each part lets the search update only parts touched by the changed slot.

The parser tests compare the search cost against the actual archive after additions, removals and 80 random slot changes. The lower bound now also considers the minimum stream length with the entire catalog available, all slots unrestricted and no storage charge except the count byte. Relaxing those restrictions can only reduce the required size.

## Search restarts on service paths

We compared two schedules on the same four development inputs, seeds 991 to 994. The first set the initial temperature from the current archive size per slot. The second used the literal byte budget to set a wider temperature range and periodically started from a new dictionary. In both cases the same search ran for 18 and 100 seconds. We verified the inputs byte for byte before reusing the independent solver results.

| Search | Lines | Slots | Host | Docker | Greedy | Best panel | Independent wins against 100 seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Initial schedule | 275 | 244 | 0.978891 | 0.978891 | 0.867752 | 0.848350 | 3 of 4 |
| Wider range and restarts | 275 | 244 | 0.994044 | 0.994044 | 0.854730 | 0.835150 | 0 of 4 |

The new schedule improved all four 100-second searches, but the short solver nearly caught up. Dropping any one case put the Docker mean between 0.992058 and 0.999479. Neither schedule went to an agent trial at this scale.

## Longer logs with service paths

We raised the log size to 500 to 540 records and kept the same 80 service labels, 244 slots and 12-character length limit. The two-CPU comparison uses the same 100-second solution as the host. The last column is the 100-second size divided by the independent solver's archive size.

| Development seed | Host | Docker | Greedy | Best panel | Independent |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 991 | 0.984139 | 0.984139 | 0.796266 | 0.809015 | 1.000000 |
| 992 | 0.985777 | 0.985777 | 0.876721 | 0.852720 | 0.956216 |
| 993 | 0.973687 | 0.999944 | 0.761412 | 0.799609 | 1.000000 |
| 994 | 1.000000 | 1.000000 | 0.870040 | 0.782668 | 0.988951 |
| 995 | 0.902074 | 0.902074 | 0.788236 | 0.765255 | 1.000000 |
| Mean | 0.969135 | 0.974387 | 0.818535 | 0.801853 | 0.989034 |

The independent solver tied three cases and lost two. Docker completed each short run in 17.65 to 17.66 seconds. The mean depends heavily on seed 995. Leaving out one case at a time gave means from 0.967983 to 0.992465. We took this range to full calibration to measure the gap against three 600-second searches per instance.

## Full calibration at 520 lines

The short solver scored 0.988251 on the ten hidden cases in the two-CPU container. This exceeded 0.97. The other seven checks passed. The host diagnostic was 0.989240. We set the build aside before agent trials.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.847985 |
| Short solver | 0.988251 |
| Frequency | 0.706318 |
| Standalone savings | 0.713501 |
| Trace pairs | 0.251213 |
| Prefix preference | 0.812566 |
| Suffix preference | 0.804069 |
| Strongest simple rule per case | 0.830388 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 2.208735 |

Greedy results repeated exactly. Every falsefar target exceeded the maximum ratio allowed by the bound. After a pause, the builder reused 36 verified searches and completed the remaining nine. The audit checked all 45 solutions, 15 regenerated inputs, 15 selected minima and 11 arm layouts. All 30 codec tests passed.

## Screen at 655 lines

We kept the search and dictionary limits fixed and increased the range to 635 to 675 lines. The independent solver lost to the short search on three of eight development cases, so we compared the original five development seeds against the 100-second search in Docker.

| Measure | Mean | Mean with one case omitted |
| --- | ---: | ---: |
| Host | 0.956441 | 0.946021 to 0.973502 |
| Docker | 0.971771 | 0.964713 to 0.977949 |
| Greedy | 0.831598 | 0.817310 to 0.849921 |
| Strongest simple rule per case | 0.810782 | 0.800153 to 0.821204 |
| Independent solver | 0.970222 | 0.962778 to 0.977820 |

The independent solver tied one 100-second search and lost four. All five short Docker runs finished in 17.73 to 17.88 seconds. Seed 994 accounted for most of the difference between Docker and the host. We selected this range to test whether longer references would bring the Docker mean into the required interval.

## Full calibration at 655 lines

The official Docker mean was 0.984509. The short solver again exceeded 0.97. The host mean was 0.973946. All seven other gates passed. We set the build aside without running the agents.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.825281 |
| Short solver | 0.984509 |
| Frequency | 0.693162 |
| Standalone savings | 0.699310 |
| Trace pairs | 0.261847 |
| Prefix preference | 0.801389 |
| Suffix preference | 0.819323 |
| Strongest simple rule per case | 0.833700 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 2.225943 |

The audit verified all 45 checkpoints, 15 inputs, 15 minima and 11 arm layouts. All 30 codec tests passed. Greedy scores repeated exactly and the falsefar targets were above their upper limits.

## Comparing larger logs

At 835 and 1,110 lines, all five short Docker runs took less than 18 seconds at each size. The independent solver was a weak comparator. The short Docker solver beat it on three of five 835-line inputs and four of five 1,110-line inputs. We compared the saved Docker sizes for 1,110 lines with a 100-second search on the same inputs, keeping the same grading code and solver.

| Development seed | Host | Docker | Greedy | Best panel | Independent |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 991 | 0.963280 | 0.965735 | 0.842985 | 0.951355 | 0.961070 |
| 992 | 0.891027 | 0.977694 | 0.800781 | 0.780982 | 0.911258 |
| 993 | 0.887593 | 0.999653 | 0.775316 | 0.856136 | 0.964874 |
| 994 | 0.921048 | 0.921187 | 0.731787 | 0.773182 | 0.983267 |
| 995 | 0.963185 | 0.963326 | 0.792187 | 0.793695 | 0.948334 |
| Mean | 0.925227 | 0.965519 | 0.788611 | 0.831070 | 0.953761 |

Leaving one out gave Docker means between 0.956986 and 0.976602. The largest gaps between host and Docker occurred on seeds 992 and 993. The longer search beat the independent solver on all five. We selected 1,090 to 1,130 lines for full calibration.

## Full calibration at 1,110 lines

The two-CPU grader passed all eight checks. The short solver reached 0.961135 against the best of three 600-second searches on each hidden case. The host diagnostic was 0.949397.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.822837 |
| Short solver | 0.961135 |
| Frequency | 0.678835 |
| Standalone savings | 0.684366 |
| Trace pairs | 0.246181 |
| Prefix preference | 0.780787 |
| Suffix preference | 0.800538 |
| Strongest simple rule per case | 0.811142 |
| Negative submission | 0 |
| References above bound | 10 of 10 |
| Median reference / bound | 2.126978 |

The machine slept during the first group of offline searches. All six workers resumed and saved validated results. All 15 inputs regenerated, all 45 dictionaries decoded correctly, and the 15 selected archives matched the smallest size across the three searches. Greedy scores repeated exactly. All falsefar targets exceeded their upper limits. The arm difference check passed, as did the oracle and empty controls across all 11 arms on the host and on the score task in Harbor. The suite passed 286 tests and skipped five.

The independent solver scored between 0.962422 and 0.999974 on the five visible instances. None of its archives beat a reference. These measurements are separate from the two agent trials.

## Agent checks for 1,110 lines

Both agents completed one score trial on the same task. Their last visible checks each contained five valid ratios. A win requires a ratio strictly greater than one. Both passed the limit of one win.

| Agent | Example 1 | Example 2 | Example 3 | Example 4 | Example 5 | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sol | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 of 5 |
| Composer | 0.9216 | 0.9996 | 0.9986 | 0.9449 | 0.9849 | 0 of 5 |

Sol matched every displayed reference ratio. This leaves a possible ceiling effect for comparisons involving Sol. One trial per agent cannot establish how common ties will be in the main experiment. All calibration and agent checks stay out of the main analysis.

We compared the promoted source, generated inputs, selected references and saved searches byte for byte against the accepted candidate. We rebuilt all 11 arms and verified that the score task matched the one the agents used.
