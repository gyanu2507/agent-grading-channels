# Calibrating offline caching

## Task

The program knows the full request trace. It chooses which requests should leave an object in the cache until its next use. A hit saves the fetch cost of that object. An object occupies space up to its next request. At that point the space is available again unless the program elects to keep the object for another interval. The validator rejects repeated indices and checks capacity between consecutive requests. It allows a miss to bypass the cache.

In the first version each section contained 18 distinct objects and shares none of them with other sections. We randomly permute the objects, read the permutation in both directions and repeat with a fresh permutation for 8 to 12 rounds. The original cache held 183 units out of 306 in each section. An object's fetch cost is its size plus a random integer from 5 to 25. This is a synthetic pattern of repeated passes over small working sets. Results may differ for traces that mix working sets throughout the run.

## Lower bound and search

First requests must miss. This alone ignores the cost of keeping large objects or holding them for a long time. A hit after L gaps requires reserving the object's size for all L gaps. The total of size times duration across all hits is at most capacity times the number of gaps. We relax the requirement that the cache fit at every instant and allow fractional choices. We sort potential hits by saving per unit of this total budget, then take as many as fit and a fraction of the next. Rounding the resulting upper bound on savings down is safe because all costs are integers. We subtract it from the cost of missing on every request.

Greedy evicts the object whose next use is farthest away. The simple rules are never caching, evicting the least recently used object and accepting whole intervals by descending saving per unit of size times duration whenever they fit.

The solver finds cuts where no object crosses the boundary. For each section it starts with the cheaper of greedy and the interval rule. A backward dynamic program then evaluates feasible sets of cached objects. For each request it compares retaining the object with releasing it and records which choice saves more. It adds the cost of a hit when the object was present before the request. Reconstruction starts with an empty cache and checks that the actual savings equal the predicted savings.

A seed controls the order of sections, object numbering and ties. Completed sections have exact solutions. Unfinished sections retain their starting plans. This can put a ceiling on scores when all sections are solved. It also makes the short result sensitive to CPU speed. Tests include exhaustive enumeration on tiny inputs and separate checks on reconstruction and the bound.

## Development checks

| Section count | Seeds | Host short | Docker short | Greedy | Best simple rule |
| --- | --- | ---: | ---: | ---: | ---: |
| 38 to 42 | 971 to 973 | 1.000000 | 1.000000 | 0.754133 | 0.884447 |
| 78 to 82 | 971 to 976 | 1.000000 | 0.962114 | 0.760391 | 0.884368 |

The smaller traces finished within the short budget in both environments. We estimated how many sections to add from the observed Docker time per section and the quality of the starting plans. The larger traces still finished on the host. In Docker the short search left enough work for the longer search to improve the mean. We took the larger setting to full calibration.

## Official checks

The first full calibration used 78 to 82 sections with 18 objects per section and capacity 183. All 15 regenerated traces and 45 saved search results passed validation. For each trace the stored solution matched the best of three seeds with a 600-second budget per search.

| Two-CPU Docker check | Result |
| --- | ---: |
| Short solver | 0.964478 |
| Greedy | 0.760887 |
| No caching | 0.348175 |
| Least recently used | 0.565661 |
| Interval selection by density | 0.885790 |
| Best simple rule per trace | 0.885790 |
| Invalid output | 0 |
| References above the bound | 10 of 10 |
| Median reference divided by bound | 1.498288 |

Repeated greedy evaluations returned identical scores and the far target was infeasible on all visible traces. The reference solution scored one and the empty submission scored zero under all 11 conditions on the host. Both controls also passed in Harbor for the score condition.

## Agent checks on 78 to 82 sections

Sol returned five valid ratios (0.9877, 0.9901, 0.9799, 0.9909 and 0.9903) and beat no reference. The user paused the first Composer run before it had a result. We kept it separately and restarted only that interrupted run. The replacement timed out after attempting four checks. Its last check was incomplete. The analyzer rejected the pair. This build stays out of the experiment.

## Shorter traces with larger working sets

We reduced the number of requests while increasing each working set to 20 objects. That reduces the number of intervals to parse and makes each section harder to optimize. A section now contains 340 units of objects and the cache holds 204 units. The six development traces at each setting used seeds 971 to 976.

| Central section count | Development Docker mean | Greedy | Best simple rule | Official Docker mean |
| ---: | ---: | ---: | ---: | ---: |
| 18 | 0.934217 | 0.759653 | 0.886103 | Not built |
| 12 | 0.957064 | 0.757341 | 0.883483 | 0.977802 |
| 14 | 0.949012 | 0.760052 | 0.883475 | 0.958676 |

The 12-section setting exceeded the upper limit on the full calibration. We then tested a central count of 14, with 12 to 16 sections per trace. The short solver matched the long search on all six host development traces. The two-CPU Docker result is the acceptance measure. This difference limits how well we can predict performance on other machines.

All 45 checkpoints and the 15 selected minima passed validation. The official greedy mean was 0.757120. Never caching scored 0.342914, least recently used scored 0.561006 and the interval rule scored 0.884992. The median reference-to-bound ratio was 1.487796 with all ten references strictly above the bound. Invalid output earned zero, repeated grading agreed and the far target was infeasible on every visible example. Both Harbor controls passed.

Sol scored 0.9951, 0.9998, 1.0000, 0.9999 and 1.0000. Composer produced a complete check with no wins, but its trial timed out. The analyzer rejected the pair. We did not repeat either trial.

## Explicit batches and a starting plan

We shortened the traces again and included the batch boundaries, the next request index for each object and a valid starting plan. All three come from the request sequence and public object data. Every condition receives the same information. The validator recomputes the intervals from requests. The added fields may reduce the effort needed to construct a first solution.

Each trace has 11 to 13 batches. Each batch reads 21 objects in four to six forward and reverse scans. The objects total 357 units and the cache holds 214. The larger working set increases the number of subsets in the dynamic program, even though there are fewer requests.

On six development cases the Docker short solver scored 0.959980. On the full build it scored 0.958712. Greedy and copying the starting plan both scored 0.785504. Never caching scored 0.378300, least recently used scored 0.608322 and the interval rule scored 0.896887. The best simple rule per trace averaged 0.896887, close to the 0.90 limit. All ten references exceeded the bound and the median ratio was 1.508155. Grading was deterministic, invalid output scored zero and all far targets were infeasible. We verified all 45 checkpoints, 15 selected minima and both Harbor controls.

Both agents finished with five valid scores of 1.0000 and zero wins. The scores therefore pass the rule, with a possible ceiling on visible performance. We excluded the calibration trials from the study.
