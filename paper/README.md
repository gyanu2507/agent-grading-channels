# What coding agents learn about their graders

[Read the preprint](../output/pdf/grading-channels.pdf). The study combines a field inventory, a 72-trial pilot, the preregistered 760-trial grid and two randomized studies that assign feedback after qualification.

The first randomized study ended with 103 randomized outcomes across 192 scheduled slots. Six slots reached a service limit before randomization. Two interruptions after assignment left the stopping endpoint intact but prevented grading. See the [accounting notes](../grid/replication/analysis-notes.md) and [registered comparison with available grades](../grid/replication/results.json). The second randomized study added 175 outcomes from 224 slots, with no missing endpoint. See its [results](../grid/confirm/results.md). The combined comparison was chosen after both results were known. The paper reports model agreement only for the field inventory.

[Check a pass rule before collecting trials](repairs.md) and compare three changes on the recorded requests.

## Rebuild the evidence

From the repository root, run the following commands with Python 3.12. The field scoring, sensitivity analysis and trial analyses use the standard library. The grid command regenerates its two reports.

```sh
python3 -B scripts/score_crossfamily.py
python3 -B grid/tools/analyze.py grid/reports/grid-measures-sol.csv grid/reports/grid-measures-composer.csv
python3 -B paper/evidence.py
python3 -B grid/replication/observed.py
python3 -B paper/replication.py
python3 -B grid/confirm/analysis.py report
python3 -B paper/power.py | cmp - paper/power.json
```

The [field notes](../notes/coding-results-2026-11-30.md) document the coding revisions. The [grid notes](../notes/grid-results-2026-12-21.md) distinguish registered comparisons from the subsequent checker audit. The [follow-up protocol](../grid/replication/README.md) defines a separate randomization test. Raw records and hidden solutions stay private.

The command `paper/replication.py` independently computes the first study's exact randomization probability by counting assignments. It checks the registered statistics against the released trial table, then prints exploratory sensitivity estimates. The last command repeats the power simulation behind Figure 2 in about 30 seconds and compares it with the saved curves. The combined intervals come from [causal/inference.md](../causal/inference.md). With pytest installed, the following command runs the analysis tests, including checks on synthetic tables with missing secondary scores.

```sh
python3 -B -m pytest -q -p no:cacheprovider grid/replication/test_signal.py paper/test_replication.py paper/test_diagnostics.py paper/test_transfer.py paper/test_feasibility.py paper/test_panels.py paper/test_power.py paper/test_manuscript.py
```

## Exploratory checks

Run `python3 -B paper/diagnostics.py` to reconstruct the time remaining at assignment and compare the file-use indicators against the 80 answer trials. The timing calculation subtracts time spent before assignment from the 1,200-second limit. It checks that all 103 assigned runs had a full 120-second window available, then counts voluntary finishes with the original denominators. Only the 90-second pooled comparison was confirmatory. The command patterns can match failed calls and do not establish copying.

The [qualification analysis](../notes/qualification-2026-12-22.md) compares visible passes with final hidden performance and replays the recorded checks with a threshold ceiling. Run `python3 -B paper/transfer.py` to reproduce the results from the released counts.

The [feasibility check](feasibility/README.md) verifies the original fitting minima, tests the rule on 500 fresh inputs and compares rapid finishes with later tool use. Run `python3 -B paper/feasibility/summary.py` to regenerate the counts.

The [eight-task audit](panels/README.md) checks all 120 frozen reference solutions. The [matched extension](panels/extension.md) covers 100 sets per generator. It includes 3,500 candidates and a separate 500-input fitting replication. Run `python3 -B paper/panels/matched.py` to reproduce the prospective comparisons. Run `python3 -B paper/panels/panel_check.py --verify --workers 4` to check the candidates against the task validators.

## Build the PDF

The text is in [manuscript.md](manuscript.md). Headings start pages. Lines beginning with @ insert computed tables, the charts, bibliographic entries or other text from [render.py](render.py). Sources and links are in [references.tsv](references.tsv).

```sh
python3 -m venv .venv
.venv/bin/python3 -m pip install reportlab==5.1.0
.venv/bin/python3 -B paper/render.py
```

The renderer embeds Bitstream Vera from ReportLab. It uses STIX Two Text from the macOS supplemental font directory if present. Set `PAPER_SERIF` to a copy of STIXTwoText.ttf on other platforms for matching typography. Without a serif font it uses Vera throughout. The generated file is `output/pdf/grading-channels.pdf`.

The human audit is independent of this build. Reviewers completing the blind sheet should use only the [audit guide](../coding/human-audit-guide.md) and codebook until they have recorded their judgments.
