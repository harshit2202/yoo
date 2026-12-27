"""Iteration 5: bigger models on all liquid stock-days, walk-forward by year.
 A) 'tree'  LightGBM, 127 leaves, stock + market features, two targets (day-rank of forward return, and P(top 5% mover))
 B) 'cnn'   1-D conv net on the last 60 days of open/high/low/close/volume plus the tabular features"""
import sys, time, pickle, numpy as np, pandas as pd, lightgbm as lgb
from panel import DATA
from model_xs import matrix
def trees(M, y, dn, years, X):
    prm = dict(learning_rate=.03, num_leaves=127, min_data_in_leaf=3000, feature_fraction=.35, bagging_fraction=.4, bagging_freq=1, lambda_l2=100, verbose=-1, num_threads=4, max_bin=127); R = {}
    for nm, h, obj in (("tree_r5", 5, "regression"), ("tree_r20", 20, "regression"), ("tree_top10", 10, "binary")):
        out = np.full(len(y), np.nan, np.float32); k = M[f"k{h}"]
        for yr in years:
            tr = (dn < np.datetime64(f"{yr}-01-01") - np.timedelta64(45, "D")) & np.isfinite(k); te = y == yr
            lab = k[tr] if obj == "regression" else (k[tr] > .95).astype(float)
            out[te] = lgb.train({**prm, "objective": obj}, lgb.Dataset(X[tr], lab), 500).predict(X[te])
        R[nm] = out; print(nm, "trained", f"{time.time()-T0:.0f}s", flush=True)
    return R
def cnn(S, M, y, dn, years, X):
    import torch, torch.nn as nn; torch.set_num_threads(4); torch.manual_seed(0)
    P = S["P"]; Cf = pd.DataFrame(P["close"]).ffill().to_numpy(np.float32); A = np.nan_to_num(S["ADR"], nan=.03)
    ch = [np.log(np.where(np.isfinite(P[k]), P[k], Cf)) for k in ("open", "high", "low", "close")]; v = pd.DataFrame(np.log1p(P["volume"])).ffill().to_numpy(np.float32)
    mu, sd = np.nanmean(X[y < min(years)], 0), np.nanstd(X[y < min(years)], 0) + 1e-6; Z = np.clip(np.nan_to_num((X - mu) / sd), -5, 5).astype(np.float32); t, j = M["t"], M["j"]
    def batch(i):
        w = t[i][:, None] + np.arange(-59, 1); jj = j[i][:, None]; c0 = Cf[t[i], j[i]][:, None]; a = A[t[i], j[i]][:, None]
        q = np.stack([(c[w, jj] - np.log(c0)) / a / 8 for c in ch] + [(v[w, jj] - v[w, jj].mean(1, keepdims=True))], 1); return torch.from_numpy(np.clip(np.nan_to_num(q), -6, 6).astype(np.float32)), torch.from_numpy(Z[i])
    class Net(nn.Module):
        def __init__(s, f):
            super().__init__(); s.c = nn.Sequential(nn.Conv1d(5, 32, 5, 2, 2), nn.BatchNorm1d(32), nn.GELU(), nn.Conv1d(32, 64, 5, 2, 2), nn.BatchNorm1d(64), nn.GELU(), nn.Conv1d(64, 96, 3, 2, 1), nn.BatchNorm1d(96), nn.GELU(), nn.AdaptiveAvgPool1d(4), nn.Flatten())
            s.h = nn.Sequential(nn.Linear(96 * 4 + f, 192), nn.GELU(), nn.Dropout(.3), nn.Linear(192, 64), nn.GELU(), nn.Dropout(.2), nn.Linear(64, 2))
        def forward(s, a, b): return s.h(torch.cat([s.c(a), b], 1))
    out = np.full(len(y), np.nan, np.float32); rng = np.random.default_rng(0); Yt = np.stack([M["k5"], M["k20"]], 1).astype(np.float32) - .5
    for yr in years:
        tr = np.flatnonzero((dn < np.datetime64(f"{yr}-01-01") - np.timedelta64(45, "D")) & np.isfinite(Yt).all(1) & (t >= 200)); net = Net(Z.shape[1]); steps = 700; op = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=.02); sc = torch.optim.lr_scheduler.OneCycleLR(op, 3e-3, total_steps=steps); net.train()
        for s in range(steps):
            i = rng.choice(tr, 2048); a, b = batch(i); l = ((net(a, b) - torch.from_numpy(Yt[i])) ** 2).mean(); op.zero_grad(); l.backward(); op.step(); sc.step()
        net.eval(); te = np.flatnonzero(y == yr)
        with torch.no_grad():
            for q in range(0, len(te), 8192): i = te[q:q + 8192]; out[i] = net(*batch(i)).mean(1).numpy()
        print("cnn", yr, f"{time.time()-T0:.0f}s", flush=True)
    return {"cnn": out}
def full(S, M):
    mk = S["mk"]; return np.column_stack([M["X"]] + [np.asarray(mk[k], np.float32)[M["t"]] for k in mk])
if __name__ == "__main__":
    T0 = time.time(); tag = sys.argv[1]; years = range(2018, 2024) if tag == "dev" else range(2024, 2027)
    S, M = matrix(); y = S["dates"].year.values[M["t"]]; dn = S["dates"][M["t"]].values; X = full(S, M)
    R = trees(M, y, dn, years, X); np.savez(DATA / f"big_{tag}.npz", **R); R.update(cnn(S, M, y, dn, years, M["X"])); np.savez(DATA / f"big_{tag}.npz", **R); print("done", flush=True)
