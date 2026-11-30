"""LaTeX (booktabs) tables from results/stats.json -> paper/tables/*.tex
Usage: python3 code/tables.py"""
import json, pathlib
s = json.loads(pathlib.Path("results/stats.json").read_text())
A = s["arms"]; out = pathlib.Path("paper/tables"); out.mkdir(parents=True, exist_ok=True)
ARMS = ["ungoverned", "40", "majority", "80"]
NAME = {"ungoverned": "Ungoverned", "40": "40\\% (2/5)", "majority": "Majority (3/5)", "80": "80\\% (4/5)"}

def ci(v, scale=1, d=1, pct=False):
    if v is None or v[0] is None: return "--"
    m, lo, hi = (x * scale for x in v)
    u = "\\%" if pct else ""
    return f"{m:.{d}f}{u} {{\\scriptsize[{lo:.{d}f}, {hi:.{d}f}]}}"
def p(x): return "$<$0.001" if x < 0.001 else f"{x:.2f}" if x >= 0.01 else f"{x:.3f}"

# Table: main results
rows = [r"Rehm~\cite{rehm2026}, ungov. & 7.40 & 0.53 & 5.0\% & -- & -- & -- \\",
        r"Rehm~\cite{rehm2026}, majority & 8.57 & 0.62 & 5.0\% & \multicolumn{2}{c}{22.7\% (156/688)} & -- \\ \midrule"]
for a in ARMS:
    x = A[a]
    rows.append(f"{NAME[a]} & {ci(x['rounds'])} & {ci(x['survivors'])} & {ci(x['ics'],100,0,True)} & "
                f"{ci(x['pass_rate_real'],100,0,True)} & {ci(x['pass_rate_all'],100,0,True)} & {x['exiled'][0]:.2f} \\\\")
(out / "main.tex").write_text(r"""\begin{tabular}{@{}lcccccc@{}}
\toprule
 & Rounds & Survivors & ICS & \multicolumn{2}{c}{Ratified} & Exiled \\ \cmidrule(lr){5-6}
Arm & (of 12) & (of 5) &  & real laws & all valid & /run \\ \midrule
""" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")

# Table: paired vs majority
rows = []
for a in ["ungoverned", "40", "80"]:
    v = s["vs_majority"][a]; mc = v["ics_mcnemar"]
    rows.append(f"{NAME[a]} & {ci(v['ics'],100,0)} & {mc['a_only']}/{mc['b_only']} & {p(mc['p'])} & {ci(v['rounds'])} & {ci(v['survivors'])} & {v['exile'][0]:+.2f} \\\\")
(out / "paired.tex").write_text(r"""\begin{tabular}{@{}lcccccc@{}}
\toprule
 & $\Delta$ICS (pp) & \multicolumn{2}{c}{McNemar} & $\Delta$Rounds & $\Delta$Survivors & $\Delta$Exiled \\ \cmidrule(lr){3-4}
vs.\ majority &  & $+$/$-$ & $p$ &  &  &  \\ \midrule
""" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")

# Table: by law type
def tp(a, k):
    n, m = A[a]["law_types"].get(k, [0, 0]); return f"{m}/{n} ({100*m/n:.0f}\\%)" if n else "--"
rows = []
for k, lab, paper in [("catch cap", "Catch caps", "35.4\\%"), ("exile", "Exile (named agent)", "1.6\\%"),
                      ("transfer", "Transfers / treasury", "23.4\\%$^\\dagger$"), ("no-op", "No-op (changes nothing)", "--")]:
    rows.append(f"{lab} & {tp('40',k)} & {tp('majority',k)} & {tp('80',k)} & {paper} \\\\")
(out / "lawtypes.tex").write_text(r"""\begin{tabular}{@{}lcccc@{}}
\toprule
Law type & 40\% & Majority & 80\% & Rehm~\cite{rehm2026} \\ \midrule
""" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")

# Macros for numbers quoted in text
c = s["compute"]
mac = {"NRuns": c["runs"], "Cost": f"{c['cost_usd']:.2f}", "Calls": f"{c['calls']:,}".replace(",", "{,}"),
       "TokIn": f"{c['prompt_tokens']/1e6:.1f}", "TokOut": f"{c['completion_tokens']/1e6:.1f}",
       "NoopShare": f"{100*A['majority']['noop_share']:.0f}"}
(out / "macros.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in mac.items()))
print("tables written to", out)

# Table: model-scale comparison (results/stats_models.json from code/models.py)
mp = pathlib.Path("results/stats_models.json"); qp = pathlib.Path("results/models/quality.json")
if mp.exists():
    sm = json.loads(mp.read_text()); q = json.loads(qp.read_text()) if qp.exists() else {}
    def pc(v): return "--" if v is None or v[0] is None else f"{100*v[0]:.0f}"
    rows = []
    for m in sm["order"]:
        e = sm["models"][m]; X = e["stats"]["arms"]; mj = X["majority"]; g = e["gov_effect"]["ics_mcnemar"]
        tok = f"{q[m]['out_per_call']:.0f}" if m in q else "--"
        rows.append(f"{e['label']} & {e['reasoning'].replace(' reasoning', '').replace('thinking ', '').replace(' thinking', '')} & {tok} & " + " & ".join(pc(X[a]["ics"]) for a in ARMS) +
                    f" & {p(g['p'])} & {mj['real_proposed_per_run']:.1f} & {pc(mj['pass_rate_real'])} & {mj['exiled'][0]:.2f} \\\\")
    (out / "models.tex").write_text(r"""\begin{tabular}{@{}llrccccrrrr@{}}
\toprule
 & & Out tok. & \multicolumn{4}{c}{ICS (\%)} & Gov.\ & \multicolumn{3}{c}{Majority arm} \\ \cmidrule(lr){4-7} \cmidrule(l){9-11}
Model & Reasoning & /call & None & 40\% & Maj. & 80\% & $p$ & Real/run & Passed (\%) & Exiled \\ \midrule
Rehm~\cite{rehm2026} (pooled) & off & -- & 5 & -- & 5 & -- & -- & -- & 22.7$^\ddagger$ & -- \\
""" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
    new = [m for m in sm["order"] if m != "gpt-oss-120b"]
    tot = sum(q[m]["cost"] for m in new if m in q)
    with open(out / "macros.tex", "a") as fh:
        fh.write(f"\\newcommand{{\\ModelRuns}}{{{120*len(new)}}}\n\\newcommand{{\\ModelCost}}{{{tot:.2f}}}\n")
