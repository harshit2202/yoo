"""Turn the podcast rules into dated candidate events with point-in-time features."""
import pathlib, numpy as np, pandas as pd, pickle
from panel import DATA, ema, roll, lag, rank_pct
from download import ETFS
SECT = ("SOXX XLK XLF XLE XLV XLI XLY XLP XLU XLB XLRE XLC XBI ITB XRT KRE XOP OIH GDX SIL TAN URA LIT COPX XME JETS IGV HACK ITA KWEB IBIT").split()
TYPES = {1: "pullback EMA9", 2: "pullback EMA21", 3: "pullback EMA50", 4: "breakout", 5: "earnings-type gap", 6: "gap-down reversal long",
         -1: "bounce into declining EMA", -2: "parabolic short", -3: "fake-out near old high", -4: "failed breakout under declining EMA9"}

def load():
    z = np.load(DATA / "panel.npz", allow_pickle=True)
    return {k: z[k] for k in z.files}

US = dict(q='QQQ', iw='IWM', sp='SPY', sect=SECT, etfs=ETFS, minpx=5.0)
def compute(feats_only=False, upto=None, P=None, mkt=US, dvscale=None):
    P = load() if P is None else P
    if upto is not None:                      # used by the look-ahead test: pretend the future does not exist
        n = int(np.searchsorted(P['dates'], np.datetime64(upto), side='right')); P = {k: (v if k == 'cols' else v[:n]) for k, v in P.items()}
    O, H, L, C, V = P["open"], P["high"], P["low"], P["close"], P["volume"]; cols = P["cols"]; ix = {c: i for i, c in enumerate(cols)}
    T, N = C.shape; F = {}
    isetf = np.isin(cols, mkt['etfs'])
    Cf = pd.DataFrame(C).ffill(limit=5).to_numpy(np.float32); R1 = Cf / lag(Cf) - 1
    E9, E21, E50, E150 = ema(C, 9), ema(C, 21), ema(C, 50), ema(C, 150)
    ADR = roll((H / L - 1).astype(np.float32), 20, 0); DV = roll((C * V).astype(np.float32), 20, 0); V50 = roll(V.astype(np.float32), 50, 0)
    raw = C * P["rawf"]; DVr = DV if dvscale is None else (DV * dvscale[:, None]).astype(np.float32)   # liquidity relative to the market's own size
    liq = (DVr >= 50e6) & (raw >= mkt['minpx']) & ~isetf[None, :] & (ADR > .015)
    ret = lambda k: Cf / lag(Cf, k) - 1
    r21, r63, r126 = ret(21), ret(63), ret(126)
    RS = np.nanmean(np.stack([rank_pct(r21, liq), rank_pct(r63, liq), rank_pct(r126, liq)]), 0)
    H252 = pd.DataFrame(H).rolling(252, min_periods=60).max().to_numpy(np.float32)
    H60, H20 = roll(H, 60, 1), roll(H, 20, 1); L10, H10 = roll(L, 10, 2), roll(H, 10, 1); L60 = roll(L, 60, 2)
    gap = O / lag(Cf) - 1; vr = V / lag(V50); clv = (C - L) / np.maximum(H - L, 1e-9)
    ep = ((gap > .05) & (vr > 2.5) & (C > lag(Cf) * 1.04)).astype(np.float32)
    ep60 = pd.DataFrame(ep).rolling(60, min_periods=1).max().to_numpy(np.float32)
    maxrun = pd.DataFrame(lag(Cf) / lag(L60) - 1).rolling(120, min_periods=20).max().to_numpy(np.float32)   # largest 60d run in last ~6m
    dd = C / H252 - 1
    ptop = pd.DataFrame(C / H60 - 1).rolling(60, min_periods=10).min().to_numpy(np.float32)                 # deepest drop from the 60d high
    stk = np.stack([E9, E21, E50]); clus = (stk.max(0) / stk.min(0) - 1) / ADR
    F.update(rs=RS, r21=r21, r63=r63, r126=r126, r5=ret(5), adr=ADR, dv=np.log10(DVr), dhi=dd, ext9=(C / E9 - 1) / ADR, ext21=(C / E21 - 1) / ADR, ext50=(C / E50 - 1) / ADR,
             ext150=(C / E150 - 1) / ADR, s9=(E9 / lag(E9, 5) - 1) / ADR, s21=(E21 / lag(E21, 10) - 1) / ADR, s50=(E50 / lag(E50, 20) - 1) / ADR, clus=clus, gap=gap / ADR, vr=vr, clv=clv,
             ep60=ep60, tight=(H10 / L10 - 1) / ADR, day=R1 / ADR, rng=(H / L - 1) / ADR, maxrun=maxrun, ptop=ptop,
             age=np.minimum(np.cumsum(C == C, 0), 750).astype(np.float32), r252=ret(252), lowvol=pd.DataFrame(V).rolling(5).mean().to_numpy(np.float32) / V50)
    # --- market state (same for all names on a date)
    q, iw, sp = ix[mkt["q"]], ix[mkt["iw"]], ix[mkt["sp"]]
    def col(x): return np.repeat(x[:, None], N, 1).astype(np.float32)
    nl = np.maximum(liq.sum(1), 1)
    br50 = ((C > E50) & liq).sum(1) / nl; lead = ((C > E50) & (C > E150) & liq).sum(1) / nl; nh = ((C >= H252 * .98) & liq).sum(1) / nl
    top = liq & (RS > .85); nt = np.maximum(top.sum(1), 1); lead21 = ((C > E21) & top).sum(1) / nt; lr5 = np.nansum(np.where(top, ret(5), 0), 1) / nt
    mk = dict(q9=(C[:, q] / E9[:, q] - 1) / ADR[:, q], q21=(C[:, q] / E21[:, q] - 1) / ADR[:, q], q50=(C[:, q] / E50[:, q] - 1) / ADR[:, q], q150=(C[:, q] / E150[:, q] - 1) / ADR[:, q],
              qs21=(E21[:, q] / lag(E21, 10)[:, q] - 1) / ADR[:, q], iwq=ret(21)[:, iw] - ret(21)[:, q], iw50=(C[:, iw] / E50[:, iw] - 1) / ADR[:, iw], br50=br50, dbr=br50 - lag(br50[:, None], 10)[:, 0],
              lead=lead, dlead=lead - lag(lead[:, None], 10)[:, 0], nh=nh, lead21=lead21, lr5=lr5, qadr=ADR[:, q], qday=R1[:, q] / ADR[:, q])
    # --- sector by rolling correlation to industry ETFs (refit every 21 days on the past 120 only)
    si = np.array([ix[s] for s in mkt['sect'] if s in ix]); sec = np.zeros((T, N), np.int32); R0 = np.nan_to_num(np.clip(R1, -.3, .3) - np.clip(R1[:, [sp]], -.3, .3))
    for t in range(130, T, 21):
        w = R0[t - 120:t]; z = (w - w.mean(0)) / (w.std(0) + 1e-9); cc = z.T @ z[:, si] / 120; cc[:, (np.nan_to_num(R1[t - 120:t][:, si]) == 0).mean(0) > .5] = -9
        sec[t:t + 21] = si[np.argmax(cc, 1)]
    r = np.arange(T)[:, None]; F["sx21"] = F["ext21"][r, sec]; F["sx50"] = F["ext50"][r, sec]
    er = np.stack([ret(21)[:, si], ret(63)[:, si]]).mean(0); erk = pd.DataFrame(er).rank(axis=1, pct=True).to_numpy(np.float32); back = np.zeros(N, int); back[si] = np.arange(len(si))
    F["srk"] = erk[r, back[sec]]
    if feats_only: return F
    # ------------------------------------------------------------ triggers
    l9, l21, l50 = lag(E9), lag(E21), lag(E50); up9 = l9 > lag(l9, 5); up21 = l21 > lag(l21, 10); up50 = l50 > lag(l50, 10)
    leadg = (C > E50) & (C > E150); Lp = liq & leadg
    ev = {}
    def uc(lv, up): return (L < lv) & (C > lv) & up & (clv > .5)               # undercut and reclaim
    ev[1] = Lp & uc(l9, up9) & up21 & (E9 > E21) & (RS > .6)
    ev[2] = Lp & uc(l21, up21) & up50 & (RS > .6) & ~ev[1]
    ev[3] = liq & (C > E150) & uc(l50, up50) & (RS > .5) & ~ev[1] & ~ev[2]
    ev[4] = Lp & (C > lag(H20)) & (lag(C) <= lag(lag(H20))) & (vr > 1.3) & (clv > .6) & (RS > .6)
    ev[5] = liq & (gap > .05) & (vr > 2.5) & (C >= O) & (C > lag(H20))
    ev[6] = liq & (gap < -.5 * ADR) & (C > O) & (clv > .6) & (lag(F["ext21"]) < -1.5) & (raw > mkt['minpx'])
    dn = lambda lv, k: lv < lag(lv, k)
    rej = lambda lv: (H > lv) & (C < lv) & (clv < .5)
    ev[-1] = liq & (C < E50) & dn(l21, 5) & ((rej(l9) & dn(l9, 3)) | rej(l21) | (rej(l50) & dn(l50, 5)))
    ev[-2] = liq & (lag(F["ext50"]) > 6) & (lag(r21) > .3) & (C < O) & (clv < .4) & (H >= lag(H20))
    ev[-3] = liq & (maxrun > .8) & (ptop < -.2) & (H > .9 * lag(H252)) & (C < lag(L)) & (C < E9) & (lag(C) > lag(E9))
    ev[-4] = liq & (maxrun > .6) & (dd < -.08) & (dd > -.35) & (H > l9 * .995) & (C < l9) & dn(l9, 3) & (clv < .5) & ~ev[-1] & ~ev[-3]
    ev_l = []
    for k, m in ev.items():
        t, j = np.nonzero(m & np.isfinite(ADR) & np.isfinite(RS)); ev_l.append(np.column_stack([t, j, np.full(len(t), k)])); print(f"{TYPES[k]:32s} {len(t):7d}")
    A = np.concatenate(ev_l); A = A[np.lexsort((A[:, 1], A[:, 0]))]; t, j, k = A.T; d = np.sign(k)
    X = pd.DataFrame({n: f[t, j] for n, f in F.items()}); 
    for n, m in mk.items(): X[n] = np.asarray(m, np.float32)[t]
    X["type"] = k; stop = np.where(d > 0, L[t, j], H[t, j]); X["stopd"] = np.abs(C[t, j] - stop) / C[t, j] / ADR[t, j]
    return dict(P=P, E9=E9, E21=E21, E50=E50, ADR=ADR, DV=DV, t=t, j=j, k=k, d=d, stop=stop.astype(np.float64), X=X, mk=mk, liq=liq, RS=RS, dates=pd.DatetimeIndex(P["dates"]), cols=cols)

if __name__ == "__main__":
    S = compute(); pickle.dump(S, open(DATA / "setups.pkl", "wb"), protocol=5); print("events", len(S["t"]), S["dates"][0], S["dates"][-1])
    lq = S["liq"].sum(1); print("liquid names by year", {y: int(lq[S["dates"].year == y].mean()) for y in range(2016, 2027)})
