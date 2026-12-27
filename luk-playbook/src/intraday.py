"""His entry as he describes it, on hourly bars (2024-02 onward only).
Watchlist and levels are fixed from the PRIOR close. Intraday: price trades through the level, then an hourly bar closes
back on the right side -> enter at that close + slippage, stop beyond the day's extreme so far. Later hours can stop it out the same day."""
import numpy as np, pandas as pd, pickle
from panel import DATA, lag
def build(S, verbose=True):
    P = S["P"]; C = P["close"]; D = S["dates"]; cols = list(S["cols"]); T, N = C.shape
    E9, E21, E50 = S["E9"], S["E21"], S["E50"]; ADR = S["ADR"]; pos = {d: i for i, d in enumerate(D)}
    rows = []; miss = 0
    for f in sorted((DATA / "hourly").glob("*.parquet")):
        s = f.stem
        if s in ("QQQ", "SPY", "IWM", "SOXX") or s not in cols: continue
        j = cols.index(s); h = pd.read_parquet(f); h = h[(h.index.hour * 60 + h.index.minute >= 570) & (h.index.hour < 16)]
        for day, g in h.groupby(h.index.normalize()):
            t = pos.get(day)
            if t is None or t < 160 or not S["liq"][t - 1, j] or len(g) < 4: continue
            p = t - 1; c1 = C[p, j]; a = ADR[p, j]
            if not (c1 == c1 and a == a): continue
            if abs(g["close"].iloc[-1] / C[t, j] - 1) > .03: miss += 1; continue          # adjustment mismatch between feeds
            hi, lo, cl = g["high"].to_numpy(), g["low"].to_numpy(), g["close"].to_numpy(); op = g["open"].iloc[0]
            up = c1 > E50[p, j]; e9u = E9[p, j] > E9[p - 5, j]; e21u = E21[p, j] > E21[p - 10, j]
            L = []
            if up and e9u and e21u: L.append((1, 1, E9[p, j]))
            if up and e21u: L.append((2, 1, E21[p, j]))
            if E50[p, j] > E50[p - 10, j] and c1 > E50[p, j] * .97: L.append((3, 1, E50[p, j]))
            if not up and not e21u: L = L + [(-1, -1, v) for v in (E9[p, j], E21[p, j]) if v > c1 * .97]
            for typ, d, lv in L:
                ext = np.minimum.accumulate(lo) if d > 0 else np.maximum.accumulate(hi)
                tag = (ext < lv) if d > 0 else (ext > lv); sig = tag & (d * (cl - lv) > 0); k = np.argmax(sig)
                if not sig[k]: continue
                rest = (lo[k + 1:] <= ext[k]) if d > 0 else (hi[k + 1:] >= ext[k])
                rows.append((t, j, typ, d, cl[k], ext[k], bool(rest.any()), op / c1 - 1, k))
    E = pd.DataFrame(rows, columns=["t", "j", "k", "d", "px", "stop", "out0", "gap", "bar"]).sort_values(["t", "j", "k"])
    if verbose: print("hourly entries", len(E), "feed mismatches skipped", miss, D[E.t.min()], D[E.t.max()])
    E.to_parquet(DATA / "intraday_events.parquet"); return E
if __name__ == "__main__": build(pickle.load(open(DATA / "setups.pkl", "rb")))
