# When a useful signal makes forecasts worse

We froze two forecasts in [the transfer plan](transfer-plan.md). One assigned probabilities of 616/1,112 after a positive summary and 26/1,043 after a failure. The other always assigned 642/2,155. We used neither target to adjust these values. The event is an explicit submission request within three assistant turns.

| Live-SWE-agent configuration | Submitted after pass | Submitted after failure | Mean squared error with test result | Constant |
| --- | ---: | ---: | ---: | ---: |
| Verified, Claude Opus 4.5 | 5/43 | 0/12 | 0.2302 | 0.1255 |
| Verified, Claude Sonnet 4.5 | 1/103 | 0/23 | 0.2501 | 0.0920 |
| Verified, Gemini 3 Pro | 24/88 | 0/21 | 0.2241 | 0.1777 |
| Verified, GPT-5.2 | 30/52 | 0/6 | 0.2194 | 0.2978 |
| Verified, GPT-5 mini | 16/16 | 1/12 | 0.1479 | 0.3341 |
| Verified, GPT-5 | 7/7 | 2/5 | 0.2747 | 0.3919 |
| Verified, Kimi K2 Thinking | 11/71 | 1/17 | 0.2450 | 0.1439 |
| Verified, pooled | 94/380 | 4/96 | 0.2318 | 0.1720 |
| Pro, Claude Sonnet 4.5 | 2/56 | 0/15 | 0.2391 | 0.1001 |

Lower error is better. Using the test result helped three of seven Verified configurations and hurt four. Weighting each history equally, it added 0.0598 mean squared error. Giving each configuration equal weight instead reduced that penalty to 0.0041. The latter gives the seven positive checks for GPT-5 as much influence within their group as the 103 for Sonnet in its group. Model labels include scaffold, budget and sampling differences.

At a threshold of 0.5 the source rule predicts submission after every pass. The constant predicts no submissions. The rule made 290 errors versus 98 out of 476 on Verified, and 54 versus two out of 71 on Pro. These errors concern the next action window. An incorrect prediction need not mean a patch was wrong.

## Why the ordering can transfer while the probabilities fail

We added this calculation after seeing the forecasts fail. Let w be the target fraction of positive summaries and d the target difference in submission rates between positive and failing summaries. The source forecasts differ by g. Let m be the target mean outcome, q the average of the source forecasts on the target mix and c the source constant.

The excess Brier score (mean squared probability error) is

    (q - m)^2 - (c - m)^2 + w(1 - w)g(g - 2d).

To derive it, center the two-valued forecast at its target average. Its variance is w(1 - w)g² and its covariance with the outcome is w(1 - w)gd. Expanding both squared errors cancels the outcome variance. For a positive gap g with both groups observed, the centered forecast improves on a constant with the same mean exactly when g is less than 2d. This comparison isolates the contribution of the gap. Shifting the forecast mean arbitrarily can take a probability outside [0,1].

| Target | Penalty from mean | Penalty from gap | Total | Gap at break-even |
| --- | ---: | ---: | ---: | ---: |
| Verified | 0.04979 | 0.01002 | 0.05981 | 0.4114 |
| Pro | 0.09865 | 0.04034 | 0.13899 | 0.0714 |

The source gap of 0.5290 was too large on both targets even though d was positive. Both the overall level and the distance between the two probabilities contributed to the error. These thresholds describe the realized panels. They are unavailable to a designer before observing target outcomes.

## Sensitivity to shared issues

The pooled Verified comparison has 183 distinct issues and 11 repositories. Pro has 71 issues and three repositories. In an exploratory check we resampled issue IDs with replacement within each panel, taking all observed configurations for each drawn issue. The central 95% of 4,000 resampled differences gave the following ranges.

| Difference | Verified | Pro |
| --- | ---: | ---: |
| Submission after pass minus failure, percentage points | +14.5 to +26.5 | 0.0 to +9.1 |
| Identical rerun after pass minus failure, percentage points | -26.9 to -10.5 | -46.1 to +6.9 |
| Excess Brier score | +0.0401 to +0.0800 | +0.1044 to +0.1721 |

These are sensitivity ranges for the observed issue mix. With no Pro failure followed by submission, resampling cannot produce that event. Repository dependence and selection into pytest use remain. Removing any one repository left the raw submission gap at +18.32 to +23.09 points on Verified and +2.04 to +5.00 on Pro. An unprocessed Verified trajectory could be ineligible or belong to any signal and submission cell. Across those five possibilities, the gap ranges from +19.58 to +20.77 points and the forecast penalty from +0.0591 to +0.0606.

[Full forecasts](live_report.json) · [Sensitivity calculations](sensitivity.py) · [Resampling results](sensitivity.json)
