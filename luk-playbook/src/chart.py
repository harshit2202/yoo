import json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from panel import ROOT
INK, SUB, GRID, BLUE, ORNG, GRAY = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#9c9c9c"; plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": SUB, "xtick.color": SUB, "ytick.color": INK})
T = json.load(open(ROOT / "results" / "test_2024_2026.json")); f, (a, b) = plt.subplots(2, 1, figsize=(9, 9.6), gridspec_kw=dict(height_ratios=[1.12, 1], hspace=.5)); f.patch.set_facecolor("white")
R = [("Best 50 tuned on 2018–21\n→ traded 2022–23", 105, -19), ("Locked blend tuned on 2018–23\n→ traded 2024–26", 130, 51), ("Re-tuned on 2019–24\n→ traded 2025", 103, 119), ("Re-tuned on 2020–25\n→ traded 2026", 217, -36)]
for i, (n, x, y) in enumerate(R):
    for v, o, c in ((x, -.19, BLUE), (y, .19, ORNG)): a.barh(i + o, v, .33, color=c, zorder=3); a.text(v + (4 if v >= 0 else -4), i + o, f"{v:+d}%", va="center", ha="left" if v >= 0 else "right", fontsize=10.5, zorder=5, bbox=dict(fc="white", ec="none", pad=1.2))
a.set_yticks(range(4), [r[0] for r in R], fontsize=10); a.invert_yaxis(); a.set_xlim(-65, 255); a.axvline(0, color=SUB, lw=1, zorder=4); a.set_title("What the search promised vs what the next years paid", loc="left", fontsize=13.5, fontweight="bold", pad=34); a.set_xlabel("Return per year, after costs")
h = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (BLUE, ORNG)]; a.legend(h, ["Years it was tuned on", "Years it had never seen"], loc="lower left", bbox_to_anchor=(-.01, 1.0), ncol=2, frameon=False, fontsize=10)
Y = ["2024", "2025", "2026*"]; 
for i, k in enumerate(("y2024", "y2025", "y2026")):
    for v, o, c in ((T["blend1"][k] * 100, -.165, ORNG), (T["QQQ"][k] * 100, .165, GRAY)): b.bar(i + o, v, .3, color=c, zorder=3); b.text(i + o, v + (5 if v >= 0 else -5), f"{v:+.0f}%", ha="center", va="bottom" if v >= 0 else "top", fontsize=10.5)
b.axhline(200, color=SUB, lw=1.5, ls=(0, (6, 4)), zorder=2); b.text(2.48, 204, "Your target: +200%", ha="right", va="bottom", color=SUB, fontsize=10); b.axhline(0, color=SUB, lw=1, zorder=4); b.set_xticks(range(3), Y, fontsize=10.5); b.set_ylim(-35, 230); b.set_xlim(-.5, 2.5); b.set_ylabel("Return in the year")
b.set_title("Locked strategy on the unseen years", loc="left", fontsize=13.5, fontweight="bold", pad=34); b.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (ORNG, GRAY)], ["Locked six-strategy blend (worst drop −54%)", "Nasdaq-100 fund, QQQ (worst drop −23%)"], loc="lower left", bbox_to_anchor=(-.01, 1.0), ncol=2, frameon=False, fontsize=10)
for x, ax in ((a, "x"), (b, "y")):
    x.grid(axis=ax, color=GRID, lw=.8, zorder=0); x.set_axisbelow(True); x.tick_params(length=0); [s.set_visible(False) for s in x.spines.values()]; (x.xaxis if ax == "x" else x.yaxis).set_major_formatter(lambda v, _: f"{v:.0f}%")
f.text(.02, .012, "*2026 through December 24. Slippage, margin interest and borrow fees included; taxes not included.", fontsize=9, color=SUB); f.savefig(ROOT / "results" / "summary.png", dpi=200, bbox_inches="tight", facecolor="white")
