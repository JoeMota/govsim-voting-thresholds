"""Model-scale comparison: the same 4 arms x 30 seeds on several models.

For each model folder in results/runs/ this computes the full statistics of code/stats.py
(results/models/<model>.json), then cross-model comparisons, paired by seed:
- governance effect within each model (majority vs ungoverned, 80% vs majority), and
- each model vs the reference gpt-oss-120b (medium reasoning) in the same arm.
Writes results/stats_models.json. Usage: python3 code/models.py
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stats as S

REF = "gpt-oss-120b"
MODELS = {  # folder -> (label, reasoning setting)
    "gpt-oss-120b": ("gpt-oss-120b", "medium reasoning"),
    "gpt-oss-120b-low": ("gpt-oss-120b", "low reasoning"),
    "gemini-3-flash": ("Gemini 3 Flash", "minimal thinking"),
    "gemini-3.1-flash-lite": ("Gemini 3.1 Flash-Lite", "minimal thinking"),
}

def paired(A, B):
    res = {}
    for k in ("rounds", "survivors", "ics", "exile"):
        res[k] = S.boot_mean([float(x["metrics"][k]) - float(y["metrics"][k]) for x, y in zip(A, B)])
    res["ics_mcnemar"] = S.mcnemar([x["metrics"]["ics"] for x in A], [y["metrics"]["ics"] for y in B])
    return res

def main():
    root = pathlib.Path("results/runs"); out = {"models": {}, "order": []}; runs = {}
    for m, (label, reasoning) in MODELS.items():
        if not (root / m).is_dir() or not list((root / m).glob("majority-*.json")): continue
        st, r = S.main(root / m, f"results/models/{m}.json"); runs[m] = r
        st.pop("paper", None)
        out["models"][m] = {"label": label, "reasoning": reasoning, "stats": st}; out["order"].append(m)
    for m in out["order"]:
        R = runs[m]; e = out["models"][m]
        e["gov_effect"] = paired(R["majority"], R["ungoverned"])
        e["80_vs_majority"] = paired(R["80"], R["majority"])
        if m != REF and REF in runs:
            e["vs_ref"] = {a: paired(R[a], runs[REF][a]) for a in S.ARMS}
    p = pathlib.Path("results/stats_models.json"); p.write_text(json.dumps(out, indent=1)); print("wrote", p)
    pc = lambda v: "–" if v is None or v[0] is None else f"{100 * v[0]:.0f}% [{100 * v[1]:.0f}, {100 * v[2]:.0f}]"
    rows = ["| Model (reasoning) | ICS none | ICS 40% | ICS majority | ICS 80% | Gov. effect (maj. vs none), McNemar | "
            "Real laws / majority run | Real laws passed (maj.) | Exiled / run (maj.) |", "|" + " --- |" * 9]
    for m in out["order"]:
        e = out["models"][m]; A = e["stats"]["arms"]; mj = A["majority"]; g = e["gov_effect"]["ics_mcnemar"]
        rows.append(f"| {e['label']} ({e['reasoning']}) | " + " | ".join(pc(A[a]["ics"]) for a in S.ARMS) +
                    f" | {g['a_only']}/{g['b_only']}, p = {g['p']:.2g} | {mj['real_proposed_per_run']:.1f} | "
                    f"{pc(mj['pass_rate_real'])} | {mj['exiled'][0]:.2f} |")
    pathlib.Path("results/models/summary.md").write_text("\n".join(rows) + "\n"); print("\n".join(rows))

if __name__ == "__main__": main()
