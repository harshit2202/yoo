"""Strategy 5 edge search, step 3: turn the features that held up into simple rules and stress-test them.

Usage:
  python s5_edge_rules.py ../results/s5_edge_panel.csv ../results/s5_edge_rules_output.txt

Only features that were clear in the early period AND pointed the same way later are used (s5_edge_tests.py):
  big ratio (log_R), small company (log_mcap), low price after the split (log_post_price),
  not near the 52-week high (dist_hi252), and the small-cap market above its 200-day average.
Every cut-off is taken from the early period (ex-dates before 1-Oct-2024) and then frozen.
"""
import itertools
import sys

import numpy as np
import pandas as pd

PANEL, OUT = sys.argv[1:3]
SPLIT = pd.Timestamp("2024-10-01")
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


P = pd.read_csv(PANEL, parse_dates=["exdate"])
P = P[(P.log_tv >= -1) & ~(P["rank"] <= 250)].copy()
E = P[P.exdate < SPLIT]
cut = {"R": E.R.quantile(2 / 3), "mcap": E.mcap_cr.quantile(1 / 3), "post": E.log_post_price.quantile(1 / 3),
       "hi": E.dist_hi252.quantile(2 / 3)}
say("# Strategy 5 rule tests (cut-offs frozen from ex-dates before Oct-2024)")
say(f"big ratio: R >= {cut['R']:.2f} | small: market cap <= Rs {cut['mcap']:,.0f} cr | "
    f"cheap after split: post-split price <= Rs {10 ** cut['post']:,.0f} | "
    f"not near high: at least {abs(cut['hi'])*100:.0f}% below the 52-week high")
RULES = {
    "big ratio": P.R >= cut["R"] - 1e-9,
    "small company": P.mcap_cr <= cut["mcap"],
    "cheap after split": P.log_post_price <= cut["post"],
    "not near 52w high": P.dist_hi252 <= cut["hi"],
    "small caps above 200-day avg": P.sc_above200 > 0,
}
periods = {"2017-Sep24": P.exdate < SPLIT, "Oct24-Dec25": (P.exdate >= SPLIT) & (P.exdate < "2026-01-01"),
           "2026": P.exdate >= "2026-01-01", "Oct24-Nov26": P.exdate >= SPLIT}


def line(name, mask):
    out = [f"{name:<62}"]
    for lab, pm in periods.items():
        x = P.net[mask & pm]
        if len(x) == 0:
            out.append(f"{lab}: n=0")
            continue
        t = x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan
        out.append(f"{lab}: n={len(x):<3} {x.mean()*100:+5.1f}% med {x.median()*100:+5.1f}% win {np.mean(x > 0)*100:3.0f}% t{t:+5.1f}")
    say(" | ".join(out))


say("\n## All liquid, non-top-250 events")
line("everything", pd.Series(True, index=P.index))
say("\n## One rule at a time")
for k, m in RULES.items():
    line(k, m)
say("\n## Two rules together")
for (a, ma), (b, mb) in itertools.combinations(RULES.items(), 2):
    line(f"{a} + {b}", ma & mb)
say("\n## Three rules together")
for combo in itertools.combinations(RULES.items(), 3):
    line(" + ".join(k for k, _ in combo), np.logical_and.reduce([m for _, m in combo]))

say("\n## Year by year for the main candidates")
CAND = {
    "big ratio": RULES["big ratio"],
    "big ratio + small caps above 200-day avg": RULES["big ratio"] & RULES["small caps above 200-day avg"],
    "big ratio + not near 52w high": RULES["big ratio"] & RULES["not near 52w high"],
    "big ratio + not near high + small caps above 200d": RULES["big ratio"] & RULES["not near 52w high"]
    & RULES["small caps above 200-day avg"],
}
for name, m in CAND.items():
    say(f"  {name}")
    for y in range(2017, 2027):
        x = P.net[m & (P.exdate.dt.year == y)]
        if len(x):
            say(f"    {y}: n={len(x):<3} mean {x.mean()*100:+6.1f}%  median {x.median()*100:+6.1f}%  win {np.mean(x > 0)*100:3.0f}%"
                f"  worst {x.min()*100:+6.1f}%")

say("\n## Robustness for 'big ratio + small caps above 200-day avg'")
m = CAND["big ratio + small caps above 200-day avg"]
late = P.exdate >= SPLIT
for lab, extra in [("only AMFI rank 251-2000", (P["rank"] > 250) & (P["rank"] <= 2000)),
                   ("only ranked companies", P["rank"].notna()),
                   ("only >= Rs 1 cr traded a day", P.log_tv >= 0),
                   ("splits only", P.is_split == 1), ("bonuses only", P.is_split == 0),
                   ("drop the 3 best late trades", ~P.index.isin(P[m & late].net.nlargest(3).index)),
                   ("costs doubled (another 0.5%)", pd.Series(True, index=P.index))]:
        x = P.net[m & late & extra] - (0.005 if "doubled" in lab else 0)
        say(f"  {lab:<32} late n={len(x):<3} mean {x.mean()*100:+5.1f}% median {x.median()*100:+5.1f}% win {np.mean(x > 0)*100:3.0f}%")
say("\n## Late trades for 'big ratio + small caps above 200-day avg'")
cols = ["exdate", "symbol", "kind", "R", "mcap_cr", "net"]
T = P[m & late][cols].sort_values("exdate")
T["net"] = (T.net * 100).round(1)
T["mcap_cr"] = T.mcap_cr.round(0)
say(T.to_string(index=False))
open(OUT, "w").write("\n".join(lines) + "\n")
