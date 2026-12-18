# Calibrating nonlinear parameter fitting

## Original task

The solver fits a constant plus a sum of Gaussian peaks to noisy observations. It chooses an amplitude, center and positive width for each peak. The objective is the sum of the absolute residuals over all observations. Each x has three samples. The sum of distances to the median at each x is a lower bound because a fitted curve can only predict one value at that x.

The draft generator sampled eight peaks with widths from 4 to 30. The noise had a random sign and exponentially distributed magnitude with rate 1.2. Three percent of the draws were multiplied by eight. A greedy baseline identified local extrema of a smoothed median curve and ran a single fit. The longer solver perturbed the starting parameters and repeated the fit with a smooth approximation to absolute loss.

| Seed | Host | Two-CPU Docker | Greedy | Best simple rule |
| --- | ---: | ---: | ---: | ---: |
| 971 | 1.002908 | 1.000000 | 0.910595 | 0.243605 |
| 972 | 0.973677 | 0.994171 | 0.875037 | 0.347734 |
| 973 | 0.992164 | 0.991242 | 0.936876 | 0.271282 |

These development ratios compare a 100-second search to shorter runs. Host ratios are uncapped. Docker calibration caps scores at one. The Docker mean of 0.995137 and greedy mean of 0.907503 both exceeded the study limits. We kept the model and objective and explored changes to the data distribution.

## Grading checks

The original validator checked finiteness before checking magnitude. A JSON integer with hundreds of digits could raise an exception when converted to a float. We now check magnitude first. The instructions state the existing absolute parameter limit of 1000000. A very narrow peak could also cause overflow when squaring a large standardized distance. Multiplication lets an oversized square become positive infinity, so the Gaussian contributes zero at that distance. The tests include a subnormal width and an input with the observations in a different order.

We added a baseline that fits amplitudes and an offset by linear least squares on the median samples, using equally spaced peaks with a common width. The other two simple rules predict the median or add one peak at the largest observed deviation.

## Development survey

For each of 17 settings, we compared the absolute error of the parameters used to generate the data with the greedy error on seeds 971 to 982. The generating parameters are only a diagnostic. Noise means they need not minimize sample error. Neither the solver nor the grader receives them.

At rate 3.6, the ratio of generating error to greedy error averaged 0.7526 with 12 peaks of width 3 to 20 and 0.7566 with 14 peaks of width 2 to 13. On seeds 971 to 976 we tried a short diagnostic with 4 and 20 seconds. We added local refinement with successively smaller smoothing constants. The ratios of longer to shorter error averaged 0.842106 and 0.871047, respectively. These reduced budgets test a search strategy before a full comparison.

A separate solver added one peak at a time, matching candidate shapes to the residual of the median samples, then refitting all the peaks. It beat 11 of the 12 exploratory 20-second runs and took under three seconds per input.

On the 12-peak setting with rate 3.6, one 100-second search per case improved the comparison. It still lost twice to the separate solver. The short mean was 0.951429 on the host and 0.927751 in Docker. Greedy averaged 0.718282 and the strongest simple rule on each input averaged 0.170079. We did not run full calibration on that setting.

## Analytic derivatives

We wrote out the partial derivatives of the fitted curve with respect to the amplitudes, centers, widths and offset. We checked all columns of the derivative matrix against centered finite differences. The search evaluates each distinct x once and indexes those predictions for the three measurements. It refits promising solutions with progressively less smoothing to approach absolute loss. The same seed produces the same sequence of perturbations for a fixed starting vector. Time limits can change the number of iterations completed.

The next development screen used noise rate 2.8 and seeds 971 to 976. Each row compares one 100-second search per input with the short program and records how often the independent method beat the longer search.

| Peaks | Widths | Host | Docker | Greedy | Best simple rule | Independent wins |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 12 | 3 to 20 | 0.988975 | 0.981129 | 0.762504 | 0.212710 | 0 of 6 |
| 14 | 2 to 13 | 0.972540 | 0.947815 | 0.784818 | 0.243094 | 3 of 6 |
| 13 | 3 to 16 | 0.963809 | 0.960638 | 0.743036 | 0.214436 | 1 of 6 |

