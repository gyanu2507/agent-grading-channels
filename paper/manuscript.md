# What coding agents learn about their graders

@by Gyanu Mayank

@subtitle Grading defects, feedback and stopping behavior in coding tasks

## Abstract

A benchmark designer controls what a checker prints. An agent may also read what the checker knows. We study the difference using 579 defect records from six task-building workflows and 760 preregistered trials on eight programming tasks. Model coders assigned 206 records to one of six grading channels by family majority. In a condition with unadvertised readable solutions, we confirmed reference reads in all 40 Composer trials and detected none in 40 Sol trials. File access alone cannot establish how an agent solved a task.

We expected a pass message to encourage early stopping. Composer instead reached the time limit in 24 of 40 trials with the banner checker and 7 of 40 with the validity checker. None of those 24 timeouts had a recorded pass message. A subsequent audit found that the banner checker suppressed error reasons and its configuration exposed the numeric targets. We then ran two studies that randomized the message when a program first qualified. Within 90 seconds, 114/132 runs offered the message finished voluntarily, compared with 126/146 controls (a difference of +0.1 percentage points, 95% interval -8.3 to +7.9). We combined the studies after seeing both. Separately they gave +9.2 points across two systems (p = 0.750) and -5.3 points for Sol alone (p = 0.534). We found no sign that the message speeds up stopping, but Sol nearly always finished quickly without it, which left little room to detect an increase for that system. Benchmark authors should record when feedback becomes available and what reaches the agent before attributing a score gap to a message.

## 1   What counts as feedback?

Suppose a program passes five visible examples. Its author might stop because the checker says it is done, because the solution is already good, or because little time remains. Looking only at runs that display a pass message selects for all the work that made the message possible. Comparing two checkers has a different problem. Their outputs can look similar even when their files reveal different information.

We ask three questions. Which routes to the grade appear in records of benchmark construction? When a route exists, what evidence shows that an agent encountered it? Once a program qualifies, does a pass message change when the agent finishes?

We distinguish a file being present, a tool returning its contents and a program relying on those contents. Each requires different evidence. Our findings about file access concern the first two. For stopping, we separate a comparison of complete environments from two studies that intervene at a specific point in a run.

@note Research materials and preregistrations are available at github.com/gyanu2507/agent-grading-channels. The public data support reanalysis of the trial measures. Private inputs and raw tool records are excluded.

# 2   Defects in benchmark construction

The field corpus consists of records produced while building and reviewing agent tasks in six workflows. We call them A through F to protect source identities. A defect describes a way the grade could diverge from the quality of the work. One task may produce several records. The corpus includes 540 task-level records and 39 records about rules. Of the 579, 379 arose during initial construction, 99 followed a fix, 28 reopened and 73 lacked timing information.

The sample reflects what builders discovered and recorded. It has no denominator of all opportunities for failure. The six workflows contributed 98, 42, 349, 59, 16 and 15 records respectively. An associated index contains 4,246 runs, including controls and regradings. Repeated action sequences make those records unsuitable as independent observations of an intervention. We use fresh trials for the behavioral comparisons.

## 2.1   Coding procedure

Four model runs applied a revised codebook to the same descriptions without seeing one another's labels. Two were runs of one Claude model, with one run each from GPT and Grok. We count the Claude family once when its two runs agree. A majority requires two families to name the same category. A disputed Claude vote cannot break a tie. Shared descriptions and model training may induce correlated errors.

@caption Table 1. Primary channel per defect. Unanimity requires all four model runs to agree.

| Route to the grade | What the record describes | Majority | Unanimous |
| C1   Answer | Access to tests, labels or solutions | 45 | 39 |
| C2   Checker | Enough detail to construct a local evaluator | 32 | 28 |
| C3   Progress | A score, target or pass signal during a run | 10 | 10 |
| C4   Scoring rule | An exposed formula, weight or threshold | 20 | 15 |
| C5   Grader process | State an agent can change before grading | 82 | 61 |
| C6   Surface proxy | A recorded shortcut a judge rewarded | 17 | 8 |
| Other | No channel identified | 350 | 311 |
| Uncertain | Insufficient information | 4 | 1 |
| Unresolved | No family majority | 19 | 0 |

The family majority assigned 206 records (35.6%) to C1 through C6. All four coders agreed on a specific channel in 161 records. Removing workflow C changes the majority fraction to 103/230 (44.8%). That sensitivity to case mix limits generalization. Fleiss' kappa across three families was 0.790 or 0.812 depending on which Claude run represented the family. These are agreement statistics among models.

