"""Publication figures (vector PDF + PNG) from results/stats.json.
Usage: python3 code/figures.py [--out results/figures]"""
import argparse, json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

H = 1.0  # height multiplier (poster figures are taller)
K = 1.0  # font multiplier
ARMS = ["ungoverned", "40", "majority", "80"]
NAME = {"ungoverned": "Ungoverned", "40": "40% (2/5)", "majority": "Majority (3/5)", "80": "80% (4/5)"}
SHORT = {"ungoverned": "None", "40": "40%", "majority": "Maj.", "80": "80%"}
COL = {"ungoverned": "#8a8a8a", "40": "#56B4E9", "majority": "#0B5394", "80": "#D55E00"}
PAPER_C = "#111111"

def style(usetex, k=1.0):
    plt.rcParams.update({
        "text.usetex": usetex, "font.family": "serif", "font.serif": ["Times", "Nimbus Roman", "DejaVu Serif"],
        "text.latex.preamble": r"\usepackage{newtxtext,newtxmath}" if usetex else "",
        "mathtext.fontset": "stix", "font.size": 8 * k, "axes.titlesize": 8.5 * k, "axes.labelsize": 8 * k,
        "xtick.labelsize": 7 * k, "ytick.labelsize": 7 * k, "legend.fontsize": 7 * k, "axes.spines.top": False,
        "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "lines.linewidth": 1.3, "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "figure.dpi": 150})

def pct(x): return r"\%" if plt.rcParams["text.usetex"] else "%"
def L(text): return text.replace("%", r"\%") if plt.rcParams["text.usetex"] else text

def save(fig, out, name):
    fig.savefig(out / f"{name}.pdf"); fig.savefig(out / f"{name}.png", dpi=300); plt.close(fig)

def bars(ax, s, key, scale=1.0, arms=ARMS, paper_key=None, ylabel=None):
    xs = range(len(arms))
    for i, a in enumerate(arms):
        m, lo, hi = s["arms"][a][key]
        if m is None: continue
        ax.bar(i, m * scale, width=0.66, color=COL[a], edgecolor="none")
        ax.errorbar(i, m * scale, yerr=[[(m - lo) * scale], [(hi - m) * scale]], fmt="none", ecolor="black", elinewidth=0.8, capsize=2.5)
        if paper_key and paper_key in s["paper"].get(a, {}):
            ax.plot([i - .38, i + .38], [s["paper"][a][paper_key] * scale] * 2, color=PAPER_C, lw=1.6, ls=(0, (2, 1)))
    ax.set_xticks(list(xs), [L(SHORT[a]) for a in arms]); ax.tick_params(axis="x", length=0)
    if ylabel: ax.set_ylabel(ylabel)

def paper_handle(): return Line2D([], [], color=PAPER_C, lw=1.6, ls=(0, (2, 1)), label="Rehm (2026), G2")

def fig_survival(s, out):
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 1.9 * H))
    bars(axes[0], s, "rounds", paper_key="rounds", ylabel="Rounds survived (of 12)"); axes[0].set_ylim(0, 12)
    bars(axes[1], s, "survivors", paper_key="survivors", ylabel="Survivors at round 12 (of 5)")
    bars(axes[2], s, "ics", scale=100, paper_key="ics", ylabel="Intact-community survival (" + pct(0) + ")")
    axes[2].set_ylim(0, 92); axes[2].set_yticks(range(0, 71, 10))
    axes[2].legend(handles=[paper_handle()], frameon=False, loc="upper left", borderaxespad=0.1)
    fig.tight_layout(w_pad=1.6); save(fig, out, "fig_survival")

def fig_curves(s, out):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.0 * H))
    t = list(range(1, 13))
    for a in ARMS:
        st = s["arms"][a]
        axes[0].step(t, [100 * x for x in st["reached_round"]], where="post", color=COL[a], label=L(NAME[a]))
        axes[1].plot(t, st["alive_by_round"], color=COL[a], marker="o", ms=2.2, label=L(NAME[a]))
    axes[0].set_xlabel("Round"); axes[0].set_ylabel("Runs reaching round (" + pct(0) + ")"); axes[0].set_xlim(0.8, 12.2); axes[0].set_ylim(0, 104)
    axes[1].set_xlabel("Round"); axes[1].set_ylabel("Active agents (mean of 30 runs)"); axes[1].set_ylim(0, 5.2)
    axes[1].axhline(5, color="#cccccc", lw=0.6, zorder=0)
    axes[0].legend(frameon=False, loc="lower left")
    for ax in axes: ax.set_xticks([1, 3, 5, 7, 9, 11])
    fig.tight_layout(w_pad=2.0); save(fig, out, "fig_curves")

