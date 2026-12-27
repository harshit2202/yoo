"""What would 200% in EVERY year require? Leverage sweep on real test returns + block bootstrap + the Sharpe-ratio arithmetic."""
import numpy as np, pandas as pd
from panel import ROOT
e = pd.read_csv(ROOT/"results"/"blend_equity_2024_2026.csv", index_col=0, parse_dates=True).iloc[:, 0]; r = (e / e.shift(1).fillna(1e5) - 1)
print("Leverage sweep on the locked blend (test years, 7% margin interest)")
for L in (.25, .5, 1, 1.5, 2, 3, 4): x = r * L - max(L - 1, 0) * .07 / 252; q = (1 + x.clip(lower=-1)).cumprod(); y = (1 + x).groupby(x.index.year).prod() - 1; print(f"  {L:4.2f}x: " + " ".join(f"{k}: {v*100:5.0f}%" for k, v in y.items()) + f" | CAGR {(q.iloc[-1]**(252/len(r))-1)*100:4.0f}% maxDD {((q/q.cummax()).min()-1)*100:4.0f}%")
rng = np.random.default_rng(0); v = r.to_numpy(); n = len(v)
def boot(L, k=20000, b=10):
    s = rng.integers(0, n - b, (k, 3, 26)); i = (s[..., None] + np.arange(b)).reshape(k, 3, -1)[:, :, :252]; x = v[i] * L - max(L - 1, 0) * .07 / 252; w = np.cumsum(np.log(np.maximum(1 + x, 1e-6)), 2); y = np.exp(w[:, :, -1]) - 1; f = w.reshape(k, -1) if False else np.concatenate([w[:, 0], w[:, 0, -1:] + w[:, 1], w[:, 0, -1:] + w[:, 1, -1:] + w[:, 2]], 1); dd = np.exp((f - np.maximum.accumulate(np.maximum(f, 0), 1)).min(1)) - 1
    return (y[:, 0] >= 2).mean(), (y >= 2).all(1).mean(), (y < 0).any(1).mean(), (dd < -.5).mean(), np.median(np.exp(f[:, -1] / 3) - 1)
print("If the future looks like 2024-2026 (20,000 simulated 3-year paths):")
for L in (1, 1.5, 2, 3): a, b, c, d, m = boot(L); print(f"  {L}x: chance of 200%+ in one year {a*100:4.1f}% | in all three years {b*100:5.2f}% | at least one losing year {c*100:3.0f}% | drawdown worse than 50% at some point {d*100:3.0f}% | median CAGR {m*100:.0f}%")
from math import log, sqrt, erf
print("Theory: chance that all 3 years are >= +200% at the best possible leverage, by Sharpe ratio")
for S in (1, 1.5, 2, 3, 4, 5):
    best = max(((.5 * (1 + erf(((S * s - s * s / 2 - log(3)) / s) / sqrt(2)))) ** 3, s) for s in np.arange(.1, 6, .02)); print(f"  Sharpe {S}: {best[0]*100:5.1f}%  (needs {best[1]*100:.0f}% annual volatility)")
