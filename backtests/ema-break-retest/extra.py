"""Out-of-sample tuning, account simulation, sample-size test and a modelled 0DTE option version."""
import numpy as np, pandas as pd, itertools, json, os, sys, engine, data
from math import erf
from engine import P
from study import go, stat, tab, D, IDX, STK, net
from concurrent.futures import ProcessPoolExecutor
SPLIT=pd.Timestamp('2024-12-27')
def grid(): 
    for lv,(tg,rr),t1,tol,buf,em in itertools.product(['PD,PM,DAY','PD','PM','DAY','PD,PM'],[(0,2.),(1,1.),(1,2.),(1,3.),(2,2.)],[660,780,930],[.02,.05],[.01,.05],[1,0]): yield P(lv=lv,tgt=tg,rr=rr,t1=t1,tol=tol,buf=buf,ema_mode=em)
def g1(p):
    T=pd.concat([go((s,p)) for s in IDX]); a,b=T[T.day<=SPLIT],T[T.day>SPLIT]; f=lambda x:(len(x),x.nR.mean(),x.nbps.mean())
    return f(a)+f(b)
def oos():
    G=list(grid())
    with ProcessPoolExecutor(4) as ex: r=pd.DataFrame(list(ex.map(g1,G,chunksize=8)),columns='n_is R_is b_is n_oos R_oos b_oos'.split())
    r=pd.concat([pd.DataFrame([{k:getattr(p,k) for k in ('lv','tgt','rr','t1','tol','buf','ema_mode')} for p in G]),r],axis=1).sort_values('R_is',ascending=False); r.to_csv('results/tuning_index.csv',index=False)
    print(len(r),'configs | profitable in-sample %.0f%% | profitable out-of-sample %.0f%% | rank corr IS/OOS %.2f'%((r.R_is>0).mean()*100,(r.R_oos>0).mean()*100,r.R_is.rank().corr(r.R_oos.rank())))
    print(r.head(10).round(3).to_string(index=False)); print('top10 mean IS %.3f -> OOS %.3f'%(r.R_is[:10].mean(),r.R_oos[:10].mean()))
def account(T,start=100_000,risk=.01,lev=4.):
    eq=start; out=[]
    for x in T.sort_values('t_in').itertuples():
        size=min(eq*risk/x.risk_bps*1e4, eq*lev); pnl=size*x.nbps/1e4; eq+=pnl; out.append((x.day,pnl,size/eq,eq))
    return pd.DataFrame(out,columns='day pnl lev eq'.split())
N=lambda x:.5*(1+erf(x/2**.5))
def bs(S,K,t,v,call):
    if t<=0: return max(0,(S-K) if call else (K-S))
    d=(np.log(S/K)+.5*v*v*t)/(v*t**.5); e=d-v*t**.5
    return S*N(d)-K*N(e) if call else K*N(-e)-S*N(-d)
def options(T,vm,cost):
    r=json.load(open(os.environ['BT_DATA']+'/yahoo/%5EVIX_1d.json'))['chart']['result'][0]; v=pd.Series(r['indicators']['quote'][0]['close'],index=pd.to_datetime(r['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize()).dropna()
    o=[]
    for x in T.itertuples():
        iv=v[:x.day-pd.Timedelta(days=1)].iloc[-1]/100*vm; left=lambda t:(960-t.hour*60-t.minute)/390/252; K=round(x.entry); c=x.side>0
        a=bs(x.entry,K,left(x.t_in),iv,c); b=bs(x.exit,K,left(x.t_out),iv,c); o.append((b-a-cost)/a if a>.05 else np.nan)
    return pd.Series(o).dropna()
if __name__=='__main__':
    B={s:go((s,P())) for s in data.SYMS}; I=pd.concat([B[s] for s in IDX]).sort_values('t_in'); K=pd.concat([B[s] for s in STK])
    print('== gap variant'); print(tab([dict(name=n,**stat(pd.concat([go((s,P(gap=True))) for s in S]))) for n,S in (('SPY+QQQ',IDX),('8 stocks',STK))]))
    from study import boot
    print('gross R 95%% CI idx %s stocks %s'%(boot(I,'R').round(3),boot(K,'R').round(3)))
    if '--fast' not in sys.argv: print('\n== E. tune on first 2y, test on last 2y (SPY+QQQ)'); oos()
    print('\n== F. $100k account, 1% risk per trade, max 4x intraday leverage')
    for s in ('SPY','QQQ'):
        for nm,T in (('net',B[s]),('zero cost',B[s].assign(nbps=B[s].bps))):
            A=account(T); d=A.groupby('day')['eq'].last(); m=A.groupby(A.day.dt.to_period('M')).pnl.sum(); print(s,nm,'end $%.0f'%A['eq'].iloc[-1],'maxDD %.1f%%'%((d/d.cummax().clip(lower=1e5)-1).min()*100),'avg lev %.1f'%A.lev.mean(),'green months %d/%d'%((m>0).sum(),len(m)),'best month $%.0f'%m.max(),str(m.idxmax()))
            if nm=='net': d.to_csv(f'results/equity_{s}.csv')
        c=D(s)['daily'].close; c=c[data.START:data.END]; print('  buy & hold %s: $100k -> $%.0f (price only)'%(s,1e5*c.iloc[-1]/c.iloc[0]))
    print('\n== G. does journaling 50-100 trades tell you anything? (all windows of consecutive baseline trades, net)')
    for nm,S in (('SPY',['SPY']),('QQQ',['QQQ'])):
        x=B[S[0]].nR.to_numpy()
        for n in (50,100,500): r=np.convolve(x,np.ones(n),'valid'); print(nm,n,'trades: %.0f%% of windows profitable, best %+.1fR worst %+.1fR'%((r>0).mean()*100,r.max(),r.min()))
    print('\n== H. December 2026 (the month in the screenshot)'); 
    for s in data.SYMS: x=B[s][B[s].day>='2026-12-01']; print(s,len(x),'trades win %.0f%% net %+.1fR'%((x.R>0).mean()*100,x.nR.sum()),end=' | ')
    A=pd.concat(B.values()); m=A.groupby(A.day.dt.to_period('M')).nR.sum(); print('\nall 10 symbols by month, net R: positive %d/%d, best %+.0f (%s), Dec-26 %+.1f'%((m>0).sum(),len(m),m.max(),m.idxmax(),m.iloc[-1])); m.to_csv('results/monthly_netR_all.csv')
    print('\n== I. modelled SPY 0DTE at-the-money options')
    for vm in (.65,.8,1.): 
        for c in (0.,.03): r=options(B['SPY'],vm,c); print('IV=%.2f x VIX, cost $%.2f/sh: mean %+.1f%% of premium per trade, se %.1f, win %.0f%%, n %d'%(vm,c,r.mean()*100,r.std()/len(r)**.5*100,(r>0).mean()*100,len(r)))
