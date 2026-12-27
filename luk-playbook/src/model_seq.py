"""Iteration 16: deep network on raw charts. Reads 128 days of price/volume for each stock (scaled by its own daily range) and predicts its 5/20/40-day rank.
usage: model_seq.py 2017   (train on years <= 2017, score us 2018-2023)   |   model_seq.py 2023  (then score 2024-2026)"""
import sys, time, gc, numpy as np, pandas as pd, torch, model_exp as me
from numba import njit, prange
from panel import DATA
torch.set_num_threads(4); T0 = time.time(); W = 128; CH = 8; tch = torch.nn
@njit(parallel=True)
def gather(A, t, j, W, out):
    n, c = len(t), A.shape[0]
    for i in prange(n):
        for k in range(c):
            for w in range(W):
                v = A[k, t[i] - W + 1 + w, j[i]]; out[i, k, w] = v if np.isfinite(v) else 0.
def prep(n):
    S, M = me.targets(n); P = S["P"]; C = pd.DataFrame(P["close"]).ffill(limit=5).to_numpy(np.float32); adr = np.maximum(np.nan_to_num(S["ADR"], nan=.03), .01).astype(np.float32); L = np.full_like(C, np.nan); L[1:] = np.log(C[1:] / C[:-1]); lc = np.log(C); mv = lambda x, w: pd.DataFrame(x).ewm(span=w, min_periods=1).mean().to_numpy(np.float32); V = np.log1p(np.nan_to_num(P["volume"] * P["close"])).astype(np.float32); q = list(S["cols"]).index("QQQ"); ql = np.repeat(np.nan_to_num(L[:, [q]]) * 60, C.shape[1], 1)
    ch = [L / adr, np.log(P["high"] / C) / adr, np.log(P["low"] / C) / adr, np.log(P["open"] / C) / adr, (lc - mv(lc, 21)) / adr / 3, (lc - mv(lc, 150)) / adr / 10, (V - mv(V, 50)), ql]; A = np.stack([np.clip(np.nan_to_num(c), -6, 6).astype(np.float32) for c in ch]); o = dict(A=A, t=M["t"].astype(np.int64), j=M["j"].astype(np.int64), y=M["y"], Y=np.column_stack([M[k] for k in ("k5", "k20", "k40")]).astype(np.float32), k20=M["k20"]); del S, M; gc.collect(); return o
class Block(tch.Module):
    def __init__(s, c, d): super().__init__(); s.n = tch.Sequential(tch.Conv1d(c, c, 3, padding=d, dilation=d, groups=4), tch.BatchNorm1d(c), tch.GELU(), tch.Conv1d(c, c, 1), tch.BatchNorm1d(c), tch.GELU(), tch.Dropout(.1))
    def forward(s, x): return x + s.n(x)
class Net(tch.Module):
    def __init__(s, c=96): super().__init__(); s.i = tch.Conv1d(CH, c, 4, stride=2, padding=1); s.b = tch.Sequential(Block(c, 1), Block(c, 2), tch.AvgPool1d(2), Block(c, 4), Block(c, 8), tch.AvgPool1d(2), Block(c, 1), Block(c, 4)); s.o = tch.Sequential(tch.Linear(3 * c, 128), tch.GELU(), tch.Dropout(.2), tch.Linear(128, 3))
    def forward(s, x): x = s.b(s.i(x)); return s.o(torch.cat([x.mean(2), x.amax(2), x[:, :, -1]], 1))
if __name__ == "__main__":
    last = int(sys.argv[1]); limit = float(sys.argv[2]) * 60; D = {n: prep(n) for n in ("us_a", "us_b", "us")}; print("charts ready", f"{time.time()-T0:.0f}s", flush=True); idx = []
    for i, n in enumerate(D):
        m = D[n]; k = (m["y"] <= last) & (m["t"] >= W) & np.isfinite(m["Y"][:, 1]) & ((m["y"] >= 2010) if n == "us_b" else True)
        if (m["y"] <= last).any(): k &= m["t"] < m["t"][m["y"] <= last].max() - 45; r = np.nonzero(k)[0]; idx.append(np.column_stack([np.full(len(r), i), r]))
    idx = np.concatenate(idx); g = np.random.default_rng(0); g.shuffle(idx); torch.manual_seed(0); net = Net(); bs = 1024; names = list(D); opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=.05); print("parameters", sum(p.numel() for p in net.parameters()), "training charts available", len(idx), flush=True); buf = np.zeros((bs, CH, W), np.float32); t1 = time.time(); st = 0; ema = None; run = 0
    while (el := time.time() - t1) < limit:
        fr = el / limit; [pg.__setitem__("lr", 2e-3 * min(1, st / 200) * (.5 + .5 * np.cos(np.pi * fr)) + 1e-5) for pg in opt.param_groups]; q = idx[(st * bs) % (len(idx) - bs):][:bs]; x = np.empty_like(buf); y = np.empty((bs, 3), np.float32)
        for i, n in enumerate(names):
            s = np.nonzero(q[:, 0] == i)[0]
            if len(s): z = np.empty((len(s), CH, W), np.float32); gather(D[n]["A"], D[n]["t"][q[s, 1]], D[n]["j"][q[s, 1]], W, z); x[s] = z; y[s] = D[n]["Y"][q[s, 1]]
        yt = torch.from_numpy(y - .5); ok = torch.isfinite(yt); net.train(); l = (((net(torch.from_numpy(x)) - torch.nan_to_num(yt)) ** 2) * ok).sum() / ok.sum(); opt.zero_grad(); l.backward(); tch.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); st += 1; run += l.item()
        if st % 300 == 0: print(f"  step {st}, {st*bs/1e6:.2f}M charts seen, loss {run/300:.5f}, {time.time()-T0:.0f}s", flush=True); run = 0
    net.eval(); m = D["us"]; k = np.nonzero((m["y"] > last) & (m["y"] <= (2023 if last == 2017 else 2026)) & (m["t"] >= W))[0]; out = np.full(len(m["t"]), np.nan, np.float32)
    with torch.no_grad():
        for c in range(0, len(k), 4096): q = k[c:c + 4096]; z = np.empty((len(q), CH, W), np.float32); gather(m["A"], m["t"][q], m["j"][q], W, z); out[q] = net(torch.from_numpy(z))[:, 1:].sum(1).numpy()
    np.save(DATA / f"seq_us_{last}.npy", out); torch.save(net.state_dict(), DATA / f"seq_{last}.pt"); d = pd.DataFrame({"t": m["t"], "p": out, "f": m["k20"]}).dropna(); print(f"scored; 20-day skill {d.groupby('t').apply(lambda q: q.p.rank().corr(q.f)).mean():.4f}"); print("done", f"{time.time()-T0:.0f}s")