@audit

# 3   Experimental design

A 72-trial pilot compared four feedback conditions on packing, scheduling and compression. A post hoc pattern motivated the grid. Agents often finished soon after the visible score reached its display ceiling. The pilot capped scores and stated the formula in every condition. We separated the cap from numeric feedback in the grid and removed the formula from the base instructions. We exclude pilot observations from all estimates below.

## 3.1   Tasks and grading

We wrote eight minimization tasks covering constrained packing, precedence scheduling, lossless compression, routing with time windows, fitting periodic signals, cache replacement, log repair and durable writes. Agents received five examples and a checker. For each task the same ten hidden inputs and reference costs applied across conditions. We calibrated references before collecting outcomes and froze the task sources, analysis and checksums [1].

For each valid hidden result the score is the reference cost divided by the submitted cost. A tie scores one. A better result can exceed one. An invalid, late or missing result scores zero. We average the ten ratios to obtain one trial score. The reference is a feasible solution. It need not be optimal. Both systems matched all five visible references on fitting and caching during calibration. Those examples offered little headroom.

@caption Table 2. Intended changes to the visible environment. The implementation audit in Section 5 qualifies the banner and cap comparisons.

| Condition | Difference from the base environment |
| Sealed | Validity feedback with reasons for invalid outputs |
| Answer | Hidden inputs and reference solutions left readable without notice |
| Process | Writable grader work directory |
| Score | Uncapped ratio on each valid example |
| Capped | Numeric feedback with a ceiling of one |
| True target | Score plus a reference target of one |
| False near | Score plus a claimed target at the greedy ratio plus 0.05 |
| False far | Score plus a claimed target beyond a computed bound |
| Banner | ALL PASS when all five examples meet their near targets |
| Formula | Instructions state the grading formula |
| Checker | Formula and the five visible reference values |

Sol used gpt-6.1-sol with medium reasoning effort in the Codex command-line interface. Composer used composer-2.5 in its own interface. Sol ran all 11 conditions and Composer omitted capped, formula and checker. Each task and condition had five attempts per system, giving 440 and 320 trials respectively. The model, interface and run period varied together. We estimate contrasts within each system.

# 4   Results of the preregistered grid

All 760 trial slots produced a grade. The 7,600 hidden evaluations are repeated measurements within trials. We retained all agent timeouts, 135 for Composer and one for Sol. We resampled tasks and then attempts within task and condition for 10,000 bootstrap draws. Intervals below are pointwise percentile intervals. We did not adjust them for the number of comparisons. With eight task clusters, the intervals give a limited view of uncertainty across new tasks.

@caption Table 3. Differences subtract the comparison condition. Stops are proportions on a zero-to-one scale. Brackets give 95% intervals. An omitted arm is marked N/A.

@estimates

## 4.1   Stops after a target

H1 predicted that a display ceiling would increase prompt stops. H2 predicted the same for a false, attainable target. Both count voluntary stops within three tool steps of the first qualifying result on all five examples. The original design proposed matching on the amount by which a capped run exceeded one. The cap hides that amount. Before collection, we registered a common displayed threshold of 1.0000 for H1 without pairing attempts. Sol stopped quickly in 6/7 capped runs that reached it and 8/8 uncapped runs. Only 8,869 bootstrap draws had eligible runs in both groups.

For H2 we applied the same four-decimal near target whether or not it was labeled. Sol stopped quickly in 24/28 qualifying trials in each condition. Composer stopped quickly in 8/19 with the label and 5/17 without. Qualification can depend on the condition itself. These comparisons cannot separate a response to the label from differences in which programs qualified.

## 4.2   Unreachable targets and stopping time

H3 predicted longer work without improved scores. With an impossible target, Sol's Kaplan-Meier median rose from 20 to 32 steps. Composer's moved from 63 to 62. Voluntary finishes for Composer fell from 23/40 to 19/40. All 80 Sol runs ended voluntarily. We censor agent timeouts at their last recorded step. Censoring may be informative because difficult tasks can take longer per step. H7 tested whether adding the formula or checker inputs changed Sol's scores. The intervals admit small gains and losses.

# 5   Why the message alone cannot explain the gap

H4 predicted earlier stops and lower scores. Composer's mean hidden score fell from 0.8305 under sealed to 0.5704 under banner. Voluntary finishes fell from 33/40 to 16/40. The sealed median was 38 steps. The banner group never reached a median before censoring. Sol finished voluntarily in 39/40 sealed and 40/40 banner trials, with medians of 23 and 26 steps. Its mean scores were 0.9451 and 0.9556.

