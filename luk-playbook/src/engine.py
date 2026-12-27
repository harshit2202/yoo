"""Portfolio simulator on daily bars. One pass, no look-ahead.

Day order: (1) gap/stop/target checks on open positions using bar t, stop assumed to fill
BEFORE the target if both are inside the bar; (2) rule exits at close t; (3) new entries at
close t (or open t+1 when entry_next_open). Slippage on every fill, margin interest on
borrowed cash, borrow fee on shorts."""
import numpy as np, numba as nb

PARAMS = ("risk", "posmax", "grossmax", "maxpos", "maxnew", "trail", "be_r", "part_r", "part_frac", "ext_adr", "ext_frac",
          "tstop", "tgt_r", "min_stop_adr", "max_stop_adr", "slip0", "slip_adr", "margin", "borrow", "liqfrac",
          "eqfilt", "next_open", "short_trail", "start_eq", "stop_buf", "growth_damp")
DEF = dict(risk=.005, posmax=.25, grossmax=2.0, maxpos=12, maxnew=5, trail=21, be_r=0, part_r=0, part_frac=.33, ext_adr=0, ext_frac=.5,
           tstop=0, tgt_r=0, min_stop_adr=.25, max_stop_adr=1.5, slip0=.0005, slip_adr=.02, margin=.07, borrow=.05, liqfrac=.01,
           eqfilt=0, next_open=0, short_trail=9, start_eq=1e5, stop_buf=.0, growth_damp=0)

def pvec(**kw):
    d = dict(DEF); 
    for k in kw: assert k in d, k
    d.update(kw); return np.array([float(d[k]) for k in PARAMS])

@nb.njit
def rec(tr, n, a, b, c, d, e, f, g):
    tr[n, 0] = a; tr[n, 1] = b; tr[n, 2] = c; tr[n, 3] = d; tr[n, 4] = e; tr[n, 5] = f; tr[n, 6] = g

