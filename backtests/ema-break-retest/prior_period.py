"""Untouched data: 2019-2022. Runs the baseline and the one lead from tuning with settings frozen. BT_DATA must point at the 2019-2022 store."""
import pandas as pd, numpy as np, data
data.START,data.END=pd.Timestamp('2018-12-28'),pd.Timestamp('2022-12-27')
_l=data.load; data.load=lambda s,**k:_l(s,'hf',start=data.START,end=data.END)
import study; from study import go,stat,tab,IDX,STK; from engine import P; from survivor import C
from concurrent.futures import ProcessPoolExecutor
if __name__=='__main__':
    pd.set_option('display.width',220); pd.set_option('display.max_columns',30); rows=[]
    with ProcessPoolExecutor(4) as ex:
        for nm,p in (('post rules',P()),('lead',C)):
            T=dict(zip(data.SYMS,ex.map(go,[(s,p) for s in data.SYMS])))
            rows+=[dict(name=f'{nm}: {g}',**stat(pd.concat([T[s] for s in S]))) for g,S in (('SPY',['SPY']),('QQQ',['QQQ']),('SPY+QQQ',IDX),('8 stocks',STK))]
            I=pd.concat([T[s] for s in IDX]); print(nm,I.groupby(I.day.dt.year).nR.agg(['size','mean']).round(3).T.to_string())
    r=tab(rows); print(r); r.to_csv('results/prior_period_2019_2022.csv')
