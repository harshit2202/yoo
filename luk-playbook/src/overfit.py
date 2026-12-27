"""How much of the search result is luck? Distribution of outcomes + probability of backtest overfitting (CSCV)."""
import sys, pickle, itertools, numpy as np, pandas as pd
from panel import DATA
def load(*fs): return [x for f in fs for x in pickle.load(open(DATA / f, "rb"))]
def pbo(M, blocks=12, cap=6000):
    T = M.shape[1] // blocks * blocks; B = M[:, :T].reshape(len(M), blocks, -1).sum(2); L = []; IS = []; OS = []
    for c in itertools.combinations(range(blocks), blocks // 2):
        o = [b for b in range(blocks) if b not in c]; a = B[:, c].sum(1); b = B[:, o].sum(1); i = a.argmax(); L.append((b < b[i]).mean()); IS.append(a[i]); OS.append(b[i])
    y = blocks / 2 * (T / blocks) / 12
    return np.mean(np.array(L) < .5), np.exp(np.mean(IS) / y) - 1, np.exp(np.mean(OS) / y) - 1
if __name__ == "__main__":
    R = load(*sys.argv[1:]); yr = pd.DataFrame([x[2] for x in R]); st = pd.DataFrame([x[1] for x in R]); M = np.nan_to_num(np.stack([x[3] for x in R]), neginf=-5)
    print("trials", len(R), "| median CAGR %.1f%%" % (st.cagr.median() * 100), "| profitable %.0f%%" % ((st.cagr > 0).mean() * 100))
    for th in (0, .25, .5, 1, 2): print(f"  every dev year >= {th*100:.0f}%: {(yr.min(axis=1) >= th).sum():5d}   CAGR >= {th*100:.0f}%: {(st.cagr >= th).sum():5d}")
    for nm, o in (("by CAGR", st.cagr), ("by worst year", yr.min(axis=1)), ("by Sharpe", st.sharpe)):
        print("top 6", nm)
        for i in o.sort_values(ascending=False).index[:6]: print("  seed", R[i][0], f"CAGR {st.cagr[i]*100:.0f}% DD {st.maxdd[i]*100:.0f}% Sh {st.sharpe[i]:.2f} n/yr {st.trades_yr[i]:.0f} avgR {st.avgR[i]:.2f} |", " ".join(f"{int(k)%100}:{v*100:.0f}" for k, v in yr.loc[i].items()))
    p, a, b = pbo(M); print(f"overfitting probability {p:.2f}; best-of-search: in-sample {a*100:.0f}%/yr -> held-out half {b*100:.0f}%/yr")
