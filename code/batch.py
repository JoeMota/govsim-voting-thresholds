"""Run many simulations (arms x seeds) in parallel against one model.

- Skips runs whose result file already exists, so the command can simply be rerun after an
  interruption; a half-finished run's log is moved to <out>/interrupted/ and the run restarts.
- A failed run is logged to batch_log.jsonl and the batch moves on.
- --budget stops launching new runs once the estimated spend reaches it.
"""
import argparse, json, pathlib, shutil, sys, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from experiment import ROOT, run
from model import load_model

def main():
    cfg = json.loads((ROOT / "configs" / "experiment.json").read_text())
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", default="gpt-oss-120b", help="preset from configs/models.json")
    p.add_argument("--model-id"); p.add_argument("--project"); p.add_argument("--location")
    p.add_argument("--arms", nargs="+", default=cfg["arms"])
    p.add_argument("--seeds", nargs="+", type=int, default=cfg["seeds"])
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--budget", type=float, default=None, help="stop starting runs past this estimated USD")
    p.add_argument("--out", type=pathlib.Path)
    a = p.parse_args()
    model = load_model(a.model, ROOT / "configs" / "models.json", model=a.model_id, project=a.project, location=a.location)
    out = a.out or ROOT / "results" / "runs" / a.model
    out.mkdir(parents=True, exist_ok=True)
    lock, spent, log = threading.Lock(), [0.0], (out / "batch_log.jsonl").open("a")
    for f in out.glob("*.json"):
        try: spent[0] += json.loads(f.read_text()).get("estimated_cost_usd") or 0
        except (json.JSONDecodeError, OSError): pass
    def note(**event):
        with lock:
            log.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), **event}) + "\n"); log.flush()
            print(json.dumps(event), flush=True)
    jobs = []
    for seed in a.seeds:  # seed-major order: every arm gets each seed before the next seed starts
        for arm in a.arms:
            if (out / f"{arm}-{seed}.json").exists(): continue
            partial = out / f"{arm}-{seed}.jsonl"
            if partial.exists():
                (out / "interrupted").mkdir(exist_ok=True)
                shutil.move(str(partial), out / "interrupted" / f"{arm}-{seed}-{int(time.time())}.jsonl")
            jobs.append((arm, seed))
    note(event="start", model=a.model, config=model.config(), pending=len(jobs), spent_so_far=round(spent[0], 4))
    def job(arm, seed):
        if a.budget is not None and spent[0] >= a.budget:
            return note(event="skipped_budget", arm=arm, seed=seed)
        try:
            r = run(arm, seed, model, out)
        except Exception as exc:
            return note(event="failed", arm=arm, seed=seed, error=str(exc), trace=traceback.format_exc()[-1500:])
        with lock: spent[0] += r["estimated_cost_usd"] or 0
        note(event="done", arm=arm, seed=seed, rounds=r["metrics"]["rounds"], survivors=r["metrics"]["survivors"],
             calls=r["usage"]["calls"], cost=r["estimated_cost_usd"], minutes=round(r["elapsed_seconds"] / 60, 1),
             spent_total=round(spent[0], 4))
    with ThreadPoolExecutor(a.workers) as pool:
        for f in as_completed([pool.submit(job, *j) for j in jobs]): f.result()
    note(event="finish", spent_total=round(spent[0], 4), config=model.config())

if __name__ == "__main__": main()
