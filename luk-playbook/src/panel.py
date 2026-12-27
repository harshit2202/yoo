"""Stack per-symbol files into date x symbol matrices and compute point-in-time features.
Every feature dated t uses bars up to and including t. Levels used for triggers use t-1."""
import pathlib, numpy as np, pandas as pd, numba as nb
ROOT = pathlib.Path(__file__).resolve().parents[1]; DATA = ROOT / "data"
from download import ETFS

@nb.njit(parallel=True, cache=True)
def ema(x, n):
    T, N = x.shape; out = np.full((T, N), np.nan, np.float32); a = 2.0 / (n + 1)
    for j in nb.prange(N):
        e = np.nan; c = 0
        for t in range(T):
            v = x[t, j]
            if v != v: continue
            e = v if e != e else e + a * (v - e); c += 1
            if c >= min(n, 60): out[t, j] = e
    return out

@nb.njit(parallel=True, cache=True)
def roll(x, n, kind):                       # 0 mean, 1 max, 2 min ; needs n valid bars in a row of history
    T, N = x.shape; out = np.full((T, N), np.nan, np.float32)
    for j in nb.prange(N):
        for t in range(n - 1, T):
            s = 0.0; mx = -1e30; mn = 1e30; ok = True
            for k in range(t - n + 1, t + 1):
                v = x[k, j]
                if v != v: ok = False; break
                s += v; mx = max(mx, v); mn = min(mn, v)
            if ok: out[t, j] = s / n if kind == 0 else (mx if kind == 1 else mn)
    return out

def lag(x, k=1):
    o = np.full_like(x, np.nan); o[k:] = x[:-k]; return o

def rank_pct(x, mask):
    y = np.where(mask, x, np.nan)
    return pd.DataFrame(y).rank(axis=1, pct=True).to_numpy(np.float32)

def build():
    files = sorted((DATA / "daily").glob("*.parquet"))
    cal = pd.read_parquet(DATA / "daily" / "SPY.parquet").index
    cols, M = [], {k: [] for k in ("open", "high", "low", "close", "volume", "rawf")}
    bad = 0
    for f in files:
        d = pd.read_parquet(f)
        if len(d) < 80: continue
        d = d.reindex(cal)
        o, h, l, c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
        ok = (l > 0) & (h >= np.maximum(o, c) * 0.999) & (l <= np.minimum(o, c) * 1.001) & (d["volume"].to_numpy() > 0)
        # drop vendor glitches: a >8x one-day move that fully reverses the next day
        r = c / pd.Series(c).ffill().shift(1).to_numpy(); r2 = pd.Series(r).shift(-1).to_numpy()
        gl = ((r > 5) & (r2 < 0.3)) | ((r < 0.2) & (r2 > 3)); bad += int(np.nansum(gl)); ok &= ~gl
        for k in M: M[k].append(np.where(ok, d[k].to_numpy(), np.nan).astype(np.float32 if k != "volume" else np.float64))
        cols.append(f.stem)
    P = {k: np.column_stack(v) for k, v in M.items()}
    print("panel", P["close"].shape, "glitch bars dropped", bad)
    np.savez(DATA / "panel.npz", cols=np.array(cols), dates=cal.values.astype("datetime64[D]"), **P)

if __name__ == "__main__":
    build()
