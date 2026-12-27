"""Crypto as a second stream: market-neutral book ranked by the stock model (never trained on crypto). Rules chosen on 2020-2023, then 2024-2026 once."""
import sys, itertools, numpy as np, pandas as pd, model_long as ml, port_dev as pv, final2 as f2, markets
from panel import DATA, rank_pct
np.seterr(all="ignore"); S, M = ml.rows("coin"); p = np.load(DATA / "longscore_coin_2.npy"); st = np.isin(S["cols"][M["j"]], markets.CFG["coin"]["mkt"]["etfs"]); p[st] = np.nan; nm = list(M["names"]); dv = M["X"][:, nm.index("dv")]
C = pd.DataFrame(S["P"]["close"], S["dates"], S["cols"]).ffill(); btc = C["BTC-USD"].pct_change().shift(-1)      # engine books open-to-open returns on the same date
def bk(K, H, liq, kind, y0, y1, c0=.0015, fund=.10):
    q = np.where(dv >= liq, p, np.nan); L = ml.port(S, M, q, K, H, c0, y0, y1); X = ml.port(S, M, q, K, H, c0, y0, y1, short=True) if kind == "picked" else -btc.reindex(L.index).fillna(0)
    return .5 * L + .5 * X - .5 * fund / 365
print("average coins per day", {int(y): int((np.isfinite(p) & (M['y'] == y)).sum() / 365) for y in range(2020, 2027)}); T = []
for K, H, lq, kd in itertools.product((3, 5, 10, 20), (5, 10, 20), (0, .3, .5), ("picked", "btc")): r = bk(K, H, lq, kd, 2020, 2023); T.append((r.mean() / r.std() * 365 ** .5, K, H, lq, kd))
T.sort(reverse=True); print("2020-23 best Sharpe:", [(round(a, 2), *b) for a, *b in T[:4]], "median", round(np.median([t[0] for t in T]), 2)); b = T[0][1:]
f2.line(f"crypto neutral {b} 2020-23", bk(*b, 2020, 2023))
if len(sys.argv) > 1:
    f2.line("   TEST 2024-26", bk(*b, 2024, 2026)); f2.line("   TEST, 3x trading fees, 30% funding", bk(*b, 2024, 2026, c0=.0045, fund=.30)); bk(*b, 2020, 2026).to_csv(DATA / "coin_ls.csv")
