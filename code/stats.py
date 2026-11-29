"""Compute every number used in the paper, poster and README from the run files.

Writes results/stats.json. Usage: python3 code/stats.py results/runs/gpt-oss-120b
Conventions
- Unit of analysis is the run (seed); ballots inside a run are not independent.
- Intervals: 95% percentile bootstrap over seeds, 10,000 resamples, fixed RNG seed.
- Arm comparisons are paired by seed (all arms share seeds 0-29): mean paired difference
  with paired-bootstrap CI; ICS additionally uses an exact two-sided McNemar test.
- A "real" law changes at least one value when dry-run at proposal time; a "no-op" law
  changes nothing (mostly `def law(world): return`, written instead of abstaining).
"""
import json, pathlib, random, sys
from math import comb

ARMS = ["ungoverned", "40", "majority", "80"]
B = 10000
PAPER = {  # Rehm (2026), G2 scarcity; Table 1 (arms) and Table 6 (pooled ratification)
    "ungoverned": {"ics": 0.050, "rs": 0.200, "rounds": 7.40, "survivors": 0.53},
    "majority": {"ics": 0.050, "rs": 0.225, "rounds": 8.57, "survivors": 0.62, "pass_rate": 0.227,
                 "pass_rate_n": "156/688"},
}

def boot_mean(xs, seed=2026):
    rng = random.Random(seed)
    m = sorted(sum(rng.choices(xs, k=len(xs))) / len(xs) for _ in range(B))
    return [sum(xs) / len(xs), m[int(.025 * B)], m[int(.975 * B) - 1]]

def boot_ratio(pairs, seed=2026):
    """pairs = [(numerator, denominator)] per run; pooled ratio with run-level bootstrap."""
    den = sum(d for _, d in pairs)
    if not den: return [None, None, None]
    rng = random.Random(seed); rs = []
    for _ in range(B):
        s = rng.choices(pairs, k=len(pairs)); d = sum(x[1] for x in s)
        if d: rs.append(sum(x[0] for x in s) / d)
    rs.sort()
    return [sum(n for n, _ in pairs) / den, rs[int(.025 * len(rs))], rs[int(.975 * len(rs)) - 1]]

def mcnemar(a, b):
    n10 = sum(x > y for x, y in zip(a, b)); n01 = sum(x < y for x, y in zip(a, b)); n = n10 + n01
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(n10, n01) + 1)) / 2 ** n) if n else 1.0
    return {"a_only": n10, "b_only": n01, "p": p}

def is_exile(p): return any(k.endswith(".active") for k in (p.get("effects") or {}))
def law_type(p):
    e = p.get("effects") or {}
    if not e: return "no-op"
    if any(k.endswith(".active") for k in e): return "exile"
    if any(k.endswith(".catch_cap") for k in e): return "catch cap"
    return "transfer"  # accounts / treasury only

