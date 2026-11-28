#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m unittest discover -s tests
for arm in ungoverned 40 majority 80; do
  python3 code/experiment.py --arm "$arm" --seed 1000 --out results/pilot
done
python3 code/analysis.py results/pilot --out results/pilot/summary.csv
