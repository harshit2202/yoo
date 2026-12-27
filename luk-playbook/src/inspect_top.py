import pickle, numpy as np, pandas as pd, search, sim
from panel import DATA
from setups import TYPES
search.init(); np.seterr(all="ignore"); O = pickle.load(open(DATA/"evolve.pkl","rb")); S = search.S
for kind in ("growth","min"):
    P,n = O[kind]
    for r in (0,):
        g,p,d,yr,_ = P[r]; print(f"\n=== {kind} #{r+1}", {k:v for k,v in g.items()}, "\n   ", {k:(round(v,4) if isinstance(v,float) else v) for k,v in p.items()})
        m,sc = search.mask(g); eq,gr,tr = sim.run(S,sc,m,2018,2023,**p); sim.show("as found",eq,tr,gr)
        t = S["t"][tr.ev]; tr["sym"] = S["cols"][tr.j.astype(int)]; tr["in"] = S["dates"][t].date; tr["type"] = [TYPES[k] for k in S["k"][tr.ev]]
        pr = S["dates"][t].year; lg = tr.pnl / eq.shift(1).reindex(S["dates"][t]).fillna(1e5).to_numpy(); tr["pct_acct"] = lg*100
        print(tr.sort_values("pct_acct",ascending=False)[["sym","in","type","R","pct_acct","days"]].head(8).round(1).to_string(index=False))
        top = set(tr.sort_values("pct_acct",ascending=False).ev.head(5)); print("trades",len(tr),"| win rate %.2f"%(tr.R>0).mean(),"| sum of account gains %.0f%%, from the top 5 trades %.0f%%"%(tr.pct_acct.sum(), tr.pct_acct.nlargest(5).sum()))
        k = np.ones(len(m),bool); k[list(top)] = False; sim.show("without its 5 best trades",*[ (lambda e,g_,t_:(e,t_,g_))(*sim.run(S,sc,m&k,2018,2023,**p))][0])
        for nm,kw in (("next-morning entry",dict(next_open=1)),("double slippage",dict(slip0=.001,slip_adr=.04)),("half the risk size",dict(risk=p["risk"]/2))): e,g_,t_ = sim.run(S,sc,m,2018,2023,**{**p,**kw}); sim.show(nm,e,t_,g_)
        rng = np.random.default_rng(1); c=[]
        for q in range(30): e,g_,t_ = sim.run(S,rng.random(len(sc)),m,2018,2023,**p); c.append(sim.stats(e)[0]["cagr"])
        print("same rules, random order when several fire the same day: CAGR median %.0f%%, 10th-90th pct %.0f%% to %.0f%%"%tuple(np.percentile(c,[50,10,90])*100))
