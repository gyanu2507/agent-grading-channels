# Human audit guide

You code 40 defects by hand in `coding/human_audit.csv`. It should take about 40 minutes. This is the only human-coded data in the study, so the paper's human-reliability figure comes from it.

## Before you start

- Read `coding/codebook.md` in full, especially the C6 test and the `mechanical_check` list.
- Don't open anything under `data/coded/` or `data/private/`, `notes/coding-results-2026-11-30.md`, or `../crossfamily-blind/out/`. They hold the model codes, and seeing them anchors you.
- Code it yourself, with no AI help. A row an assistant helped with isn't a human code, and the paper would have to say so.

The rows are a mix of easy and hard cases, shuffled. Some are rows the model coders split on. You aren't told which, so judge each row on its own.

## For each row

Read `description`, plus `note`, `found_by` and `when` for context. Then fill in:

| Column | Allowed values | Notes |
| --- | --- | --- |
| `channel` | C1, C2, C3, C4, C5, C6, X, ? | One primary channel. `?` when the record doesn't let you decide. |
| `secondary` | blank, or C1 to C6 | Only when the record clearly shows two channels. |
| `mechanical_check` | perm_scan, oracle_run, nop_run, negative_control, rerun_determinism, spec_lint, env_scan, schema_check, none | The one cheap pre-run check that would have caught it, or `none`. |
| `coder_note` | free text, 20 words at most | Required for `?`. Useful whenever you hesitated. |

Code from the record, not from what you guess happened. If you're torn between X and a channel, ask whether grade information actually reached the agent or judge through it. If it didn't, it's X.

## Saving

Open the file in Numbers, Excel or any editor. Save it as CSV with the same name and columns. Don't add, remove or reorder rows.

When it's done, run:

```bash
python3 scripts/score_human_audit.py
```

That prints your agreement with each model family and with the family majority, and how you settled the rows the models split on.
