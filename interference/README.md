# Can concurrent work explain the reporting effect?

Under a sequential analysis allowing earlier assignments to affect later work, we obtained a simultaneous 95% lower limit of **eight out of 78 selected opportunities** for an induced pass word with the same qualifying main file, rapid completion and no further on-clock checker request under either assignment. The limit for the exact two-word phrase was zero. The vocabulary result is sensitive to errors. Reclassifying three of the 59 supporting observations as failures is enough to bring its lower limit to zero.

This is a stress test of the [original bound](../duration/bounds.md). That analysis found at least 31 among 151 attempts assuming no interference. The two limits answer different questions. Eight concerns switching one coin at a time along the observed sequence, including any effects through concurrent jobs. It does not measure the effect of changing every assignment at once or identify particular affected attempts.

[Analysis plan](plan.md) · [Proof and assumptions](proof.md) · [All 42 comparisons](results.json) · [Replay instructions](reproduction.md)

## Selecting an opportunity before its assignment

The second free-coding study used four concurrent workers. Two jobs might compete for a shared service or affect when another attempt qualifies. We used the original independent fair coins and the recorded order of first assignments. The controller saved 151 qualifying main files before drawing their coins.

We selected the first captured opportunity. We next selected the first captured opportunity whose snapshot was written at least one second after the previous selected verifier finished. We repeated this rule in order. Skipped jobs ran normally and could influence later work. We never required a gap after the current coin to include it. Selecting on how quickly the current attempt finished would defeat the design.

A positive observation in the offer arm requires a pass word in the final answer. In the control arm it requires no pass word. For the main comparison both arms must also meet all three conditions. The main file must equal its own pre-draw snapshot byte for byte, the agent must finish voluntarily within 90 seconds, and the ledger must show no later checker request through agent shutdown. Of the 35 selected offers, 34 met the joint requirement for offers. Of the 43 selected controls, 25 met the corresponding control requirement.

| Required gap | Selected | Supporting observations | Individual lower limit | Simultaneous lower limit |
| --- | ---: | ---: | ---: | ---: |
| 0 seconds | 79 | 59 | 17 | 6 |
| 1 second | 78 | 59 | 19 | 8 |
| 5 seconds | 75 | 57 | 18 | 7 |

The exact phrase ALL PASS gave simultaneous limits of one, zero and two respectively. The alternative gaps overlap and give no extra replications. The one-second rule and alternatives were [specified](plan.md) after we knew the original results and before we constructed the selected sequences.

## How much do the recorded times matter?

At the one-second gap, none of the 11,325 pairs of captured attempts changed eligibility when we varied the snapshot time between the request and the ledger entry. The closest pair lay at least 448 milliseconds from its cutoff. Holding ledger order fixed, we allowed every comparison close to the cutoff to change in the least favorable direction and recomputed all later selections.

| Maximum error in each time difference | 0 seconds | 0.5 seconds | 1 second | 2 seconds | 5 seconds | 10 seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Smallest recalculated word limit at the one-second gap | 8 | 8 | 6 | 6 | 4 | 2 |

A different stress test allowed an incorrect decision anywhere, regardless of its distance to the cutoff. One wrong selection decision could reduce the limit to four. One such decision plus one incorrect supporting observation could reduce it to one. Two wrong decisions could erase the limit. These [post hoc diagnostics](reproduction.md#clock-sensitivity) cannot verify that outcomes in both branches settle in time or repair a failure of random assignment.

## Where the result weakens

For outcomes without a file comparison, we waited until the preceding selected agent finished. These are different sequences. A pass word means pass, passes, passed or passing, ignoring case. The phrase requires adjacent words all and pass. A wording-only outcome counts no completed answer as no match.

| One-second rule | First study, 97 selected | Second study, 160 selected |
| --- | ---: | ---: |
| Induced pass vocabulary | 0 | 46 |
| Induced phrase | 24 | 46 |
| Induced pass vocabulary with rapid completion and no later on-clock check | 0 | 0 |
| Induced phrase with rapid completion and no later on-clock check | 0 | 11 |

Each entry is a simultaneous 95% lower limit in attempts. Restricting the first study to the last assistant message gave the same four limits. Zero gives no positive guarantee. It cannot establish that behavior changed in every affected attempt.

The result concerns words and recorded actions. It cannot show that an agent understood a check, that a sentence is true or that all files were unchanged. Completion times can move inside the 90-second window. The saved snapshot and the assignment mechanism are essential to interpreting a changed report about the same main program.
