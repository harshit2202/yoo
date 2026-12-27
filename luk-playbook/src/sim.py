"""Glue: score events -> run portfolio -> yearly stats. TEST years are masked unless asked for."""
import numpy as np, pandas as pd
from engine import simulate, pvec
def run(S, score, ok, y0, y1, **kw):
    """score: higher = taken first within a day. Trades dates y0-01-01 .. y1-12-31."""
    D = S["dates"]; o = np.lexsort((-score, S["t"])); o = o[ok[o]]; P = S["P"]
    t0, t1 = D.searchsorted(f"{y0}-01-01"), D.searchsorted(f"{y1}-12-31", side="right")
    eq, g, n, tr = simulate(P["open"], P["high"], P["low"], P["close"], S["E9"], S["E21"], S["E50"], S["ADR"], S["DV"], S["t"][o].astype(np.int64), S["j"][o].astype(np.int64),
                            S["d"][o].astype(np.float64), S["stop"][o], np.ones(len(o), np.bool_), t0, t1, pvec(**kw), np.zeros(0), np.zeros(0, np.bool_))
    eq = pd.Series(eq, D[t0:t1]); tr = pd.DataFrame(tr, columns=["ev", "tx", "dir", "R", "pnl", "days", "j"]); tr["ev"] = o[tr["ev"].astype(int)] if len(tr) else []
    return eq, pd.Series(g, D[t0:t1]), tr
def run_intra(S, E, score, y0, y1, **kw):
    """E: intraday events (already filtered). Order inside a day is by hour, then score, so nothing later is known."""
    D = S["dates"]; o = np.lexsort((-score, E["k"].to_numpy(), E["t"].to_numpy())); P = S["P"]; t0, t1 = D.searchsorted(f"{y0}-01-01"), D.searchsorted(f"{y1}-12-31", side="right"); g = lambda c, ty: E[c].to_numpy()[o].astype(ty)
    eq, gr, n, tr = simulate(P["open"], P["high"], P["low"], P["close"], S["E9"], S["E21"], S["E50"], S["ADR"], S["DV"], g("t", np.int64), g("j", np.int64), g("d", np.float64), g("stop", np.float64),
                            np.ones(len(o), np.bool_), t0, t1, pvec(**kw), g("px", np.float64), g("out0", np.bool_))
    eq = pd.Series(eq, D[t0:t1]); tr = pd.DataFrame(tr, columns=["ev", "tx", "dir", "R", "pnl", "days", "j"]); tr["ev"] = o[tr["ev"].astype(int)] if len(tr) else []
    return eq, pd.Series(gr, D[t0:t1]), tr
def yearly(eq, start=1e5):
    last = eq.groupby(eq.index.year).last(); prev = last.shift(1).fillna(start); return last / prev - 1
def stats(eq, tr=None, g=None, start=1e5):
    yr = yearly(eq, start); r = eq.pct_change().fillna(eq.iloc[0] / start - 1); n = len(eq) / 252
    d = dict(cagr=(max(eq.iloc[-1], 1) / start) ** (1 / n) - 1, worst=yr.min(), maxdd=(eq / eq.cummax().clip(lower=start) - 1).min(), sharpe=r.mean() / (r.std() + 1e-12) * 252 ** .5)
    if tr is not None and len(tr): d.update(trades_yr=len(tr) / n, avgR=tr["R"].mean(), win=(tr["R"] > 0).mean())
    if g is not None: d["gross"] = g.mean()
    return d, yr
def show(name, eq, tr, g):
    d, yr = stats(eq, tr, g); print(f"{name:34s} CAGR {d['cagr']*100:7.1f}% DD {d['maxdd']*100:6.1f}% Sh {d['sharpe']:5.2f} n/yr {d.get('trades_yr',0):5.0f} avgR {d.get('avgR',0):6.3f} win {d.get('win',0):.2f} gross {d['gross']:.2f} | " + " ".join(f"{int(k)%100}:{v*100:.0f}" for k, v in yr.items()), flush=True)
