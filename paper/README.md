# What coding agents learn about their graders

[Read the working draft](../output/pdf/grading-channels.pdf). The study combines a field inventory, a 72-trial pilot, the preregistered 760-trial grid and a separate experiment that assigns feedback after qualification.

The replication is running. The draft describes its registered methods and contains no interim outcome estimates.

## Rebuild the evidence

From the repository root, run the following commands with Python 3.12. The field scoring, sensitivity analysis and trial analyses use the standard library. The grid command regenerates its two reports.

```sh
python3 -B scripts/score_crossfamily.py
python3 -B grid/tools/analyze.py grid/reports/grid-measures-sol.csv grid/reports/grid-measures-composer.csv
python3 -B paper/evidence.py
```

The [field notes](../notes/coding-results-2026-11-30.md) document the coding revisions. The [grid notes](../notes/grid-results-2026-12-21.md) distinguish registered comparisons from the subsequent checker audit. The [follow-up protocol](../grid/replication/README.md) defines a separate randomization test. Raw records and hidden solutions stay private.

## Build the PDF

The text is in [manuscript.md](manuscript.md). Headings start pages. Lines beginning with @ insert computed tables, the chart, bibliographic entries or other text from [render.py](render.py). Sources and links are in [references.tsv](references.tsv).

```sh
python3 -m venv .venv
.venv/bin/python3 -m pip install reportlab==5.1.0
.venv/bin/python3 -B paper/render.py
```

The renderer embeds Bitstream Vera from ReportLab. It uses STIX Two Text from the macOS supplemental font directory if present. Set `PAPER_SERIF` to a copy of STIXTwoText.ttf on other platforms for matching typography. Without a serif font it uses Vera throughout. The generated file is `output/pdf/grading-channels.pdf`.

The human audit is independent of this build. Reviewers completing the blind sheet should use only the [audit guide](../coding/human-audit-guide.md) and codebook until they have recorded their judgments.
