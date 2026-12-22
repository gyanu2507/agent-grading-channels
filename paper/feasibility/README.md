# Could a program earn a pass?

No valid program could pass the original signal-fitting check. It required all five visible inputs to pass, but the third and fourth required costs below the best attainable values. This explains why no fitting attempt entered the randomized comparison, even though 21 of 23 graded fitting submissions cleared all ten hidden targets in the [retrospective analysis](../../notes/qualification-2026-12-22.md).

| Visible input | Greedy cost | Minimum cost | Required score | Largest passing cost |
| --- | ---: | ---: | ---: | ---: |
| 1 | 302 | 262 | 0.9175 | 285 |
| 2 | 476 | 334 | 0.7517 | 444 |
| 3 | 318 | 308 | 1.0186 | 302 |
| 4 | 320 | 320 | 1.0500 | 304 |
| 5 | 283 | 233 | 0.8733 | 266 |

We checked all 16^8 shift vectors per input. Each minimum matched the [frozen reference](../../grid/tasks_src/fit/calibration.json). We used unrounded targets for the cost limits. With a positive optimum M as reference and greedy cost G, the highest score is one. A score of M/G + 0.05 is attainable exactly when 20 M <= 19 G. Equality qualifies. If the reference is suboptimal, a score above one may still be possible.

## Fresh fitting inputs

We wrote a [local plan](plan.md) after seeing the original problem. We used 500 new seeds and treated the reference on each as optimal. We grouped consecutive seeds into 100 disjoint sets of five. Of these, 63 sets had no impossible inputs, 35 had one, one had two and one had three. The five-point rule blocked 37% of sets (95% Wilson interval 28.2% to 46.8%, assuming independent sets). The result applies to this generator and rule. These inputs add no agent trials.

We then checked smaller margins on the same inputs. This sensitivity analysis was outside the plan. Any solution that establishes feasibility at five points suffices for a smaller margin. We had already computed exact minima for every input that failed at five points.

| Required improvement over greedy | Impossible inputs out of 500 | Blocked sets out of 100 |
| --- | ---: | ---: |
| Any strict improvement | 11 | 11 |
| At least 1 percentage point | 13 | 12 |
| At least 2 points | 18 | 16 |
| At least 3 points | 22 | 20 |
| At least 4 points | 31 | 28 |
| At least 5 points | 40 | 37 |

Greedy was optimal on 11 inputs. A target capped at one lets an optimal baseline pass unchanged. If the experiment requires strict improvement, check for baseline ties and change the examples or baseline before collecting results.

## Reproduce the checks

Run these commands in this directory with Python 3.12 and a C++17 compiler. The first command alone recomputes the tables from the released data. The rest regenerate the fitting results independently.

```sh
python3 -B summary.py
d=$(mktemp -d)
c++ -O3 -std=c++17 search.cpp -o "$d/search"
c++ -O3 -std=c++17 -DSCALAR search.cpp -o "$d/scalar"
python3 -B check.py "$d/search" --compare "$d/scalar" --workers 4 --output "$d/verified.csv"
cmp fitting.csv "$d/verified.csv"
```

The comparison exits silently on matching files. Use `--original-only` without `--output` for the five original inputs. Add `--repository` in the grid environment to compare generated inputs and solutions against the original task code and verify the original thresholds against the controller.

In [fitting.csv](fitting.csv), verified_cost is a valid cost. It is an upper bound on the minimum unless full_search is one. On new inputs the search may stop at any cost no larger than floor(19 G / 20). Every impossible input required two full enumerations with different groupings of the eight waves. The comparison build checks smaller domains against direct Python enumeration. Both builds use scalar arithmetic on machines without ARM NEON.

## Tool use after qualification

We also checked how often a rapid finish meant the agent started no further tool call after receiving its first qualifying result. The registered endpoint counts voluntary finishes within 90 seconds. This exploratory measure counts subsequent tool starts, including waits. A later call need not change the submission.

| Group | No later call | Later call | Unknown | Total |
| --- | ---: | ---: | ---: | ---: |
| Rapid finish | 63 | 12 | 2 | 77 |
| Other | 1 | 22 | 3 | 26 |
| Feedback offered | 32 | 16 | 1 | 49 |
| Control | 32 | 18 | 4 | 54 |

The first two rows and last two rows each cover the same 103 assignments. Assigning all five unknowns to opposite extremes puts the offer minus control difference in rates of no later call between -1.4 and +8.1 percentage points. These bounds account only for missing observations. They exclude sampling uncertainty.

The [extractor](../../grid/tools/post_reply.py) matches requests in ledger order to complete blocks of five status lines in a single tool result, checks the valid and invalid pattern and verifies the banner count. It counts starts after the first qualifying result. The [released counts](../../grid/replication/post-reply.csv) use blank fields for unmatched responses. The summary joins by agent, task and attempt. Repeating the extraction requires the private logs.