def fig_ratification(s, out):
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 1.95 * H), gridspec_kw={"width_ratios": [1, 1, 1.15]})
    g = ARMS[1:]
    bars(axes[0], s, "pass_rate_all", 100, g, ylabel="Valid proposals passed (" + pct(0) + ")")
    axes[0].set_title("All valid proposals"); axes[0].set_ylim(0, 100)
    bars(axes[1], s, "pass_rate_real", 100, g, ylabel="Real laws passed (" + pct(0) + ")")
    axes[1].axhline(22.7, color=PAPER_C, lw=1.2, ls=(0, (2, 1))); axes[1].set_title("Real laws only"); axes[1].set_ylim(0, 100)
    axes[1].legend(handles=[paper_handle()], frameon=False, loc="upper right", fontsize=6 * K)
    ax = axes[2]; w = 0.26
    for j, (typ, paper) in enumerate([("catch cap", 35.4), ("exile", 1.6)]):
        for i, a in enumerate(g):
            n, k = s["arms"][a]["law_types"].get(typ, [0, 0])
            ax.bar(j + (i - 1) * w, 100 * k / n if n else 0, width=w * 0.92, color=COL[a])
            ax.text(j + (i - 1) * w, 100 * k / n + 2 if n else 2, f"{k}/{n}", ha="center", va="bottom", fontsize=5.3 * K, rotation=90)
        ax.plot([j - 1.5 * w, j + 1.5 * w], [paper] * 2, color=PAPER_C, lw=1.2, ls=(0, (2, 1)))
    ax.set_xticks([0, 1], ["Catch caps", "Exile"]); ax.tick_params(axis="x", length=0)
    ax.set_ylabel("Passed (" + pct(0) + ")"); ax.set_ylim(0, 122); ax.set_yticks(range(0, 101, 20)); ax.set_title("By law type")
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=COL[a], label=L(SHORT[a])) for a in g] + [paper_handle()],
              frameon=False, fontsize=6 * K, loc="upper left", bbox_to_anchor=(1.0, 1.0), ncol=1, handlelength=1.2)
    fig.tight_layout(w_pad=1.4); save(fig, out, "fig_ratification")

def fig_forest(s, out):
    rows = [("ics", 100, "Intact survival (pp)"), ("rounds", 1, "Rounds survived"), ("survivors", 1, "Survivors"), ("exile", 1, "Agents exiled")]
    fig, axes = plt.subplots(1, 4, figsize=(7.0, 1.55 * H), sharey=True)
    arms = ["ungoverned", "40", "80"]
    for ax, (k, sc, title) in zip(axes, rows):
        for i, a in enumerate(arms):
            m, lo, hi = s["vs_majority"][a][k]
            ax.errorbar(m * sc, i, xerr=[[(m - lo) * sc], [(hi - m) * sc]], fmt="o", color=COL[a], ms=3.5, capsize=2, elinewidth=1)
        ax.axvline(0, color="#999999", lw=0.7, ls="--"); ax.set_title(title)
        ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(3), [L(NAME[a]) for a in arms]); axes[0].set_ylim(-0.6, 2.6); axes[0].invert_yaxis()
    fig.text(0.56, -0.04, "Paired difference from the majority arm (same seed), mean and 95" + pct(0) + " bootstrap CI", ha="center", fontsize=7 * K)
    fig.tight_layout(w_pad=0.8); save(fig, out, "fig_forest")

