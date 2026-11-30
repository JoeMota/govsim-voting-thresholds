#!/usr/bin/env bash
# Rebuild every number, figure, table and PDF from the committed run logs.
# Needs Python 3 with numpy + matplotlib, and a TeX Live install with latexmk.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 code/analysis.py results/runs/gpt-oss-120b --out results/runs/gpt-oss-120b/summary.csv
python3 code/paired.py results/runs/gpt-oss-120b/per_run.csv > results/runs/gpt-oss-120b/paired_tests.csv
python3 code/stats.py
python3 code/models.py
python3 code/quality.py
python3 code/figures.py
python3 code/figures.py --poster
python3 code/tables.py
(cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex)
cp paper/report.pdf report/group_topic_2page_report.pdf
(cd poster && latexmk -pdf -interaction=nonstopmode -halt-on-error poster.tex)
echo "Built report/group_topic_2page_report.pdf and poster/poster.pdf"