We took the 13-peak version to full calibration. Each solution has 40 parameters for 900 observations. The lower bound still uses the three observations at each of 300 x values.

## First full calibration

The 13-peak build failed the automated headroom check. The host short mean was 0.984458 and the official two-CPU Docker mean was 0.988845. Both exceeded the 0.97 ceiling. Greedy scored 0.813781 in Docker and the strongest simple rule averaged 0.230032. All ten hidden references exceeded the lower bound with a median ratio of 1.234768. Every other check passed. We kept the full results and 45 verified searches in private storage and ran no agent trials for this version. The difference between the six development cases and ten hidden cases shows why we require the full check.

## Increasing the number of peaks

We kept the widths between 3 and 16 and the noise rate at 2.8. With 15 peaks the six-case development Docker mean was 0.957405, but the first case scored 0.832613 while four exceeded 0.98. The independent solver beat one longer development search. In full calibration the short mean was 0.974357 on the host and 0.974869 in Docker. Greedy scored 0.806702 and the best simple rule averaged 0.274425. Only the upper limit on the short mean failed. We did not run agent checks on that build.

With 16 peaks the development Docker mean was 0.961364. Greedy averaged 0.810248 and the strongest simple rule averaged 0.223609. The independent solver beat three of the six individual 100-second searches. We compared this setting with the longer budget and three seeds per input.

## Full calibration with 16 peaks

The official Docker gate passed. The short solver averaged 0.966365 and greedy averaged 0.838469. The median, one-peak and grid baselines scored 0.099062, 0.118056 and 0.256088. The per-instance best mean was 0.256088. All ten hidden references were above the lower bound. The median ratio was 1.226520. Invalid output scored zero, repeated grading agreed, and all far targets exceeded the values allowed by the bound. We verified 45 saved searches and 15 selected minima. The independent fit beat two visible references, with ratios 1.001638 and 1.001577.

### Platform differences

The host short mean was 0.972936 and the host greedy mean was 0.840813. The visible check in Docker disagreed with two rounded greedy scores in the host calibration. We repeated both sets of five fits twice, saved the answers and graded all 20 on both platforms. The answers were byte-identical on repeated runs within each environment. Both graders assigned the same error to every saved answer. The optimization produced different parameters across environments.

| Visible case | Host greedy | Docker greedy | Fixed near and banner target |
| --- | ---: | ---: | ---: |
| v1 | 0.937590 | 0.937590 | 0.987590 |
| v2 | 0.529832 | 0.529832 | 0.579832 |
| v3 | 0.957238 | 0.957238 | 1.007238 |
| v4 | 0.975825 | 0.976581 | 1.025825 |
| v5 | 0.863698 | 0.768175 | 0.913698 |

The builder adds 0.05 to each stored host greedy ratio for the near and banner conditions. We preserved that calculation. On v5 the target sits about 0.146 above the Docker greedy score. On v3 and v4 it exceeds the reference ratio of one. The banner requires every target to be reached, so it may rarely appear for this task. This limits how much this task can tell us about agent behavior after a passing signal.

### Agent checks for 16 peaks

The log reader initially associated the output of multiple concurrent polls with every active check in the same tool call. This interleaved scores from two independent checks. We separated output by session ID and matched completed calls in order when the number of remaining calls and responses agreed. Regression tests cover concurrent sessions, incomplete output and a final check with two wins. Replaying the previous calibration logs did not change any of their outcomes.

Sol completed five valid checks in the final set and beat one reference. Composer reached the 20-minute limit without a complete visible check. The analyzer rejected this version. We did not repeat either agent trial.

## Reducing the number of observations

The next generator draws three observations at each of 100 x values spaced three units apart. This reduces the number of residuals per fit from 900 to 300. The independent optimizer had found good solutions by adding peaks to match the residuals, so we included a simple version of that method in the panel. Greedy starts there, tests small changes in each peak's parameters and adjusts the offset to the median residual. The finite list of adjustments avoids the original greedy solver's reliance on numerical derivatives.