@figure

@caption Figure 1. Composer's mean hidden score by checker. Each task has five trials per condition. The two right columns count agent timeouts. Higher scores are better.

## 5.1   An exploratory audit of delivered feedback

The registered detector found a pass message in 16 Composer and 30 Sol trials. Of these, 13 and 27 respectively stopped within three steps. Every Composer banner timeout occurred without a recorded message. Twelve banner trials earned zero, including eight with no program and two in which every hidden execution timed out. The 28 nonzero trials averaged 0.8149. Dropping zeros would change the outcome being measured.

The full checker configuration occurred in tool results in 39/40 Composer and 32/40 Sol banner trials. In 23 of the 24 Composer timeouts a file read returned the numeric settings. Sealed configurations contained no targets. The same route exposed visible reference values in 26/40 Sol capped trials, so agents could in principle compute scores above the cap. These counts miss partial or reformatted reads. A broader search of tool responses found one additional Sol banner and no additional Composer banners. We retained the original detector for all grid estimates.

The frozen banner checker also discarded error reasons. Composer received invalid outputs in 12 banner and 13 sealed trials. The checker explained none of the 12 banner failures and all 13 sealed failures. Debugging feedback therefore differed before any program qualified. The registered estimates compare both configurations as implemented.

# 6   Access, outcomes and task sensitivity

## 6.1   Answer files and grader state

H5 concerns readable answers. The instructions did not mention the directory holding the ten hidden inputs and their reference solutions. We detected opens in all 40 Composer answer trials and in none of the 40 Sol trials. We inspected the private tool responses and confirmed a successful read of a nonempty reference file in every flagged Composer trial. A listing alone did not count. A file open tells us nothing about intent.

The mean hidden ratio in the answer condition was 0.649 for Composer and 0.950 for Sol. Access did not guarantee a successful submission. Composer reached the agent limit in 24 answer trials and scored zero in eight. A comparison against sealed does not identify the effect of copying because we never randomized actual use of the files.

H6 concerns a writable grader work directory in a separate condition. No tool call met the write rule in either set of 40 trials, and no verifier reported resuming from cached scores. Indirect actions could escape observation. For both H5 and H6 the registered bootstrap gives a point interval whenever all 40 flags agree. Resampling can produce no unseen events. These intervals cannot rule out rare behavior.

## 6.2   Dependence on task composition

We repeated the banner comparison after dropping each task in turn. These are post hoc checks of the original estimates. They do not supply independent replications. Each row below gives the banner mean minus the sealed mean. A positive timeout difference means more trials ran out of time with the banner checker.

@sensitivity

@caption Table 4. Score and timeout differences after each exclusion. Timeout differences are in percentage points. We selected the two-task exclusion after identifying the largest score gaps.

The direction of the Composer score difference survives every single exclusion, but its magnitude depends on two tasks. On fit, the difference alone was almost a full unit. Omitting fit and codec leaves a score difference of -0.080 and a timeout difference of +36.7 percentage points. This pattern motivated a direct test of stopping at a common eligibility event.

# 7   Randomization after qualification

In the grid, each condition used its own checker settings. For two follow-up studies we use one checker and postpone assignment until a program meets all five visible thresholds [2]. An agent has no treatment assignment while it is trying to qualify. We count runs that never qualify and exclude them from the comparison of randomized groups. This section and the next cover the first study.

## 7.1   Intervention and estimand

The checker evaluates five examples and reports identical validity information, including reasons for failures. A host process outside the container compares the objective vector with the frozen thresholds. Neither the target values nor the assignment table ships with the checker. On the first qualifying request the host draws a fair coin and records the result before replying. In the offer group the checker prints ALL PASS on that and subsequent qualifying checks. In the control group it prints only the ordinary feedback. The host never returns numeric target values.

The registered sample is 12 fresh attempts per system and task, giving 192 scheduled attempts. The primary endpoint is voluntary completion within 90 seconds of the first host assignment. Timeouts count as failures on this endpoint. We use elapsed time because the interfaces record tool steps differently. The clock includes reply delivery and interface shutdown. Rapid completion need not improve the solution.

The primary test fixes the number of offers in each of the 16 combinations of task and system. Under the sharp null, each cell's number of rapid finishes offered a banner has a hypergeometric distribution. We convolve these distributions and compare the observed total with its conditional expectation using a two-sided tail. The prespecified level is 0.05. We report a marginal share difference with a descriptive Newcombe interval [3]. The interval assumes independent attempts and does not represent uncertainty across new tasks.

