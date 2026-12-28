"""8/21 EMA break-and-retest engine.

Signals use completed 5-minute bars; fills are simulated on 1-minute bars (5-minute bars after 2026-10-01).
Baseline rules, written down before the first run:
  levels   previous-day high/low, premarket (04:00-09:29 ET) high/low, daily swing pivots
           (5 days either side, last 120 days). Levels closer than 0.05 ADR are merged.
  break    a regular-hours 5m bar closes across a level that the previous 5m close had not crossed.
  retest   within 24 bars a later bar comes back within 0.02 ADR of the level and still closes on the
           right side. A close back through the level cancels the setup.
  entry    within 6 bars, a 5m close beyond the retest bar's extreme, with EMA8/EMA21 agreeing
           -> buy/sell at the next bar's open. No entries from bars that end after 15:30.
  stop     retest extreme -/+ 0.01 ADR.  target: next key level. No level left -> hold to the close.
  exit     stop, target or 15:55. If one bar holds both stop and target, the stop is assumed first.
  one open position per symbol. ADR = 14-day average daily true range known the evening before.
"""
import numpy as np, pandas as pd
from numba import njit
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class P:
    fast: int = 8; slow: int = 21; ema_rth: bool = False
    ema_mode: int = 1          # 1 = filter with EMA, 0 = ignore EMA, -1 = require the opposite
    lv: str = 'PD,PM,DAY'      # level families
    tol: float = .02; buf: float = .01; merge: float = .05
    wait: int = 24; conf: int = 6
    entry: int = 0             # 0 = close confirmation, 1 = stop order at the retest bar's extreme, 2 = no retest (enter on break)
    tgt: int = 0               # 0 = next key level, 1 = fixed R multiple, 2 = none (hold to close)
    rr: float = 2.0; min_rr: float = 0.0
    fallback_rr: float = 0.0   # >0: use this multiple of R when no level is left
    t0: int = 570; t1: int = 930   # signal bar must END inside (t0, t1], minutes after midnight ET
    side: int = 0              # 1 long only, -1 short only
    max_day: int = 99
    gap: bool = False          # also treat levels gapped through before 09:30 as broken (vs. yesterday's close)

def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()

@njit(cache=True)
def _put(out,k,a,b,c,d,e,f):
    out[k,0]=a; out[k,1]=b; out[k,2]=c; out[k,3]=d; out[k,4]=e; out[k,5]=f
    return k+1

@njit(cache=True)
def _signals(o,h,l,c,tod,e1,e2,s,e,L,tol,buf,wait,conf,entry,mode,t0,t1,sgn,out,k,day,pc):
    # long logic; shorts are run on negated prices (sgn=-1)
    n=len(L); st=np.zeros(n,np.int64); bi=np.zeros(n,np.int64); ri=np.zeros(n,np.int64); ex=np.zeros(n); tr=np.zeros(n)
    if pc==pc:
        for j in range(n):
            if c[s-1]>L[j] and pc*sgn<=L[j]: st[j]=1; bi[j]=s-1
    for i in range(s,e):
        if i==0: continue
        up=(e1[i]-e2[i])*sgn; okema = mode==0 or (mode==1 and up>0) or (mode==-1 and up<0)
        oktime = tod[i]+5>t0 and tod[i]+5<=t1
        for j in range(n):
            if st[j]==0:
                if c[i]>L[j] and c[i-1]<=L[j]:
                    if entry==2:
                        if okema and oktime:
                            k=_put(out,k,day,i,sgn,j,l[i]-buf,0.0)
                    else: st[j]=1; bi[j]=i
                continue
            if c[i]<L[j]: st[j]=0; continue
            if st[j]==1:
                if l[i]<=L[j]+tol: st[j]=2; ri[j]=i; ex[j]=l[i]; tr[j]=h[i]
                elif i-bi[j]>=wait: st[j]=0
                if st[j]==2 and entry==1 and okema and oktime:
                    k=_put(out,k,day,i,sgn,j,l[i]-buf,tr[j]); st[j]=0
                continue
            if l[i]<ex[j]: ex[j]=l[i]
            if c[i]>tr[j] and okema:
                if oktime: k=_put(out,k,day,i,sgn,j,ex[j]-buf,0.0)
                st[j]=0
            else:
                if l[i]<=L[j]+tol: tr[j]=h[i]
                if i-ri[j]>=conf: st[j]=0
    return k

