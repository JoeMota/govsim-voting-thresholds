#!/usr/bin/env bash
# Model-scale experiment: all four arms, seeds 0-29, on each extra model, in parallel.
# Models: gpt-oss-20b (weaker), gpt-oss-120b-low (less reasoning), claude-haiku-4.5 (paper family,
# no thinking). Estimated total about $34 (Claude about $28); each model has its own --budget cap.
# Usage: bash scripts/model_scale.sh PROJECT_ID [model ...]
set -uo pipefail
cd "$(dirname "$0")/.."
PROJECT="${1:?usage: bash scripts/model_scale.sh PROJECT_ID [model ...]}"; shift || true
MODELS=("${@:-gpt-oss-20b gpt-oss-120b-low claude-haiku-4.5}")
read -r -a MODELS <<< "${MODELS[*]}"
declare -A BUDGET=([gpt-oss-20b]=3 [gpt-oss-120b-low]=3 [claude-haiku-4.5]=28 [gemini-2.5-flash]=12)
for m in "${MODELS[@]}"; do
  mkdir -p "results/runs/$m"
  python3 code/batch.py --model "$m" --project "$PROJECT" --arms ${ARMS:-ungoverned 40 majority 80} \
    --workers 8 --budget "${BUDGET[$m]:-5}" >> "results/runs/$m/batch.out" 2>&1 &
done
echo "Started ${MODELS[*]}. Progress: tail -f results/runs/*/batch.out"
wait
for m in "${MODELS[@]}"; do
  echo "$m: $(ls results/runs/$m/*-*.json 2>/dev/null | wc -l)/120 runs, failed: $(grep -c '"failed"' results/runs/$m/batch_log.jsonl 2>/dev/null)"
done