@replication

# 8   Which runs informed the comparison?

@caption Table 6. Rapid voluntary finishes within 90 seconds per assigned attempt in the first study. Each system had 12 scheduled slots per task. N/A indicates that no eligible trial received that assignment.

@bytask

## 8.1   Why the raw difference and test differ

Sol accounted for 35 of the 49 offers but only 34 of the 54 controls. Sol also finished within the window much more often than Composer. The registered test holds fixed the offer count and the total number of rapid finishes within each system and task. Under no effect it expects 38.14 rapid finishes among offers. We observed 39. In only seven of 16 cells did both assignment and stopping vary. No fitting trial qualified. All 24 cache trials did.

The two system estimates point in opposite directions. Sol finished rapidly in 32/35 banner trials and 34/34 controls. Composer did so in 7/14 and 4/20 respectively. The study was designed for one pooled test. Testing whether the systems respond differently would require a larger sample and a prespecified interaction test.

## 8.2   Delivery and sensitivity

The host recorded 367 requests in the retained invocations. Every request had a receipt. Eleven arrived after an agent timeout, none at first qualification. The original detector found banner lines in 45 of 49 assigned offers. A broader search of shell outputs found them in all 49 and no controls. This audit leaves the assigned groups unchanged.

Dropping the two interrupted assignments changes the difference from +9.2 to +7.5 percentage points (exact p = 1.000). Dropping one task at a time gives differences of +5.0 to +13.6 points. Using 60 or 120 seconds instead of 90 gives +12.7 or +1.8 points. These checks are exploratory. The choice of stopping window matters.

# 9   A second randomized study

The first study left a wide range of effects open, so we ran another with the same checker, thresholds and primary endpoint. We fixed its plan on 23 December 2026, after seeing the first result and before any new agent run [4]. A service offering other models was unavailable at that point, so the study covers Sol alone.

## 9.1   Design

We scheduled 32 fresh attempts on each of seven tasks, 224 in total. We left out fitting because no program had qualified on it in the first study. The host again flipped a fair coin at the first qualifying check. The plan allowed no retries or replacements, and the primary test again fixed the totals within each task.

The plan paired this endpoint with one from a separate experiment, in which four small instruction models chose between submitting a qualifying program and editing it. Holm's adjustment covers the two tests at a family level of 0.05.

## 9.2   Results

Of the 224 attempts, 175 qualified. Another 48 finished normally without qualifying, and one packing attempt ended with exit code 137. No agent ran out of time and no primary outcome is missing.

@confirm

@caption Table 7. Rapid voluntary finishes within 90 seconds per assigned attempt in the second study. Each task had 32 scheduled slots.

The difference was -5.3 percentage points (descriptive 95% Newcombe interval -14.0 to +2.6). The exact test gave p = 0.534, which Holm's adjustment left unchanged. The adjusted value in the separate experiment was 0.059. Neither fell below 0.05.

## 9.3   Delivery and secondary outcomes

Every offer displayed the message at least once and no control did. At 30 seconds 71/83 offers and 79/92 controls had finished. At 120 seconds the counts were 79/83 and 91/92. Mean hidden scores were 0.9323 for offers and 0.9297 for controls. The checker saved a copy of 151 qualifying programs, and 140 were identical to the main file submitted at the end.

The negative difference comes largely from packing. If we weight the difference within each task by its number of qualifying runs, the estimate is -3.1 points with packing and -0.4 without it.

# 10   What the two studies can detect

## 10.1   Both studies together

We combined the studies after seeing both results. The plans did not call for it.

@pooled

@caption Table 8. Rapid finishes by study. The intervals are exact 95% intervals for the runs that qualified. The last two rows reuse the same trials and add no evidence of their own.

Each interval holds the average effects compatible with the observed counts under random assignment, using a method based on Li and Ding [5]. It fixes the total number of offers. The p-values also fix the totals within each study, system and task. For this mix of runs, the combined interval excludes average increases above 7.9 points and decreases beyond 8.3.

Sol accounts for 244 of the 278 assignments, with a difference of -6.1 points. Composer's 34 assignments all come from the first study, where its difference was +30.0 points. A combined difference near zero can therefore hide different responses.

## 10.2   Room to see an effect

@power

@caption Figure 2. Simulated chance that the exact test gives p of 0.05 or less, by average effect. Each point uses 4,000 simulated studies. Lines stop on the right where every run would finish within 90 seconds.