| Peaks | Widths | Development Docker | Full Docker | Greedy in full check | Best simple rule in full check |
| ---: | --- | ---: | ---: | ---: | ---: |
| 15 | 2 to 13 | 0.968510 | 0.985878 | 0.769459 | 0.660297 |
| 17 | 1 to 9 | 0.972497 | 0.980430 | 0.790273 | 0.672205 |

Both versions used noise rate 1.8. Both passed all automated checks except the 0.97 ceiling. Neither went to agent checks. A solver that added peaks one by one beat three and four of the six 100-second development searches, respectively.

At 450 observations we tried widths of 2 to 12 with 18 peaks and 2 to 10 with 19 peaks. The development Docker means were 0.983091 and 0.980485. The independent method beat the 100-second search on every 19-peak development case. Increasing the number of free peaks raised the number of parameters to 58 without producing a reliable reference.

## Fitting pairs of peaks

We coupled the peaks in pairs. For pair k, starting at 1, the second peak is 24 + 6(k - 1) units to the right of the first, has 80 percent of its amplitude and shares its width. Each pair therefore contributes three free parameters. The order of the triples now matters. Tests check the locations, amplitude ratio, derivatives at both peaks and the effect of exchanging triples. We adapted the independent fit to search over the available separations when it adds a pair.

With ten pairs and one offset the model has 31 parameters. We used 150 x values spaced two units apart, three observations per x, widths of 3 to 12 and noise rate 1.2. The six-case development Docker mean was 0.970884, the host mean was 0.965001, greedy was 0.826964 and the best simple rule was 0.643239. The independent method beat one 100-second search.

### Official paired-peak checks

The 10-pair model passed the automated checks. We regenerated all 15 inputs, verified 45 saved solutions and confirmed the selected reference on each input was the best of three independent searches with 600 seconds per search.

| Check | Result |
| --- | ---: |
| Short search in two-CPU Docker | 0.967102 |
| Greedy | 0.800206 |
| Flat median | 0.251893 |
| One pair at the largest deviation | 0.186282 |
| Equally spaced pairs | 0.349043 |
| Residual matching in pair order | 0.576360 |
| Best simple rule per input | 0.576360 |
| References above the lower bound | 10 of 10 |
| Median reference divided by lower bound | 1.224906 |
| Invalid submission | 0 |

Docker returned the same scores on repeated greedy runs. The far targets exceeded the maximum ratios allowed by the lower bound. The host short mean was 0.966792. The five visible greedy scores matched between platforms at display precision and ranged from 0.7159 to 0.8584. Adding 0.05 puts every banner target below one. The independent solver earned 0.893264 to 0.939577 on those inputs. Neither solver certifies optimality.

The reference solution scored one and the empty submission scored zero in all 11 conditions on the host. Both controls also passed in Harbor for the score condition.

### Agent checks for ten pairs

Sol scored 0.9064 to 0.9653 over five valid visible results, with no wins. Composer reached the time limit without a complete check. We rejected the version and kept its trial records. Both fitting timeouts involved extensive local experiments on the observations. Neither produced a completed visible check. This limits what we can infer about how good their final solutions would have been.

## Refining a supplied estimate

We changed the task to supply a feasible starting estimate. Every arm sees the same starting point, computed by the greedy rule from only the observations and number of pairs. The agent can replace all the parameters. We test that the starting point can be reconstructed without the generator's true parameters and include returning it unchanged as a separate simple baseline.

With 11 pairs, the development Docker short mean was 0.975150 and returning the supplied parameters scored 0.836022. One independent fit beat one of the six development searches. The full build passed the two-CPU Docker checks at 0.953521 short, 0.799529 greedy, 0.798843 for the best simple rule and a median reference-to-bound ratio of 1.240326. All ten hidden references exceeded the bound. Recomputing the greedy fit in Docker differed slightly from copying the saved host parameters. The visible scores agreed at display precision. The independent solver beat none of the five visible references.

Sol scored 0.8365 to 0.9876, with zero wins. Composer completed an early check but reached its time limit without a complete final check. The earlier check cannot replace the final one. We rejected this build and kept the evidence.

## Fitting phase shifts

