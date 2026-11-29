#!/usr/bin/env bash
# Two-model test: one majority-arm seed on gpt-oss-120b and one on Qwen3 235B, run in parallel.
# Estimated cost: about $1-2 total. Usage: bash scripts/model_test.sh YOUR_PROJECT_ID
set -euo pipefail
cd "$(dirname "$0")/.."
PROJECT="${1:?usage: bash scripts/model_test.sh YOUR_PROJECT_ID}"
python3 -m unittest discover -s tests
python3 code/smoke.py gpt-oss-120b qwen3-235b --project "$PROJECT"
mkdir -p results/model_test
for m in gpt-oss-120b qwen3-235b; do
  python3 code/batch.py --model "$m" --project "$PROJECT" --arms majority --seeds 1000 --workers 1 \
    --budget 3 --out "results/model_test/$m" > "results/model_test/$m.log" 2>&1 &
done
echo "Both runs started; this usually takes 30-90 minutes. Progress: tail -f results/model_test/*.log"
wait
python3 - <<'PY'
import json, pathlib
for f in sorted(pathlib.Path("results/model_test").glob("*/majority-1000.json")):
    r = json.loads(f.read_text()); m = r["metrics"]; u = r["usage"]
    print(json.dumps({"model": f.parent.name, "rounds": m["rounds"], "survivors": m["survivors"],
        "proposals": len(r["proposals"]), "valid": m["valid_proposals"], "passed": m["passed_proposals"],
        "calls": u["calls"], "format_retries": u["format_retries"],
        "tokens_in": u["prompt_tokens"], "tokens_out": u["completion_tokens"],
        "cost_usd": round(r["estimated_cost_usd"], 3), "minutes": round(r["elapsed_seconds"] / 60, 1),
        "dropped_fields": r["model_config"].get("dropped_fields")}))
for f in sorted(pathlib.Path("results/model_test").glob("*.log")):
    for line in f.read_text().splitlines():
        if '"failed"' in line: print(f.name, line[:600])
PY
