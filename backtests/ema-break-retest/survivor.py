"""Stress test of the one parameter corner that survived out-of-sample: daily S/R only, entries before 11:00, hold to close."""
import numpy as np, pandas as pd, data, engine
from engine import P
from study import go, stat, tab, D, IDX, STK, net
from concurrent.futures import ProcessPoolExecutor
C=P(lv='DAY',tgt=2,t1=660,tol=.05,buf=.05)
def fk(a):
    s,seed=a; d=D(s); rng=np.random.default_rng(seed); L=[[(x+v*adr,f) for (x,f),v in zip(lv,rng.uniform(.1,.5,len(lv))*rng.choice([-1,1],len(lv)))] for (_,_,adr,lv) in d['days']]
    T=net(engine.run(d,C,L)); return s,seed,len(T),T.nR.sum(),T.nbps.sum()
if __name__=='__main__':
    pd.set_option('display.width',220); pd.set_option('display.max_columns',30)
    with ProcessPoolExecutor(4) as ex:
        T=dict(zip(data.SYMS,ex.map(go,[(s,C) for s in data.SYMS]))); I=pd.concat([T[s] for s in IDX]); K=pd.concat([T[s] for s in STK]); h=lambda x,a:x[x.day<='2024-12-27'] if a else x[x.day>'2024-12-27']
        r=tab([dict(name=s,**stat(T[s])) for s in data.SYMS]+[dict(name='SPY+QQQ',**stat(I)),dict(name='  tuned half',**stat(h(I,1))),dict(name='  unseen half',**stat(h(I,0))),dict(name='8 stocks (never tuned)',**stat(K)),dict(name='idx long',**stat(I[I.side>0])),dict(name='idx short',**stat(I[I.side<0])),dict(name='stk long',**stat(K[K.side>0])),dict(name='stk short',**stat(K[K.side<0]))]); print(r); r.to_csv('results/survivor.csv')
        f=pd.DataFrame(list(ex.map(fk,[(s,k) for k in range(150) for s in data.SYMS],chunksize=25)),columns='sym seed n R b'.split())
        for nm,S,X in (('SPY+QQQ',IDX,I),('8 stocks',STK,K)):
            g=f[f.sym.isin(S)].groupby('seed')[['n','R','b']].sum(); q=g.R/g.n; print(nm,'real net R %.3f | fake levels mean %.3f sd %.3f, share >= real %.1f%%'%(X.nR.mean(),q.mean(),q.std(),(q>=X.nR.mean()).mean()*100))
        for k in (3,4,6,8,10):
            pass
    y=I.groupby(I.day.dt.year).nR.agg(['size','mean','sum']).round(3); print(y.T.to_string())
    top=I.nR.sort_values(ascending=False); print('index total R %.1f; without the best 10 trades %.1f'%(top.sum(),top[10:].sum()))
