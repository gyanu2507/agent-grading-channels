# Reproduction and data scope

Run from the directory containing `interference/`. Use Python 3.12 or 3.13 with assertions enabled. The reanalysis needs only the standard library. The tests also use pytest.

```sh
python3 -B -m interference.reproduce
python3 -B -m interference.audit
python3 -B -m pytest -q -p no:cacheprovider interference
```

The first command recomputes [all 42 limits](results.json). The [second implementation](audit.py) uses a polynomial recurrence to enumerate offer allocations for the eight earlier report tests. It counts possible locations of the event-bearing slots for the 165-comparison limits. For the six file checks it sorts eligible opportunities using [the released order](order.json), checks every selected predecessor and multiplies nine bets forward. It does not import the first implementation. Both calculations use the same underlying derived data. Agreement can detect an arithmetic discrepancy but cannot verify private extraction independently.

The [tests](test_interference.py) check all success-deletion patterns through eight selected coins. A recursion chooses the worst of all four pairs of branch outcomes after every history through 22 opportunities and verifies the chance of crossing each of four thresholds. The tests also check ties at the clock boundary, selection from prefixes, the two sides of every reported threshold and monotonicity of the error curves.

## Reconstructing the sequence

Each record in `order.json` contains a key and three lists. The key is system, task and attempt. Each list gives zero-based indices of prior attempts whose outcome was still pending or whose required gap had not elapsed at the current pre-assignment timestamp. The lists correspond to zero, one and five seconds. The first and second studies each have their own agent-completion sequence. The second study also has a sequence restricted to copies saved before assignment. Its waiting rule ends at verifier completion.

Keep a record if there is no prior selected index or the last selected index is absent from the current list. Since selected intervals cannot overlap, checking the last one suffices. No need to see the current outcome or current arm. Join the keys within study to the [released word indicators](../duration/records.json) and the [first](../grid/replication/measures.csv) or [second](../grid/confirm/measures.csv) measurements. In the result tables, cells give the joint count and denominator for offers, then for controls. The control criterion includes absence of the target word. The `errors` array starts at zero adverse changes, then one, two and so on.

Author-side verification with `python3 -B -m interference.reproduce --private` requires the original logs and preserved file modification times. The [clock extractor](clocks.py) checks the assignment, order of request, capture, ledger, execution end and verifier end where applicable. It compares elapsed times to the released measures. The ledger timestamp follows the draw, so selection uses the earlier input file or snapshot timestamp. Distinct ledger times order the serial controller decisions. Absolute times, job names and private files are excluded. A copied directory with reset modification times cannot recreate these checks.

## Clock sensitivity

We added this diagnostic after computing the 42 comparisons. The first captured opportunity and the ledger order stay fixed. For each new record compare its snapshot to the verifier finish of the last selected record plus the required gap. If that decision changes, all later comparisons use the new predecessor. The retention of later records can change without another error.

The [clock margins](margins.json) give the number of pairs considered at each gap and their smallest absolute distance to the decision boundary, rounded down in milliseconds. Each entry in `near` gives the current and prior row indices followed by this distance for a pair within ten seconds. For each tolerance we allow any comparison at or below it to flip independently. Rounding down can admit extra flips. This includes combinations that a single set of timestamps could never produce. The tolerance applies to the difference between two times. Errors of up to 500 ms in each endpoint permit up to 1,000 ms in the difference. The `bracket` list instead marks pairs whose status could change if the snapshot lay anywhere from request to ledger time, with verifier times fixed.

The [sensitivity results](sensitivity.json) record the smallest recalculated limit across these paths. In the separate `errors` matrix, row i allows up to i arbitrary changes of a keep/skip decision and column j allows up to j selected successes to count as failures. Both start at zero. A decision error is different from a timestamp error. One altered clock can affect several decisions. All analyses hold the assignment order, roster and measurement definitions fixed.

The calculation keeps the smallest number of successes at each step for each possible last selected row, size and error budget used. Paths with the same state have the same future options. For fixed size the lower limit cannot decrease as successes increase, so every discarded path is dominated. The tests compare the recursion to all 512 paths on a ten-record example with a reduced threshold. These are diagnostics of how much the calculated statistic could move. The altered paths do not constitute new experiments or establish the validity of the timing assumptions.
