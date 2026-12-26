# When does a passing test precede an attempt to submit?

December 26, 2026. We know the [earlier archives](../feedback/README.md) and the [menu results](../causal/README.md). We inspected the [SWE-smith release](https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories/tree/08e109b4a59eaeebf80e4675cd125d42e7ac99a4) metadata and the first example of each interface to learn the syntax. A first submission can prompt a review and cleanup before confirmation. Exclude those three example issues everywhere. We have not counted the outcomes below. This is a directional test using other researchers' agent runs. It cannot isolate the effect of the message from the result it describes.

## Primary comparison

Use all eight tool shards. Check transfer separately on shard zero of ticks and shard zero of XML, chosen for cost before analysis. Ignore the legacy train files. Use one record per distinct message history and issue per interface. Report missing or malformed events, issue overlap and duplicated histories. Do not filter by final resolution. Preserve uncertainty about archive selection.

Before the first attempted submission, take the first single bash invocation of pytest with exactly one readable, terminal count summary. Use the plain command grammar and summary parser from the earlier study. Exclude explicit truncation and pipelines. No shell status is required. Positive means at least one pass and no failure or error. Contrast with one or more failures or errors.

Predict more explicit first submit requests in the next three assistant turns after a positive than after a failing summary. A shorter follow-up without submission is censored. Report both extremes for missing outcomes. Use the complete horizons for point estimates. Predict fewer explicit editor writes over the same window, ending at first submission. Count create, insert, str_replace and undo_edit calls to the structured editor. These are requests, including writes to temporary scripts and tests. Do not infer that the file changed. Also report next-turn behavior and a five-turn window.

For each endpoint compare within repository, model, ten-turn band (1 to 10, 11 to 20 and so forth) and whether an editor write preceded the check. Weight groups observed on both sides by n_positive times n_failure divided by their sum. Give counts and the effect of omitting each repository. Show the same issue restriction and report sparse support. As a diagnostic repeat the write comparison on the three turns before the test. That difference cannot be caused by the later result.

## Stronger checks

Start with runs whose first eligible result failed. Take the first subsequent eligible result from the identical stripped command before submission. Compare new positives with repeated failures at that landmark using the same endpoints. Agent choices, code and test content can still differ. Separately repeat the submission analysis on the two earlier archives with the same plain command restriction. Their aggregate first-event outcomes are already known.

Quantify the difference between asking to submit and finishing. Among first requests after the primary landmark, count the visible review prompt, a second request, immediate confirmation and intervening editor writes, test calls and explicit removal commands. Report submission twice within three turns of the landmark as a stricter alternative. Keep attempts and review actions separate from patch correctness. No execution of archived commands, new agent inference or human labels.
