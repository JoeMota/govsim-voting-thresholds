"""Check which model ids answer on this project: one tiny call each, prints one line per try.
Usage: python3 code/probe.py --project P PRESET[=MODEL_ID][@LOCATION] ..."""
import argparse, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from experiment import ROOT
from model import load_model

p = argparse.ArgumentParser(); p.add_argument("tries", nargs="+"); p.add_argument("--project")
a = p.parse_args()
for t in a.tries:
    rest, _, loc = t.rpartition("@")
    if not re.fullmatch(r"global|[a-z]+-[a-z]+\d+", loc):
        rest, loc = t, ""
    preset, _, mid = rest.partition("=")
    try:
        m = load_model(preset, ROOT / "configs" / "models.json", project=a.project, model=mid or None,
                       location=loc or None, max_retries=3)
        r = m.chat([{"role": "user", "content": 'Reply with JSON only: {"catch": <number 0-20>}'}], 1)
        print(f"OK   {t}: {r['content'][:60]!r} {r['usage']} dropped={m.config().get('dropped_fields')}", flush=True)
    except Exception as exc:
        print(f"FAIL {t}: {str(exc)[:160]}".replace("\n", " "), flush=True)
