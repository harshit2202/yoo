"""How good would a strategy have to be to make 200% EVERY year? With the best possible leverage, chance per year = Phi(Sharpe - 1.48),
because log(3)=1.0986 and the best yearly volatility is sqrt(2*1.0986)=148%. Checked by resampling the real daily returns in 20-day blocks."""
import numpy as np, pandas as pd
from scipy.stats import norm
from panel import ROOT, DATA
g = np.random.default_rng(0); rd = lambda n: pd.read_csv(ROOT / f"results/{n}_daily_returns_2005_2026.csv", index_col=0, parse_dates=True).iloc[:, 0]
print("Sharpe needed (perfect leverage, no borrowing cost):"); [print(f"  {int(p*100)}% chance of three 200% years in a row -> Sharpe {norm.ppf(p ** (1/3)) + (2*np.log(3))**.5:.1f}") for p in (.05, .5, .9)]
for n in ("v2", "v3"):
    r = rd(n)
    for lab, s in (("2005-2026", r), ("2024-2026 only", r["2024":])):
        x = s.to_numpy(); best = (0, 0, 0)
        for L in (1, 2, 3, 4, 5, 6, 8):
            z = np.clip(x * L - max(L - 1, 0) * .06 / 252, -.999, None); st = g.integers(0, len(z) - 20, (4000, 38)); q = np.log1p(z)[(st[:, :, None] + np.arange(20)).reshape(4000, -1)[:, :756]].reshape(4000, 3, 252).sum(2); p = (q > np.log(3)).all(1).mean(); one = (q > np.log(3)).mean()
            if p > best[0]: best = (p, L, one)
        print(f"{n} {lab:15s} Sharpe {s.mean()/s.std()*252**.5:.2f}: best chance of 200% in all three years {best[0]*100:.1f}% at {best[1]}x leverage; in a single year {best[2]*100:.0f}%")