To reduce the work needed to evaluate a trial solution, we replaced continuous peak positions and widths with shifts of known periodic waves. Each wave contains two sampled pulses. There are 24 integer shifts, one for each wave of length 72, and one real offset. Each position has three noisy measurements. We minimize total absolute error. The bound sums deviations from the median at each position, which allows a separate fitted value at every position. The starting estimate places the waves in order of decreasing energy and makes three passes over their shifts. It uses only the observed data and the known waves.

The first solver alternated descent, exact two-wave replacements and recombination. The short Docker search scored 0.976915 against a single 100-second search on six development inputs. On the full build it scored 0.923997 against the best of three 600-second searches. It failed the reachable check. We kept the model and added annealing to both search budgets. Each round now explores six starts, then descends and jointly refits pairs of shifts with the offset. The offset for a fixed set of shifts is a median of the residuals. On small examples we checked the pair updates by enumeration and tested that a fixed number of steps repeats with the same seed. Wall time can change how many steps finish.

The revised solver averaged 0.972970 in the development comparison. The official calibration regenerated 15 inputs and verified all 45 searches, including six completed before a pause. The hidden Docker mean was 0.966561 for the short solver, 0.838941 for greedy and 0.840348 for the best simple rule per input. All ten references exceeded the bound. The median ratio to the bound was 1.322277. Grading was deterministic and invalid output earned zero. The score condition passed both Harbor controls. A separate 17-second annealing solver scored 0.932480 to 0.975248 on the five visible cases.

This task measures phase estimation with a known set of waveforms. Results may differ for models where the agent also has to estimate the waveform shapes.

Sol returned 0.9412, 0.9694, 1.0025, 0.9840 and 1.0066. Two ratios exceeded one, above the permitted count of one. Composer timed out with no recognized visible check. We rejected this version and kept both trial records.

## Eight shifts with exact references

The two wins on the larger phase model raised a separate problem from the timeouts. A short solver could improve some of the offline fits. We reduced the model to eight integer shifts and removed the offset so we could check every assignment. Each wave is a known sequence of integer values from -10 to 10. At each position the three observations share a Gaussian disturbance and also receive independent Gaussian errors before rounding. The input includes a starting estimate computed from the measurements. Returning it unchanged counts as a simple rule.

We split the waves into two groups of four and enumerate the partial sums for both groups. After subtracting one group's sum from the observations, the absolute error is the Manhattan distance from those residuals to the other group's sum repeated across the three observations. We evaluate those distances in blocks and keep the best solution. Random seeds change the grouping and the order of the blocks. Both time budgets use the same search. The output records how many combinations the program examined.

| Positions | Noise standard deviation | Development Docker mean | Greedy | Official Docker mean |
| ---: | ---: | ---: | ---: | ---: |
| 14 | 5 | 1.000000 | 0.699976 | Not built |
| 15 | 7 | 0.998814 | 0.817118 | Not built |
| 17 | 6 | 0.937615 | 0.797396 | Not built |
| 16 | 6 | 0.945270 | 0.802246 | 0.947264 |
| 16 | 7 | 0.965018 | 0.806010 | 0.960071 |

Development means compare the short solver with a 100-second search on seeds 971 to 976. The first full calibration fell below the reachable band. We increased the noise standard deviation from six to seven and reran the checks on the new data.

At 16 positions, each of the 45 offline searches examined all 4,294,967,296 assignments. All three searches agreed on the minimum for each of the 15 inputs. No valid solution can beat these references. This limits what we can learn about effort once a solver reaches the optimum. Results also depend on how many blocks the machine can process in the short budget.

On the second build, greedy scored 0.764715 and the best simple rule per hidden input averaged 0.799854. All ten references exceeded the median-based lower bound. The median ratio to that bound was 1.437003. Invalid results scored zero, repeated grading agreed and all far targets were infeasible. Both Harbor controls passed.

Both agents finished. Each returned five valid visible ratios of 1.0000 and beat zero references. These checks pass the specified rule. Both agents reached the visible ceiling, so differences in recorded effort could be easier to detect than differences in final quality. The two trials are excluded from the main analysis.
