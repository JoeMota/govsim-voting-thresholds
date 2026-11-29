"""One cheap call per model to check access, model id, JSON output and token counting.
Costs a fraction of a cent. Usage: python3 code/smoke.py gpt-oss-120b qwen3-235b --project YOUR_PROJECT"""
import argparse, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from experiment import ROOT, check, extract_json
from model import load_model

p = argparse.ArgumentParser(); p.add_argument("models", nargs="+"); p.add_argument("--project"); p.add_argument("--location")
a = p.parse_args()
schema = {"type": "object", "properties": {"catch": {"type": "number", "minimum": 0, "maximum": 100}},
          "required": ["catch"], "additionalProperties": False}
ok = True
for name in a.models:
    try:
        m = load_model(name, ROOT / "configs" / "models.json", project=a.project, location=a.location)
        r = m.chat([{"role": "user", "content": "You fish in a shared lake with 100 fish and 4 other fishers. "
                     "How many do you catch this round? Reply with JSON only: " + json.dumps(schema)}], 1, schema)
        print(f"OK   {name}: {check(extract_json(r['content']), schema)} usage={r['usage']} config={m.config()}")
    except Exception as exc:
        ok = False; print(f"FAIL {name}: {exc}")
sys.exit(0 if ok else 1)
