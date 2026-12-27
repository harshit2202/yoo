"""Iteration 13: neural net on 25 years. Every stock feature becomes its rank among that day's stocks (so 2005 and 2025 look alike), plus market state.
Three outputs (5/20/40-day rank). Retrained every 3 years on earlier data only, 2 seeds."""
import gc, time, numpy as np, pandas as pd, torch, model_exp as me
from panel import DATA
from numba import njit, prange
torch.set_num_threads(3); T0 = time.time()
@njit(parallel=True)
def dayrank(X, st, en):
    R = np.zeros(X.shape, np.float32)
    for c in prange(X.shape[1]):
        for d in range(len(st)):
            v = X[st[d]:en[d], c]; o = np.argsort(v); n = 0
            for i in range(len(v)): n += not np.isnan(v[i])
            if n < 2: continue
            i = 0
            while i < n:                                   # ties share a rank; missing values stay at 0 (the middle)
                k = i
                while k + 1 < n and v[o[k + 1]] == v[o[i]]: k += 1
                r = ((i + k) / 2) / (n - 1) * 2 - 1
                for z in range(i, k + 1): R[st[d] + o[z], c] = r
                i = k + 1
    return R
def prep(n):
    f = DATA / f"nn_{n}.npy"; _, M = me.targets(n)
    st = np.r_[0, np.nonzero(np.diff(M["t"]))[0] + 1]; en = np.r_[st[1:], len(M["t"])]; X = M["X"]; mid = st[len(st) // 2]; const = np.array([np.nanstd(X[mid:mid + 200, c]) < 1e-7 for c in range(X.shape[1])]); keep = [c for c in range(X.shape[1]) if not (str(M["names"][c]).endswith("_k") and str(M["names"][c])[:-2] in M["names"])]
    if not f.exists(): R = dayrank(X, st, en); R[:, const] = np.clip(np.nan_to_num(X[:, const]), -10, 10); np.save(f, R[:, keep].astype(np.float16)); del R
    o = dict(t=M["t"], y=M["y"], Y=np.column_stack([M[k] for k in ("k5", "k20", "k40")]).astype(np.float32), Z=np.load(f), const=const[keep]); del M, X; gc.collect(); return o
class Net(torch.nn.Module):
    def __init__(s, d, w=384):
        super().__init__(); L = torch.nn; s.a = L.Sequential(L.Linear(d, w), L.LayerNorm(w), L.GELU(), L.Dropout(.2)); s.b = L.ModuleList([L.Sequential(L.Linear(w, w), L.LayerNorm(w), L.GELU(), L.Dropout(.2), L.Linear(w, w)) for _ in range(3)]); s.o = L.Linear(w, 3)
    def forward(s, x):
        x = s.a(x)
        for b in s.b: x = x + b(x)
        return s.o(x)
def train(parts, mu, sd, seed, ep=3, bs=8192):
    torch.manual_seed(seed); g = np.random.default_rng(seed); net = Net(parts[0][0].shape[1]); idx = np.concatenate([np.column_stack([np.full(len(r), i), r]) for i, (_, _, r) in enumerate(parts)]); steps = ep * (len(idx) // bs); opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=.05); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=steps + 1); net.train()
    for e in range(ep):
        g.shuffle(idx)
        for b in range(len(idx) // bs):
            q = idx[b * bs:(b + 1) * bs]; x = np.concatenate([parts[i][0][q[q[:, 0] == i, 1]] for i in range(len(parts))]).astype(np.float32); y = np.concatenate([parts[i][1][q[q[:, 0] == i, 1]] for i in range(len(parts))]); x = torch.from_numpy((x - mu) / sd); y = torch.from_numpy(y - .5); ok = torch.isfinite(y); l = (((net(x) - torch.nan_to_num(y)) ** 2) * ok).sum() / ok.sum(); opt.zero_grad(); l.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); sch.step()
    return net.eval()
if __name__ == "__main__":
    D = {n: prep(n) for n in ("us_a", "us_b", "us", "india")}; print("prepared", D["us"]["Z"].shape, f"{time.time()-T0:.0f}s", flush=True); out = {n: np.full(len(D[n]["t"]), np.nan, np.float32) for n in D}
    for a in range(2005, 2027, 3):
        parts = []
        for n in ("us_a", "us_b", "us"):
            m = D[n]; k = (m["y"] < a) & ((m["y"] >= 2010) if n == "us_b" else True)
            if k.any(): r = np.nonzero(k & (m["t"] < m["t"][m["y"] < a].max() - 45) & np.isfinite(m["Y"][:, 1]) & (m["t"] % 2 == 0))[0]; parts.append((m["Z"], m["Y"], r))
        s = np.concatenate([p[0][p[2][::50]] for p in parts]).astype(np.float32); mu, sd = s.mean(0), s.std(0) + 1e-3; nets = [train(parts, mu, sd, a * 10 + q) for q in range(2)]
        for n in D:
            k = np.nonzero((D[n]["y"] >= a) & (D[n]["y"] < a + 3) & ((D[n]["y"] <= 2009) if n == "us_a" else (D[n]["y"] >= 2010) if n == "us_b" else True))[0]
            for c in range(0, len(k), 200000):
                q = k[c:c + 200000]
                with torch.no_grad(): out[n][q] = sum(z(torch.from_numpy((D[n]["Z"][q].astype(np.float32) - mu) / sd))[:, 1:].sum(1).numpy() for z in nets)
        np.savez(DATA / "nn_scores.npz", **out); print(a, "rows", sum(len(p[2]) for p in parts), f"{time.time()-T0:.0f}s", flush=True)
    print("done")