@nb.njit(cache=True)
def simulate(O, H, L, C, E9, E21, E50, ADR, DV, ev_t, ev_j, ev_dir, ev_stop, ev_ok, t0, t1, p, ev_px, ev_out):
    intra = len(ev_px) > 0                      # intraday entries: fill at ev_px[k] on day t, entries precede exits of day t
    (risk, posmax, grossmax, maxpos, maxnew, trail, be_r, part_r, part_frac, ext_adr, ext_frac, tstop, tgt_r, mnst, mxst, slip0,
     slip_adr, margin, borrow, liqfrac, eqfilt, next_open, short_trail, start_eq, stop_buf, damp) = p
    M = int(maxpos)
    pj = np.full(M, -1); pd_ = np.zeros(M); sh = np.zeros(M); en = np.zeros(M); st = np.zeros(M); r0 = np.zeros(M)
    age = np.zeros(M); done1 = np.zeros(M); done2 = np.zeros(M); last = np.zeros(M); pnl = np.zeros(M); risk0 = np.zeros(M); pe = np.zeros(M, np.int64)
    cash = start_eq; nT = t1 - t0
    eq = np.zeros(nT); gross_ = np.zeros(nT); npos_ = np.zeros(nT); ent = np.full(M, -1)
    tr = np.zeros((len(ev_t), 7)); ntr = 0
    e = 0
    while e < len(ev_t) and ev_t[e] < t0: e += 1
    eqma = start_eq; Eprev = start_eq; pend = np.zeros(64, np.int64); npend = 0
    for t in range(t0, t1):
        # ---------- pending next-open entries are filled first
        for ph in range(2):
            phase = 1 - ph if intra else ph
            if phase == 0:                      # manage existing positions through bar t
                for i in range(M):
                    j = pj[i]
                    if j < 0 or ent[i] == t: continue
                    o = O[t, j]
                    if o != o:                  # no bar (halt/delist): force out at last price less 30% if gone for good
                        gone = True
                        for q in range(t, min(t + 15, len(C))):
                            if C[q, j] == C[q, j]: gone = False; break
                        if gone:
                            px = last[i] * (1 - .3 * pd_[i]); cash += sh[i] * px; pnl[i] += sh[i] * (px - en[i])
                            rec(tr, ntr, pe[i], t, pd_[i], pnl[i] / risk0[i], pnl[i], age[i], j); ntr += 1; pj[i] = -1
                        continue
                    age[i] += 1; d = pd_[i]; a = ADR[t - 1, j]; s = slip0 + slip_adr * a
                    hi = H[t, j]; lo = L[t, j]; c = C[t, j]; ex = 0.0
                    if d * (o - st[i]) <= 0: ex = o * (1 - d * s)
                    elif (lo <= st[i] if d > 0 else hi >= st[i]): ex = st[i] * (1 - d * s)
                    if ex > 0:
                        cash += sh[i] * ex; pnl[i] += sh[i] * (ex - en[i])
                        rec(tr, ntr, pe[i], t, d, pnl[i] / risk0[i], pnl[i], age[i], j); ntr += 1; pj[i] = -1; continue
                    if part_r > 0 and done1[i] == 0:
                        tg = en[i] + d * part_r * r0[i]
                        if (hi >= tg if d > 0 else lo <= tg):
                            px = (max(o, tg) if d > 0 else min(o, tg)) * (1 - d * s); q = sh[i] * part_frac
                            cash += q * px; pnl[i] += q * (px - en[i]); sh[i] -= q; done1[i] = 1
                    if tgt_r > 0:
                        tg = en[i] + d * tgt_r * r0[i]
                        if (hi >= tg if d > 0 else lo <= tg): ex = (max(o, tg) if d > 0 else min(o, tg)) * (1 - d * s)
                    if ex == 0:
                        e9 = E9[t, j]; tl = trail if d > 0 else short_trail
                        lv = e9 if tl == 9 else (E21[t, j] if tl == 21 else (E50[t, j] if tl == 50 else 0.0))
                        if lv > 0 and d * (c - lv) < 0: ex = c * (1 - d * s)
                        elif tstop > 0 and age[i] >= tstop: ex = c * (1 - d * s)
                        elif ext_adr > 0 and done2[i] == 0 and d * (c / e9 - 1) > ext_adr * a:   # sell into strength
                            if ext_frac >= .999: ex = c * (1 - d * s)
                            else:
                                px = c * (1 - d * s); q = sh[i] * ext_frac; cash += q * px; pnl[i] += q * (px - en[i]); sh[i] -= q; done2[i] = 1
                    if ex > 0:
                        cash += sh[i] * ex; pnl[i] += sh[i] * (ex - en[i])
                        rec(tr, ntr, pe[i], t, d, pnl[i] / risk0[i], pnl[i], age[i], j); ntr += 1; pj[i] = -1; continue
                    if be_r > 0 and d * (c - en[i]) > be_r * r0[i] and d * (en[i] - st[i]) > 0: st[i] = en[i]
                    last[i] = c
            else:                               # entries
                E = cash; g = 0.0; n = 0
                for i in range(M):
                    if pj[i] >= 0: E += sh[i] * last[i]; g += abs(sh[i]) * last[i]; n += 1
                if E <= 0: 
                    eq[t - t0:] = 0; return eq, gross_, npos_, tr[:ntr]
                eqma += (E - eqma) * 2 / 22.
                rk = risk
                if eqfilt > 0 and E < eqma: rk = risk * (1 - eqfilt)
                base = E if damp == 0 else start_eq * (E / start_eq) ** (1 - damp)
                nn = 0
                src = t if next_open == 0 else t - 1
                while e < len(ev_t) and ev_t[e] < src: e += 1
                k = e
                while k < len(ev_t) and ev_t[k] == src:
                    if ev_ok[k] and nn < maxnew and n < M:
                        j = ev_j[k]; d = ev_dir[k]
                        held = False; fr = -1
                        for i in range(M):
                            if pj[i] == j: held = True
                            if pj[i] < 0 and fr < 0: fr = i
                        px = C[t, j] if next_open == 0 else O[t, j]
                        if intra: px = ev_px[k]
                        ref = t - 1 if intra else src
                        if not held and px == px:
                            a = ADR[ref, j]; s = slip0 + slip_adr * a; fill = px * (1 + d * s)
                            stp = ev_stop[k] * (1 - d * stop_buf * a); dist = d * (fill - stp) / fill
                            if dist < mnst * a: dist = mnst * a; stp = fill * (1 - d * dist)
                            if dist > 0 and dist <= mxst * a:
                                no = min(rk * base / dist, posmax * base, liqfrac * DV[ref, j], grossmax * E - g)
                                if no > .02 * E:
                                    pj[fr] = j; pd_[fr] = d; sh[fr] = d * no / fill; en[fr] = fill; st[fr] = stp; r0[fr] = dist * fill
                                    age[fr] = 0; done1[fr] = 0; done2[fr] = 0; last[fr] = C[t, j]; pnl[fr] = 0; risk0[fr] = no * dist; pe[fr] = k
                                    cash -= sh[fr] * fill; g += no; n += 1; nn += 1; ent[fr] = t
                                    if intra and ev_out[k]:
                                        x = stp * (1 - d * s); cash += sh[fr] * x; pnl[fr] = sh[fr] * (x - fill)
                                        rec(tr, ntr, k, t, d, pnl[fr] / risk0[fr], pnl[fr], 0, j); ntr += 1; pj[fr] = -1; n -= 1; g -= no
                                    if next_open == 1:      # same-day stop after an open entry
                                        if (L[t, j] <= stp if d > 0 else H[t, j] >= stp):
                                            x = stp * (1 - d * s); cash += sh[fr] * x; pnl[fr] = sh[fr] * (x - fill)
                                            rec(tr, ntr, k, t, d, pnl[fr] / risk0[fr], pnl[fr], 0, j); ntr += 1; pj[fr] = -1; n -= 1; g -= no
                    k += 1
        E = cash; g = 0.0; sv = 0.0; n = 0
        for i in range(M):
            if pj[i] >= 0:
                v = sh[i] * last[i]; E += v; g += abs(v); n += 1
                if v < 0: sv -= v
        borrowed = max(0.0, (g - sv) - (E))                       # longs above equity are financed
        fee = borrowed * margin / 252 + sv * borrow / 252; cash -= fee; E -= fee
        if E <= 0: return eq, gross_, npos_, tr[:ntr]
        eq[t - t0] = E; gross_[t - t0] = g / E; npos_[t - t0] = n
    for i in range(M):
        if pj[i] >= 0:
            px = last[i]; pnl[i] += sh[i] * (px - en[i]); rec(tr, ntr, pe[i], t1 - 1, pd_[i], pnl[i] / risk0[i], pnl[i], age[i], pj[i]); ntr += 1
    return eq, gross_, npos_, tr[:ntr]