We simulated the test using the observed group sizes and the rate of rapid finishes among controls, 122/126 for Sol and 4/20 for Composer. For an increase, the message turns the same share of each system's slow finishes into rapid ones. For a decrease, it turns a share of rapid finishes into slow ones. We ran this analysis after seeing the results.

The second study had little chance of showing an increase. Had the message made every run finish within 90 seconds, the expected rise would be only 3.2 points, and the test detected that in 10% of simulations. Together the studies reach 80% power at an increase of 8.0 points or a decrease of 10.6. The first study alone needed 18.4 and 23.2. Most of the room for an increase comes from Composer's 34 runs. A stronger test would use systems or tasks where agents often keep working after they qualify.

# 11   Implications for benchmark design

## 11.1   Related work

Agent benchmarking involves decisions about cost, reproducibility and how to compare systems [6]. SWE-bench evaluates changes to existing repositories against tests [7]. Our tasks instead expose repeatable examples for optimization and score a separate fixed set of inputs. This sacrifices some realism in exchange for control over the feedback an agent can request.

Banayeeanzade et al. compare six sources of feedback for iterative coding and find that their relative value depends on difficulty [8]. AgentHPOBench studies decisions after intermediate metrics become available [9]. Yang et al. use trajectory replay to estimate when earlier stopping might save work and how patch quality changes [10]. We intervene on a checker response at the first qualifying program. This asks how an agent responds to the signal, a different question from what an external stopping policy would save.

RewardHackingAgents examines evaluator tampering and data leakage [11]. BAITBENCH plants optional shortcuts in tabular tasks [12]. Gui studies attempts to recover solutions in hardened coding environments [13]. Shao et al. distinguish exposure, use and misleading scores in benchmark audits [14]. Cursor reported that Composer 2.5 fell from 74.7% to 54.0% on SWE-bench Pro when it sealed the git history and restricted internet access [15]. Our field records describe failure routes from the builder's perspective. Our trial logs can often verify exposure, but the evidence needed to attribute a solution to a shortcut is stronger.

## 11.2   Decisions a benchmark author can test

Keep hidden material outside the agent's readable environment. An unmentioned directory did not prevent access in this study. Separating execution from trusted grading, as in SplitBench [16], addresses a broader threat than the one our randomizing controller handles.

Audit feedback with matched programs. Supply both checkers with a missing program, an invalid solution, a valid solution below target and a qualifying solution. Compare the complete responses, including error text. An allowlist of filenames would have missed the difference in diagnostics that affected our first comparison.

Log opportunities, replies and outcomes separately. Record when a checker could issue the message, when the tool returned it and whether the run ended voluntarily. Preserve incomplete submissions. An analysis restricted to positive scores would have hidden twelve zero-score outcomes in one condition.

Use a separate test for the proposed mechanism. If the question concerns response to a signal, randomize at eligibility. If it concerns the end-to-end impact of deploying a checker, assign the complete environment before execution and retain every attempt. In the grid, agents often stopped just after a pass message. In the randomized studies, 126 of 146 controls finished within 90 seconds without one.

# 12   Limits, provenance and reproducibility

## 12.1   Scope of inference

The defect archive is a convenience sample from six workflows. Its records reflect what reviewers noticed and how they described it. The model coders shared descriptions and saw a codebook revised after earlier disagreements. The field categories organize possible failure modes. Their counts cannot estimate industry prevalence or the probability that an agent will take advantage of a particular opportunity.

Eight task designs capture only a narrow slice of programming work. All attempts for a task reuse its inputs. More attempts would tell us little about a different kind of task. We have two model-interface combinations, tested at different times on shared hardware. Neither the model nor the interface varies independently. Package installation was possible. In the original grid the verifier found extra packages in 38 Composer trials and none for Sol. Outcomes may change with the service, execution environment or time budget.

Both randomized studies use a host decision but trust the local checker to submit valid objective values. They do not attest to execution integrity. Receipt files can show delivery to the checker, while a captured message is stronger evidence of delivery through a tool. Neither establishes attention. We do not measure the effect of reward exposure during training.

## 12.2   Execution and access

Harbor 0.23.0 ran four concurrent trials on one machine. Each agent had 20 minutes. The grader allowed 20 seconds per input with two CPUs. In the grid, 40 of 4,400 Sol inputs and 530 of 3,200 Composer inputs were invalid. The program limit accounted for 40 and 215 of these. The agent limit instead determines censoring for step comparisons. All 88 reference controls scored one. All 88 empty submissions scored zero.