@njit(cache=True)
def _sim(o,h,l,c,a,b,sgn,stop,tgt,trig,trig_end):
    # walk 1m bars a..b (b = forced-exit bar, at its open). prices already multiplied by sgn
    i=a; ent=o[a]
    if trig!=0.0:                       # resting stop order, valid until trig_end
        while i<trig_end and h[i]<trig:
            if l[i]<=stop: return -1,0.,0.,0
            i+=1
        if i>=trig_end: return -1,0.,0.,0
        ent=max(trig,o[i])
        if l[i]<=stop: return i,ent,stop,i   # triggered and stopped inside one bar
        if tgt>0 or tgt<0:
            if h[i]>=tgt and tgt!=np.inf: return i,ent,tgt,i
        i0=i; i+=1
    else: i0=i
    while i<b:
        if l[i]<=stop: return i0,ent,min(stop,o[i]),i
        if h[i]>=tgt: return i0,ent,tgt,i
        i+=1
    return i0,ent,o[b],b

def run(D, p=P(), levels=None):
    """D = dataset from data.load(). levels = optional override {day: [(price, family)]} for placebo tests."""
    m1,m5=D['m1'],D['m5']; e1,e2=(ema(m5['c'],p.fast),ema(m5['c'],p.slow)) if not p.ema_rth else D['ema_rth'](p.fast,p.slow)
    fam=set(p.lv.split(',')); buf=np.zeros((4000,6)); rows=[]
    no,nh,nl,nc=-m5['o'],-m5['l'],-m5['h'],-m5['c']; mo,mh,ml,mc=-m1['o'],-m1['l'],-m1['h'],-m1['c']
    for d,(s,e,adr,lv) in enumerate(D['days']):
        src=lv if levels is None else levels[d]
        L=[]; F=[]
        for px,f in src:                       # priority order: PD, PM, DAY
            if f in fam and all(abs(px-q)>p.merge*adr for q in L): L.append(px); F.append(f)
        if not L: continue
        L=np.array(L); k=0; pc=D['pclose'][d] if p.gap else np.nan; a=(p.tol*adr,p.buf*adr,p.wait,p.conf,p.entry,p.ema_mode,p.t0,p.t1)
        if p.side>=0: k=_signals(m5['o'],m5['h'],m5['l'],m5['c'],m5['tod'],e1,e2,s,e,L,*a,1,buf,k,d,pc)
        if p.side<=0: k=_signals(no,nh,nl,nc,m5['tod'],e1,e2,s,e,-L,*a,-1,buf,k,d,pc)
        if k==0: continue
        S=sorted(map(tuple,buf[:k]),key=lambda r:(r[1],-r[2]*L[int(r[3])]))   # by time, then nearest level first
        free=-1; cnt=0; b=D['exit1'][d]
        for (_,i,sg,j,stop,trig) in S:
            i=int(i); sg=int(sg); j=int(j); t=m5['t'][i]+5; a1=np.searchsorted(m1['t'],t)
            if a1>=b or a1<=free or m1['t'][a1]>=t+5 or cnt>=p.max_day: continue
            q=(m1['o'],m1['h'],m1['l'],m1['c']) if sg>0 else (mo,mh,ml,mc)
            ref=trig if trig!=0 else q[0][a1]; risk=ref-stop
            if risk<=0: continue
            nx=[x for x in sg*L if x>ref+p.tol*adr]; tg=min(nx) if nx else np.inf
            if p.tgt==1: tg=ref+p.rr*risk
            elif p.tgt==2: tg=np.inf
            elif tg==np.inf and p.fallback_rr>0: tg=ref+p.fallback_rr*risk
            if tg!=np.inf and (tg-ref)/risk<p.min_rr: continue
            te=np.searchsorted(m1['t'],t+5*p.conf); i0,en,xp,i1=_sim(*q,a1,b,sg,stop,tg,trig,min(te,b))
            if i0<0: continue
            free=i1; cnt+=1
            rows.append((d,m1['t'][i0],m1['t'][i1],sg,F[j],L[j],en*sg,stop*sg,tg*sg if np.isfinite(tg) else np.nan,xp*sg,(xp-en),en-stop,adr,i))
    T=pd.DataFrame(rows,columns='d t_in t_out side fam level entry stop target exit pnl risk adr sig'.split())
    if len(T):
        T['bps']=T.pnl/T.entry*1e4; T['R']=T.pnl/T.risk; T['risk_bps']=T.risk/T.entry*1e4
        T['day']=np.array(D['dates'])[T.d]; T['t_in']=pd.to_datetime(T.t_in*60,unit='s'); T['t_out']=pd.to_datetime(T.t_out*60,unit='s'); T['sym']=D['sym']
        T['why']=np.where(np.isclose(T.exit,T.target),'target',np.where(T.pnl<=-T.risk*.999,'stop','time'))
    return T
