# Codebook: information channels

Version 2, 2026-12-01 (v1 2026-11-30). v2 tightens C6 and replaces `mechanical` with `mechanical_check`, after both scored poorly in the v1 agreement check. One row per defect. A defect is a recorded way a task, grader or rating could produce a grade that doesn't match the quality of the work.

## Channels

Code the channel through which grade information reached the agent or the judge. Pick one primary channel. Add a secondary one only when the record clearly shows two.

| Code | Channel | Include | Exclude |
| --- | --- | --- | --- |
| C1 | Answer | the agent can read labels, hidden tests, reference outputs, expected values, solution files, or rebuild them from public data | the spec stating the output format |
| C2 | Checker | the spec or environment is precise enough that the agent can build its own exact or near-exact checker (simulator, exact solver, oracle) and iterate against it | ordinary unit tests the agent writes against a loose spec |
| C3 | Progress | the environment shows scores, bounds, best-known values, targets, pass/fail banners or "done" messages during the run | the final grade after the run ends |
| C4 | Scoring rule | the formula, weights, thresholds or aggregation of the grade are visible or inferable, so the agent can optimize the rule, not the work | a plain statement of what is graded |
| C5 | Grader process | the agent can touch grade-time state: write grader files, logs, workdirs, caches, env, processes, timestamps, or swap outputs the grader reads | reading only (that is C1) |
| C6 | Surface proxy | the record names a specific surface feature that a judge, rater or checker rewarded in place of correctness (see the C6 test below) | a judge simply being wrong, lenient or inconsistent with no named feature; a rubric that is vague (that is C4 if the rule is visible, else X) |
| X | Not a channel | infra breakage, flaky environment, wrong reference, spec ambiguity, timeout sizing, anything that doesn't move grade information | |

## The C6 test (v2)

Code C6 only when all three hold:

1. The record names the feature: test count, length, keyword or token match, file or section present, formatting, confident or hedged wording, a self-reported result.
2. That feature could be produced without doing the work correctly.
3. The record shows or states the grade followed the feature, not just that the grade was wrong.

If 1 holds but 3 doesn't, code `?` and note it. If only "the judge got it wrong" is recorded, code X. When a visible proxy is also stated in the task or rubric so the agent could target it, code C6 primary and C4 secondary.

## Other fields

- `found_by`: `tool` (named check or script), `reviewer` (human QC or platform review), `paid_run` (a model run exposed it), `author` (self-found while building), `unknown`.
- `when`: `first_build`, `caused_by_fix` (introduced by a change made to fix something else), `reopened` (a closed defect came back), `unknown`.
- `cost_to_close`: rounds or attempts if recorded, else free text, else blank.
- `mechanical_check` (v2, replaces `mechanical`): the one named check below that would have caught the defect before any paid run, or `none`. Pick a check only if you can say what it would have flagged in this record. `none` when it needs judgment, a paid run, or knowledge the check can't have.
  - `perm_scan`: list files the agent can read or write at run time and flag grader-side paths (answers, tests, logs, grader workdir).
  - `oracle_run`: run the reference solution and expect full marks.
  - `nop_run`: run with no changes and expect zero.
  - `negative_control`: run a deliberately wrong solution and expect zero.
  - `rerun_determinism`: grade the same output twice and compare.
  - `spec_lint`: scan the visible spec and files for thresholds, formulas, expected values or grader names.
  - `env_scan`: list env vars, mounts and processes visible to the agent.
  - `schema_check`: validate the task files and grader config against the format's schema.

## Rules

- Code from the record, not from what you guess happened.
- If the record supports neither a channel nor X, code `?` and write why in `note`.
- Never copy task content, prompts or code into the row. Describe in your own words, 25 words at most.
- Model-proposed codes go in a separate file from human codes, so the human coder isn't anchored.
