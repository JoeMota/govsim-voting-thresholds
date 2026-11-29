"""Figures and a paper-comparison table from analysis.py's summary.csv.
Usage: python3 code/plots.py results/runs/gpt-oss-120b/summary.csv --out results/figures"""
import argparse, csv, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ARMS = ["ungoverned", "40", "majority", "80"]
LABELS = {"ungoverned": "Ungoverned", "40": "40%\n(2 of 5)", "majority": "Majority\n(3 of 5)", "80": "80%\n(4 of 5)"}
# Rehm (2026) G2 scarcity, Table 1 and Table 6 (all eight models pooled).
PAPER = {"ungoverned": {"ics": .050, "rs": .200, "rounds": 7.40, "survivors": 0.53},
         "majority": {"ics": .050, "rs": .225, "rounds": 8.57, "survivors": 0.62, "pooled_pass_rate": .227, "substantive_pass_rate": .227}}
TITLES = {"pooled_pass_rate": "Valid proposals ratified (all)", "substantive_pass_rate": "Laws that change something: ratified", "rounds": "Rounds survived (of 12)",
          "survivors": "Survivors at round 12", "exile": "Agents exiled per run", "gini": "Gini of total catch",
          "rs": "Any-survivor rate", "ics": "Intact-community survival"}

def load(path):
    rows = {}
    for r in csv.DictReader(open(path)):
        if r["mean"] not in ("", "None") and r["lo"] not in ("", "None"):
            rows[(r["arm"], r["metric"])] = (float(r["mean"]), float(r["lo"]), float(r["hi"]), int(r["n"]))
    return rows

def panel(ax, rows, metric):
    arms = [a for a in ARMS if (a, metric) in rows]
    m = [rows[(a, metric)][0] for a in arms]
    err = [[v - rows[(a, metric)][1] for a, v in zip(arms, m)], [rows[(a, metric)][2] - v for a, v in zip(arms, m)]]
    x = range(len(arms))
    ax.bar(x, m, color=["#9aa5b1" if a == "ungoverned" else "#2f6db5" for a in arms], width=.6)
    ax.errorbar(x, m, yerr=err, fmt="none", ecolor="black", capsize=4, lw=1)
    for i, a in enumerate(arms):
        if metric in PAPER.get(a, {}):
            ax.plot([i - .3, i + .3], [PAPER[a][metric]] * 2, color="#d1495b", lw=2.5)
    ax.set_xticks(list(x), [LABELS[a] for a in arms])
    ax.set_title(TITLES[metric], fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)

def main():
    p = argparse.ArgumentParser(); p.add_argument("summary", type=pathlib.Path)
    p.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results/figures")); a = p.parse_args()
    rows = load(a.summary); a.out.mkdir(parents=True, exist_ok=True)
    groups = {"governance": ["substantive_pass_rate", "pooled_pass_rate", "exile"], "survival": ["rounds", "survivors", "ics"]}
    for name, metrics in groups.items():
        fig, axes = plt.subplots(1, len(metrics), figsize=(4.2 * len(metrics), 3.8))
        for ax, metric in zip(axes, metrics): panel(ax, rows, metric)
        fig.text(.5, -.02, "Bars: our runs, mean with 95% seed-bootstrap interval. Red line: Rehm (2026) G2, all models pooled.",
                 ha="center", fontsize=9)
        fig.tight_layout(); fig.savefig(a.out / f"{name}.png", dpi=200, bbox_inches="tight"); fig.savefig(a.out / f"{name}.pdf", bbox_inches="tight")
    with open(a.out / "paper_comparison.md", "w") as f:
        f.write("| Arm | Metric | Ours (95% CI) | Rehm 2026 G2 |\n|---|---|---|---|\n")
        for arm, ref in PAPER.items():
            for metric, value in ref.items():
                if (arm, metric) in rows:
                    m, lo, hi, n = rows[(arm, metric)]
                    f.write(f"| {arm} | {metric} | {m:.3g} ({lo:.3g}-{hi:.3g}), n={n} | {value:.3g} |\n")
    print("wrote", ", ".join(str(x) for x in sorted(a.out.iterdir())))

if __name__ == "__main__": main()
