"""Full study. Usage: python study.py  -> prints tables and writes results/*.csv"""
import numpy as np, pandas as pd, data, engine, sys, pickle, os
from engine import P
from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor
IDX=['SPY','QQQ']; STK=[s for s in data.SYMS if s not in IDX]
RT={**{s:1.0 for s in IDX},**{s:3.0 for s in STK}}        # assumed round-trip cost, bps of price (spread + slippage)
_D={}
def D(s):
    if s not in _D: _D[s]=data.load(s)
    return _D[s]
def net(T):
    T=T.copy(); c=T.sym.map(RT); T['nbps']=T.bps-c; T['nR']=T.nbps/T.risk_bps; return T
def go(a):
    s,p=a; return net(engine.run(D(s),p))
def boot(T,col,n=2000,seed=1):
    g=T.groupby('day')[col].agg(['sum','size']); a,b=g['sum'].to_numpy(),g['size'].to_numpy(); r=np.random.default_rng(seed).integers(0,len(a),(n,len(a))); m=a[r].sum(1)/b[r].sum(1); return np.percentile(m,[2.5,97.5])
def stat(T):
    if len(T)<5: return dict(n=len(T))
    g=T.groupby('day').nbps.sum(); w=T.nbps>0; lo,hi=boot(T,'nR'); q=T.groupby('day').agg(x=('R','sum'),n=('R','size')); r=q.x-T.R.mean()*q.n; se=np.sqrt((r**2).sum())/len(T)
    return dict(n=len(T),win=(T.bps>0).mean()*100,grossR=T.R.mean(),t_gross=T.R.mean()/se,gross_bps=T.bps.mean(),netR=T.nR.mean(),lo=lo,hi=hi,net_bps=T.nbps.mean(),PF=T.nbps[w].sum()/-T.nbps[~w].sum(),avgW=T.R[T.R>0].mean(),avgL=T.R[T.R<=0].mean())
def tab(rows): return pd.DataFrame(rows).set_index('name').round(3)
V={ 'BASELINE':P(),
 'EMA filter off':P(ema_mode=0),'EMA must DISAGREE':P(ema_mode=-1),'EMA on regular hours only':P(ema_rth=True),
 'no retest: enter on break':P(entry=2),'stop-order entry at retest high/low':P(entry=1),
 'count premarket gaps as breaks':P(gap=True),
 'exact touch only':P(tol=0),'loose retest (0.05 ADR)':P(tol=.05),'retest within 30 min':P(wait=6),'retest any time':P(wait=78),
 'wider stop (0.05 ADR)':P(buf=.05),'wide stop (0.10 ADR)':P(buf=.10),
 'target 1R':P(tgt=1,rr=1),'target 2R':P(tgt=1,rr=2),'target 3R':P(tgt=1,rr=3),'no target, hold to close':P(tgt=2),
 'only if reward >= 1R':P(min_rr=1),'only if reward >= 2R':P(min_rr=2),'2R target when no level left':P(fallback_rr=2),
 'prev-day high/low only':P(lv='PD'),'premarket high/low only':P(lv='PM'),'daily S/R only':P(lv='DAY'),'PD+PM, no daily S/R':P(lv='PD,PM'),
 'longs only (calls)':P(side=1),'shorts only (puts)':P(side=-1),'first trade of day only':P(max_day=1),
 'entries before 11:00':P(t1=660),'entries after 11:00':P(t0=660)}
def fake(a):
    s,seed=a; d=D(s); rng=np.random.default_rng(seed); L=[]
    for (_,_,adr,lv) in d['days']:
        u=rng.uniform(.1,.5,len(lv))*rng.choice([-1,1],len(lv)); L.append([(x+v*adr,f) for (x,f),v in zip(lv,u)])
    T=net(engine.run(d,P(),L)); return s,seed,len(T),T.R.sum(),T.bps.sum()
if __name__=='__main__':
    pd.set_option('display.width',220); pd.set_option('display.max_columns',30)
    for s in data.SYMS: D(s)
    with ProcessPoolExecutor(4) as ex:
        keys=[(v,s) for v in V for s in data.SYMS]; out=list(ex.map(go,[(s,V[v]) for v,s in keys],chunksize=4)); A={k:t for k,t in zip(keys,out)}
        pickle.dump(A,open(os.environ['BT_DATA']+'/all.pkl','wb'))
        base={s:A[('BASELINE',s)] for s in data.SYMS}; I=pd.concat([base[s] for s in IDX]); K=pd.concat([base[s] for s in STK])
        print('\n== A. baseline by symbol'); r=tab([dict(name=s,**stat(base[s])) for s in data.SYMS]+[dict(name='SPY+QQQ',**stat(I)),dict(name='8 stocks',**stat(K))]); print(r); r.to_csv('results/baseline_by_symbol.csv')
        print('\n== B. by 12-month block, side, level, exit')
        rows=[]
        for nm,T in (('IDX',I),('STK',K)):
            y=((T.day-pd.Timestamp('2022-12-28')).dt.days//365.25).astype(int)
            rows+=[dict(name=f'{nm} year {i+1}',**stat(T[y==i])) for i in range(4)]+[dict(name=f'{nm} '+('long' if g>0 else 'short'),**stat(T[T.side==g])) for g in (1,-1)]+[dict(name=f'{nm} level {f}',**stat(T[T.fam==f])) for f in ('PD','PM','DAY')]
        r=tab(rows); print(r); r.to_csv('results/baseline_splits.csv')
        print('\n== C. variants')
        for nm,S in (('SPY+QQQ',IDX),('8 stocks',STK)):
            r=tab([dict(name=v,**stat(pd.concat([A[(v,s)] for s in S]))) for v in V]); print(nm); print(r); r.to_csv(f"results/variants_{'index' if S is IDX else 'stocks'}.csv")
        print('\n== D. placebo: key levels moved by a random 0.1-0.5 ADR')
        f=pd.DataFrame(list(ex.map(fake,[(s,k) for k in range(200) for s in data.SYMS],chunksize=20)),columns=['sym','seed','n','R','bps'])
        for nm,S,T in (('SPY+QQQ',IDX,I),('8 stocks',STK,K)):
            g=f[f.sym.isin(S)].groupby('seed')[['n','R','bps']].sum(); r=g.R/g.n; b=g.bps/g.n
            print(nm,'real R %.4f vs fake mean %.4f sd %.4f | share of fakes >= real %.1f%% | bps real %.3f fake %.3f, share >= real %.1f%%'%(T.R.mean(),r.mean(),r.std(),(r>=T.R.mean()).mean()*100,T.bps.mean(),b.mean(),(b>=T.bps.mean()).mean()*100)); g.assign(meanR=r).to_csv(f"results/placebo_{'index' if S is IDX else 'stocks'}.csv")
    I.sort_values('t_in')[['sym','t_in','t_out','side','fam','level','entry','stop','target','exit','why','R','nR','bps','nbps']].round(4).to_csv('results/trades_SPY_QQQ.csv',index=False)