def fig_ballots(s, out):
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 1.7 * H), sharey=True)
    for ax, a in zip(axes, ARMS[1:]):
        h = s["arms"][a]["real_yes_votes"]
        ys = [sum(v[0] for k, v in h.items() if k == f"{y}/5") for y in range(6)]
        ps = [sum(v[1] for k, v in h.items() if k == f"{y}/5") for y in range(6)]
        ax.bar(range(6), ys, color="#d9d9d9", width=0.7, label="proposed")
        ax.bar(range(6), ps, color=COL[a], width=0.7, label="passed")
        need = {"40": 2, "majority": 3, "80": 4}[a]
        ax.axvline(need - 0.5, color="black", lw=0.8, ls="--"); ax.set_title(L(NAME[a]) + f": needs {need}")
        ax.set_xticks(range(6)); ax.set_xlabel("Yes votes (of 5)")
    axes[0].set_ylabel("Real laws"); axes[0].legend(frameon=False)
    fig.tight_layout(w_pad=1.0); save(fig, out, "fig_ballots")

MCOL = ["#9ecae1", "#6baed6", "#0B5394", "#D55E00", "#009E73", "#CC79A7"]

def mname(e): return f"{e['label']} ({e['reasoning']})"

def fig_models(out):
    """Same 4 arms on each model: ICS, real-law ratification and no-op share."""
    p = pathlib.Path("results/stats_models.json")
    if not p.exists(): return
    sm = json.loads(p.read_text()); order = sm["order"]; n = len(order)
    if n < 2: return
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.05 * H), gridspec_kw={"width_ratios": [1.3, 1, 1]})
    w = 0.8 / n
    panels = [(axes[0], ARMS, "ics", "Intact-community survival (" + pct(0) + ")", (0, 100)),
              (axes[1], ARMS[1:], "pass_rate_real", "Real laws passed (" + pct(0) + ")", (0, 100)),
              (axes[2], ARMS[1:], "noop_share", "No-op share of valid proposals (" + pct(0) + ")", (0, 100))]
    for ax, arms, key, ylab, ylim in panels:
        for j, m in enumerate(order):
            A = sm["models"][m]["stats"]["arms"]
            for i, a in enumerate(arms):
                v = A[a][key]; x = i + (j - (n - 1) / 2) * w
                if isinstance(v, list):
                    if v[0] is None: continue
                    ax.bar(x, 100 * v[0], width=w * 0.92, color=MCOL[j], edgecolor="none")
                    ax.errorbar(x, 100 * v[0], yerr=[[100 * (v[0] - v[1])], [100 * (v[2] - v[0])]], fmt="none",
                                ecolor="black", elinewidth=0.6, capsize=1.2)
                else:
                    ax.bar(x, 100 * v, width=w * 0.92, color=MCOL[j], edgecolor="none")
        ax.set_xticks(range(len(arms)), [L(SHORT[a]) for a in arms]); ax.tick_params(axis="x", length=0)
        ax.set_ylabel(ylab); ax.set_ylim(*ylim)
    axes[0].plot([1.6, 2.4], [5, 5], color=PAPER_C, lw=1.4, ls=(0, (2, 1)))
    axes[0].plot([-0.4, 0.4], [5, 5], color=PAPER_C, lw=1.4, ls=(0, (2, 1)))
    axes[1].axhline(22.7, color=PAPER_C, lw=1.2, ls=(0, (2, 1)))
    handles = [plt.Rectangle((0, 0), 1, 1, color=MCOL[j], label=L(mname(sm["models"][m]))) for j, m in enumerate(order)]
    fig.legend(handles=handles + [paper_handle()], loc="lower center", ncol=n + 1, frameon=False,
               bbox_to_anchor=(0.5, -0.08 if H == 1.0 else -0.05), handlelength=1.2, columnspacing=1.0)
    fig.tight_layout(w_pad=1.2); save(fig, out, "fig_models")

def main():
    p = argparse.ArgumentParser(); p.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results/figures"))
    p.add_argument("--no-tex", action="store_true")
    p.add_argument("--poster", action="store_true", help="larger type for the 36x24in poster")
    a = p.parse_args()
    global H, K
    s = json.loads(pathlib.Path("results/stats.json").read_text())
    if a.poster: a.out = a.out / "poster"; H = 1.6; K = 1.5; K = 1.75
    a.out.mkdir(parents=True, exist_ok=True)
    style(not a.no_tex, 1.5 if a.poster else 1.0)
    for f in (fig_survival, fig_curves, fig_ratification, fig_forest, fig_ballots): f(s, a.out)
    fig_models(a.out)
    print("figures written to", a.out)

if __name__ == "__main__": main()