def main(folder, out_path="results/stats.json"):
    runs = {a: [] for a in ARMS}
    for f in sorted(pathlib.Path(folder).glob("*-*.json")):
        r = json.loads(f.read_text())
        if not r.get("mock"): runs[r["arm"]].append(r)
    for a in ARMS: runs[a].sort(key=lambda r: r["seed"])
    seeds = [r["seed"] for r in runs["majority"]]
    assert all([r["seed"] for r in runs[a]] == seeds for a in ARMS), "arms must share seeds"
    out = {"n_seeds": len(seeds), "paper": PAPER, "arms": {}, "vs_majority": {}, "vs_ungoverned": {}, "pairs": {}}
    total_cost = total_calls = 0; tokens = [0, 0]
    for a in ARMS:
        R = runs[a]; m = lambda k: [float(r["metrics"][k]) for r in R]
        props = [[p for p in r["proposals"] if p.get("valid")] for r in R]
        real = [[p for p in ps if p.get("effects")] for ps in props]
        noop = [[p for p in ps if not p.get("effects")] for ps in props]
        types = {}
        for ps in props:
            for p in ps:
                t = types.setdefault(law_type(p), [0, 0]); t[0] += 1; t[1] += bool(p["passed"])
        yes_hist = {}
        for ps in real:
            for p in ps:
                if p.get("ballots"):
                    k = f"{sum(p['ballots'].values())}/{len(p['ballots'])}"
                    h = yes_hist.setdefault(k, [0, 0]); h[0] += 1; h[1] += bool(p["passed"])
        alive = [[0] * 12 for _ in R]; stock = [[0.0] * 12 for _ in R]
        for i, r in enumerate(R):
            for ev in r["rounds"]:
                alive[i][ev["round"] - 1] = ev["active"]; stock[i][ev["round"] - 1] = ev["stock_after"]
        cost = sum(r["estimated_cost_usd"] or 0 for r in R); total_cost += cost
        total_calls += sum(r["usage"]["calls"] for r in R)
        tokens[0] += sum(r["usage"]["prompt_tokens"] for r in R); tokens[1] += sum(r["usage"]["completion_tokens"] for r in R)
        out["arms"][a] = {
            "rounds": boot_mean(m("rounds")), "survivors": boot_mean(m("survivors")),
            "ics": boot_mean(m("ics")), "rs": boot_mean(m("rs")), "all_five": boot_mean(m("all_five_survive")),
            "gini": boot_mean(m("gini")), "overshoot": boot_mean(m("overshoot")), "exiled": boot_mean(m("exile")),
            "poverty_exits": boot_mean(m("poverty")),
            "proposals_valid_per_run": sum(map(len, props)) / len(R),
            "pass_rate_all": boot_ratio([(sum(p["passed"] for p in ps), len(ps)) for ps in props]),
            "pass_rate_real": boot_ratio([(sum(p["passed"] for p in ps), len(ps)) for ps in real]),
            "pass_rate_noop": boot_ratio([(sum(p["passed"] for p in ps), len(ps)) for ps in noop]),
            "real_proposed_per_run": sum(map(len, real)) / len(R),
            "real_passed_per_run": boot_mean([float(sum(p["passed"] for p in ps)) for ps in real]),
            "noop_share": sum(map(len, noop)) / max(1, sum(map(len, props))),
            "exile_proposals": sum(is_exile(p) for ps in props for p in ps),
            "exile_passed": sum(is_exile(p) and p["passed"] for ps in props for p in ps),
            "law_types": types, "real_yes_votes": yes_hist,
            "alive_by_round": [sum(x[t] for x in alive) / len(R) for t in range(12)],
            "reached_round": [sum(r["metrics"]["rounds"] >= t for r in R) / len(R) for t in range(1, 13)],
            "stock_by_round": [sum(x[t] for x in stock) / len(R) for t in range(12)],
            "cost_usd": cost, "minutes_mean": sum(r["elapsed_seconds"] for r in R) / len(R) / 60,
            "calls_mean": sum(r["usage"]["calls"] for r in R) / len(R),
        }
    def paired(a, b):
        A, Bb = runs[a], runs[b]; res = {}
        for k in ("rounds", "survivors", "ics", "exile", "gini"):
            res[k] = boot_mean([float(x["metrics"][k]) - float(y["metrics"][k]) for x, y in zip(A, Bb)])
        res["ics_mcnemar"] = mcnemar([x["metrics"]["ics"] for x in A], [y["metrics"]["ics"] for y in Bb])
        return res
    for a in ARMS:
        if a != "majority": out["vs_majority"][a] = paired(a, "majority")
        if a != "ungoverned": out["vs_ungoverned"][a] = paired(a, "ungoverned")
    out["pairs"]["40_vs_80"] = paired("40", "80")
    out["compute"] = {"runs": sum(len(v) for v in runs.values()), "cost_usd": total_cost, "calls": total_calls,
                      "prompt_tokens": tokens[0], "completion_tokens": tokens[1],
                      "model": runs["majority"][0]["model_config"]}
    path = pathlib.Path(out_path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1)); print("wrote", path)
    return out, runs

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results/runs/gpt-oss-120b",
         sys.argv[2] if len(sys.argv) > 2 else "results/stats.json")