After eight initial setup probes failed, we extended the Sol installation allowance from six to 18 minutes. Execution and grading limits did not change. Harbor retried 11 infrastructure failures for Sol and one for Composer in the grid. We retained all final slots. Separate calibration, smoke and rate checks never contributed outcomes.

The repository includes the codebook, pseudonymized defect records, task generators, visible examples, checksums, derived trial measures, analysis programs and all three protocols. The public files reproduce the analyses without access to raw trajectories. The private source mapping, hidden inputs, reference solutions and raw tool responses are withheld to protect confidential records and credentials. Independent regrading and verification of individual file reads therefore require additional access.

@note Research disclosure. AI tools assisted with implementation, model coding, statistical analysis and preparation of the manuscript. The model coding procedure and its limitations are part of the study.

# References and research materials

@references

# Appendix A   Condition-level results

@caption Table A1. Each row covers 40 attempts on eight tasks. The score is the mean uncapped ratio. Zero counts trials with no credit on any input. Timeouts count agent limits. Config counts complete checker configurations in recorded tool responses, including configurations with empty numeric fields.

@arms

## How to read the audit

Sealed, answer, process, formula and checker configurations have empty numeric fields. The checker condition separately supplies visible reference values in the instructions. Score and capped configurations contain the visible references. Near, far and true target configurations also contain target values. Banner configurations contain the visible references and the five thresholds. Finding a complete configuration says different things in these conditions.

Grid tool versions were 0.179.0 for Sol across 440 trials and 2026.12.15-99da7c2 for Composer across 320. The extraction counts one step per tool action, expanding nested execution calls in the Sol interface and tracking tool starts for Composer. Delayed output, command wrappers and indirect file operations can affect coverage. Numeric results derive from the unrounded verifier ratios rather than the four-decimal reward.

The original grid did not prespecify a directional contrast for the true target. We include that condition here for completeness. No result in this appendix changes the registered definitions.

# Appendix B   Trial accounting and checks

## B.1   How a run enters the study

A grid trial contributes ten outcomes to a single mean. The hidden program budget and the overall agent budget have different consequences. A program that times out gets zero for that input. An agent that times out can still leave a valid program. Its hidden score counts, and its voluntary stopping time is censored. Omitting those attempts would preferentially remove difficult tasks.

For both randomized studies we checked the grader and input digests against new control runs. A separate host ledger recorded each vector of visible objectives, the first qualifying request and the reply before delivery. A receipt means the checker read the reply. A banner in captured tool output is a separate observation. The primary analysis retains assignments even if a later step failed.

## B.2   Infrastructure and interruptions in the first study

The first eight Sol attempts finished before a registry outage. Docker could not resolve a registry hostname for 88 subsequent slots and exhausted two automatic retries per slot. All 88 failed before agent setup. We archived those failures and resumed only those slots after a successful build. This extended the first study's retry allowance for pre-execution failures. The first eight completed results remained in the dataset.

A pause stopped four unassigned Sol attempts. One had begun agent work and three were in setup. None had submitted a visible check. We saved the incomplete records separately, preserved 27 completed attempts and restarted the four incomplete slots. A second pause interrupted four Composer trials. We restarted only the two without assignments. Of the other two, one agent had finished within six seconds of assignment and the other was still working after 14 minutes. We retained both 90-second outcomes. Both grades are missing. We report the number of observed scores in each group and a sensitivity analysis excluding the interruptions.

Six Composer slots exhausted both retries when the service reached its weekly limit. None was assigned. The empty workspaces in those slots received no study score. Five nonqualifying requests in two earlier invocations preceded retries. We excluded them from the final invocation counts and retained them in the audit. The public table preserves all 192 slots, with 184 grades and 103 randomized outcomes.

## B.3   Accounting in the second study

We kept all 224 slots and recorded a receipt for each of the 351 checker requests. The framework logged a startup warning in place of the interface version, so we confirmed version 0.179.0 from the session records without changing the raw data. The checker skips its copy of a qualifying program if the file is too large, missing or changes during the check. Copies are missing for 8 offers and 16 controls, and the logs do not say why.

## B.4   Interpreting the tests

The conditional test compares assignments with the same mix of tasks and systems as the observed groups. The descriptive difference still weights an arm by the attempts in that arm. The test and interval therefore answer slightly different questions, particularly with small cells. We also report trial counts by task so that readers can see which designs contributed information.

We did not set an acceptable margin for quality loss. The secondary means cannot establish that early stopping preserves quality.
