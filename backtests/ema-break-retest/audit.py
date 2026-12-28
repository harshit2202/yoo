"""Engine audits: (1) independent re-implementation, (2) look-ahead, (3) random-walk null, (4) second data feed."""
import sys, copy, numpy as np, pandas as pd, data, engine
from engine import P
def naive(D,p=P()):
    """Plain-Python rewrite from the written rules; shares no code with engine.py except EMA."""
    m5,m1=D['m5'],D['m1']; e1,e2=engine.ema(m5['c'],8),engine.ema(m5['c'],21); out=[]
    for d,(s,e,adr,lv) in enumerate(D['days']):
        L=[]
        for px,_ in lv:
            if not [q for q in L if abs(px-q)<=.05*adr]: L.append(px)
        sig=[]
        for up in (True,False):
            g=1 if up else -1
            beyond=lambda x,y:(x>y) if up else (x<y)
            for lev in L:
                i=s
                while i<e:
                    if not(beyond(m5['c'][i],lev) and not beyond(m5['c'][i-1],lev)): i+=1; continue
                    # broken at i: look for the retest
                    j=i+1; state='wait'
                    while j<e:
                        ext=m5['l'][j] if up else m5['h'][j]; oth=m5['h'][j] if up else m5['l'][j]; cl=m5['c'][j]
                        if (cl<lev if up else cl>lev): break
                        touch=(ext<=lev+.02*adr) if up else (ext>=lev-.02*adr)
                        if state=='wait':
                            if touch: state='ret'; rj=j; best=ext; trg=oth
                            elif j-i>=24: break
                        else:
                            best=min(best,ext) if up else max(best,ext)
                            if beyond(cl,trg) and g*(e1[j]-e2[j])>0:
                                if 570<m5['tod'][j]+5<=930: sig.append((j,abs(m5['c'][j]-lev),g,lev,best-g*.01*adr))
                                break
                            if touch: trg=oth
                            if j-rj>=6: break
                        j+=1
                    i=j+1
        sig.sort(); busy=-1; end=D['exit1'][d]
        for j,_,g,lev,stop in sig:
            t=m5['t'][j]+5; a=int(np.searchsorted(m1['t'],t))
            if a>=end or a<=busy or m1['t'][a]>=t+5: continue
            en=m1['o'][a]; risk=g*(en-stop)
            if risk<=0: continue
            nx=[x for x in L if g*(x-en)>.02*adr]; tg=min(nx,key=lambda x:g*x) if nx else None
            for b in range(a,end+1):
                if b==end: xp=m1['o'][b]; break
                if g*((m1['l'] if g>0 else m1['h'])[b]-stop)<=0: xp=stop if g*(m1['o'][b]-stop)>0 else m1['o'][b]; break
                if tg is not None and g*((m1['h'] if g>0 else m1['l'])[b]-tg)>=0: xp=tg; break
            busy=b; out.append((d,j,g,lev,en,stop,xp))
    return pd.DataFrame(out,columns='d sig side level entry stop exit'.split())
D=data.load('SPY'); T=engine.run(D); N=naive(D)
k=['d','sig','side']; J=T.merge(N,on=k,how='outer',suffixes=('','_n'),indicator=True)
print('1. re-implementation: engine',len(T),'naive',len(N),J._merge.value_counts().to_dict(),'max exit diff',np.nanmax(abs(J.exit-J.exit_n)),'max stop diff',np.nanmax(abs(J.stop-J.stop_n)))
if (J._merge!='both').any(): print(J[J._merge!='both'].head(8)[['d','sig','side','level','entry','level_n','entry_n','_merge']].to_string())
rng=np.random.default_rng(0); bad=0; n=0
for _ in range(40):
    X=copy.deepcopy({x:D[x] for x in ('m1','m5')}); E={**D,**X}; di=rng.integers(20,len(D['days'])); s,e=D['days'][di][:2]; cut=rng.integers(s+10,e-2); tc=D['m5']['t'][cut]+5
    for q,kk in (('m5','ohlc'),('m1','ohlc')):
        w=E[q]['t']>=tc; f=np.exp(np.cumsum(rng.normal(0,.003,w.sum())))
        for z in kk: E[q][z]=E[q][z].copy(); E[q][z][w]*=f
    A=engine.run({**D,'days':D['days'][:di+1]}); B=engine.run({**E,'days':D['days'][:di+1]})
    ka=A[(A.sig<cut)][['sig','side','entry','stop','target']]; kb=B[(B.sig<cut)][['sig','side','entry','stop','target']]; n+=len(ka[ka.sig>=s])
    bad+=not np.allclose(ka.fillna(0).to_numpy(float),kb.fillna(0).to_numpy(float)) if len(ka)==len(kb) else 1
print('2. look-ahead: scrambling the future changed past entries in',bad,'of 40 trials (',n,'same-day entries checked )')
res=[]
for sd in range(12):
    rng=np.random.default_rng(sd); m1=D['m1']; c=np.log(m1['c']); o,h,l=[np.log(m1[x]) for x in 'ohl']; pc=np.r_[o[0],c[:-1]]; g=rng.choice([-1,1],len(c))
    c2=np.cumsum(g*(c-pc))+pc[0]; p2=np.r_[pc[0],c2[:-1]]; o2=p2+g*(o-pc); a=p2+g*(h-pc); b=p2+g*(l-pc)
    M={'t':m1['t'],'o':np.exp(o2),'h':np.exp(np.maximum(a,b)),'l':np.exp(np.minimum(a,b)),'c':np.exp(c2)}
    ix=pd.to_datetime(m1['t']*60,unit='s'); f=pd.DataFrame(M,index=ix); gb=f.groupby(ix.floor('5min')); f5=gb.agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'))
    F={**D,'m1':M,'m5':{**D['m5'],**{x:f5[x].to_numpy() for x in 'ohlc'}}}; days=[]; ph=pl=None
    for (s,e,adr,lv) in D['days']:
        hi,lo=F['m5']['h'][s:e].max(),F['m5']['l'][s:e].min(); q=slice(max(0,s-66),s); w=F['m5']['tod'][q]<570
        L=[] if ph is None else [(ph,'PD'),(pl,'PD')]
        if w.any(): L+=[(F['m5']['h'][q][w].max(),'PM'),(F['m5']['l'][q][w].min(),'PM')]
        days.append((s,e,adr*F['m5']['c'][s]/D['m5']['c'][s],L)); ph,pl=hi,lo
    F['days']=days; res.append(engine.run(F).R.mean())
print('3. random-walk null (random-sign SPY minutes, 12 runs): mean R per trade %.4f, sd between runs %.4f'%(np.mean(res),np.std(res)))
H=data.load('SPY','hf',start=pd.Timestamp('2025-04-02'),end=pd.Timestamp('2026-03-31')); I=data.load('SPY','iex',start=pd.Timestamp('2025-04-02'),end=pd.Timestamp('2026-03-31'))
hl={d:x for d,x in zip(H['dates'],H['days'])}; I['days']=[(s,e,a,hl[d][3] if d in hl else lv) for (s,e,a,lv),d in zip(I['days'],I['dates'])]
A,B=engine.run(H),engine.run(I); m=A.merge(B,on=['t_in','side'],suffixes=('','_i')); print('4. second feed, Apr25-Mar26: full feed',len(A),'trades, R %.3f | IEX-style feed'%A.R.mean(),len(B),'trades, R %.3f | same entry time & side'%B.R.mean(),len(m),'(R %.3f vs %.3f)'%(m.R.mean(),m.R_i.mean()))
