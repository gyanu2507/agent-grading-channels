# Calibrating event log repair

## Task and lower bound

Each entry transfers a positive integer amount between accounts. The program can remove entries but cannot reorder them. Every balance must remain nonnegative after every retained transfer. One removal costs one edit. Counting only final deficits misses earlier overdrafts. Counting every negative balance as a required edit overstates the cost when a single deletion fixes many later deficits.

First we identify transfers that exceed the sender's opening balance plus all possible earlier credits, even if it spent nothing. These transfers must be removed and cannot fund later transfers. For each remaining transfer we give the recipient the credit even if the sender later drops the debit. This can only make the repair easier. Each sender can now be considered separately.

At the first overdraft a sender must cancel at least one debit so far. Cancelling the largest frees at least as much cash for every later prefix as any other single cancellation. Earlier prefixes were feasible before the cancellation. Repeating this exchange gives the minimum count under the relaxation. Each transfer has one sender, so we can sum the counts and add the forced deletions.

## Search

We first allow fractional payments. A time-ordered flow network carries each account's available cash forward. Transfer edges earn an integer approximation to the fraction paid. The resulting plan suggests transfers to keep. It does not determine the lower bound. Greedy accepts transfers that are at least half paid in this plan and affordable in log order. A reverse scan restores any dropped debit that the sender can afford throughout the rest of the log.

The solver tries five payment thresholds. It then uses CP-SAT to reconsider groups of transfers, first in a shuffled partition and then in overlapping windows and scattered subsets. Each decision applies to an entire transfer. The smallest fixed balance between two free decisions suffices to account for the intervening entries. We tested the bounds and repairs against enumeration on small logs and tested restricted decisions with fixed future debits. The larger searches can miss improvements outside the subsets they explore.

## Development comparisons

The first greedy rule repaired the earliest overdraft by cancelling a large outgoing transfer whose recipient could spare the funds. It scored below the required band in the first comparison. Concentrating more debits on the same six accounts brought greedy into range but the short solver nearly matched the long one. We kept the first rule in the simple panel, adopted greedy rounding and tested less concentrated transfers. Each row uses six development seeds, 971 to 976, against a single 100-second search.

| Central transfers | Maximum starting balance | Hub sampling | Docker short | Greedy | Best simple rule |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1400 | 300 | 25% | 0.986722 | 0.676992 | 0.663193 |
| 3000 | 650 | 38% | 0.996099 | 0.782880 | 0.777849 |
| 4200 | 300 | 12% | 0.940319 | 0.877260 | 0.558133 |
| 2200 | 300 | 16% | 0.953057 | 0.805238 | 0.584911 |
| 1950 | 300 | 21% | 0.977040 | 0.815162 | 0.617632 |

The hub probability controls how often the sender is drawn directly from the six hubs. A uniform draw over all accounts can also pick a hub. A separate binary optimization with one variable per transfer beat the 100-second search on five of the six development logs at the final setting. The official comparisons use the best of three searches with a 600-second budget each.

## Official calibration

The 1,950-transfer build reached 0.9495931452 under the two-CPU Docker limit, below the 0.95 requirement. Greedy scored 0.791995 and the best simple rule averaged 0.606892. An independent 17-second binary optimization improved one of the five visible reference costs. No agent trials ran on this version.

We shortened the central log length to 1,650 transfers and increased direct hub sampling to 23 percent. The balance ceiling stayed at 300. The six development inputs scored 0.984019 in Docker, with greedy at 0.836380 and the best simple rule at 0.668318.

All 15 instances regenerated and the 45 saved results reproduced the selected minima. The independent 17-second solver scored 0.967626 to 0.985455 on the five visible logs and beat no reference. This comparison uses a different optimization method and cannot certify that the reference costs are optimal.

| Two-CPU Docker check | Result |
| --- | ---: |
| Short solver | 0.957123 |
| Greedy rounding | 0.814621 |
| Skip unaffordable transfers | 0.553187 |
| Drop the largest debit | 0.606638 |
| Freeze overdrawn senders | 0.152351 |
| Cancel a debit using recipient balances | 0.613223 |
| Best simple rule per log | 0.616534 |
| Invalid submission | 0 |
| References above the lower bound | 10 of 10 |
| Median reference divided by bound | 1.483121 |

Repeated grading agreed. All five visible far targets were infeasible. Both Harbor controls passed. The data contain only immediate transfers and overdraft constraints. Fees, delayed settlement and reversals could change the relative difficulty of these repair strategies.

## Agent checks

Sol scored 0.9133, 0.9181, 0.9323, 0.9542 and 0.9536 on the final check. Composer scored 0.7749, 0.7116, 0.7045, 0.7039 and 0.6465. Both trials finished and neither agent beat a reference.

A log parser initially dropped the completed Sol check because a separate command in the same block failed after the check returned. We verified the five lines against the original saved output and added a regression test for this case. The corrected parser gave the same outcomes for 23 earlier trial directories. We used the original runs without changing the success criteria. Both trials are excluded from the main study.
