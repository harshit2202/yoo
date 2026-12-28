"""Builds per-symbol datasets. Raw data is not in the repo (see README for sources); BT_DATA points at it."""
import os, glob, json, numpy as np, pandas as pd
B=os.environ.get('BT_DATA','./data'); START,END=pd.Timestamp('2022-12-28'),pd.Timestamp('2026-12-24')
SYMS=['SPY','QQQ','NVDA','TSLA','AAPL','AMZN','META','MSFT','GOOGL','AMD']
_pm=None
def pm_table():
    """Exact premarket high/low for 2026-04-01..09-30: 190-minute bars whose edges fall on 09:30."""
    global _pm
    if _pm is None:
        r=[]
        for f in glob.glob(os.environ['BT_PM']+'/*.txt'):
            try: x=json.load(open(f))['result']
            except Exception: continue
            if x.get('interval')!='190min': continue
            for b in x['bars']: r.append((x['ticker'],b['session'],pd.Timestamp(b['time']).tz_convert('America/New_York').strftime('%H:%M'),b['high'],b['low']))
        z=pd.DataFrame(r,columns=['sym','day','tod','h','l']).drop_duplicates(['sym','day','tod']); z=z[z.tod<'09:30']; z['day']=pd.to_datetime(z.day)
        _pm=z.groupby(['sym','day']).agg(h=('h','max'),l=('l','min'),n=('h','size'))
    return _pm
def pivots(dy,k=5):
    h,l=dy.high.to_numpy(),dy.low.to_numpy(); out=[]
    for i in range(k,len(dy)-k):
        if h[i]==h[i-k:i+k+1].max(): out.append((i,h[i]))
        if l[i]==l[i-k:i+k+1].min(): out.append((i,l[i]))
    return out
def load(sym,src='mix',look=120,k=5,start=START,end=END):
    R=lambda x:pd.read_parquet(f'{B}/store/{sym}_{x}.parquet'); hf,ix,y5,dy=R('hf'),R('iex'),R('y5'),R('d')
    if src=='mix': m=pd.concat([hf[:'2026-03-31'],ix['2026-04-01':'2026-09-30'],y5['2026-10-01':'2026-12-24']])
    elif src=='hf': m=hf
    elif src=='iex': m=ix
    m=m.between_time('04:00','19:59'); m=m[~m.index.duplicated()].sort_index()
    m=m[(m.index.minute%5==0)|(m.index<'2026-10-01')]
    f=m.groupby(m.index.floor('5min')).agg(o=('open','first'),h=('high','max'),l=('low','min'),c=('close','last'))
    mi=lambda ix_: (ix_.to_numpy().astype('datetime64[m]').astype(np.int64))
    M1=dict(t=mi(m.index),o=m.open.to_numpy(),h=m.high.to_numpy(),l=m.low.to_numpy(),c=m.close.to_numpy())
    M5=dict(t=mi(f.index),tod=(f.index.hour*60+f.index.minute).to_numpy().astype(np.int64),**{x:f[x].to_numpy() for x in 'ohlc'})
    pc=dy.close.shift(); tr=np.maximum(dy.high,pc)-np.minimum(dy.low,pc); adr=tr.rolling(14).mean().shift().to_numpy(); piv=pivots(dy,k); pos={d:i for i,d in enumerate(dy.index)}
    fd=f.index.normalize(); days,dates,ex,pcl=[],[],[],[]; pt=pm_table()
    dv=mi(fd); starts=np.flatnonzero(np.r_[True,dv[1:]!=dv[:-1]]); ends=np.r_[starts[1:],len(dv)]
    for s,e in zip(starts,ends):
        d=fd[s]
        if d<start or d>end or d not in pos: continue
        tod=M5['tod'][s:e]; r=np.flatnonzero((tod>=570)&(tod<960)); 
        if len(r)<30: continue
        i=pos[d]; pd_h,pd_l=dy.high.iloc[i-1],dy.low.iloc[i-1]; lv=[(pd_h,'PD'),(pd_l,'PD')]
        half=(d.month==11 and d.weekday()==4 and 23<=d.day<=29) or (d.month==12 and d.day==24) or (d.month==7 and d.day==3)
        if src=='mix' and pd.Timestamp('2026-04-01')<=d<=pd.Timestamp('2026-09-30'):
            if (sym,d) in pt.index: x=pt.loc[(sym,d)]; lv+=[(x.h,'PM'),(x.l,'PM')]
        else:
            q=np.flatnonzero(tod<570)
            if len(q)>=6: lv+=[(M5['h'][s:e][q].max(),'PM'),(M5['l'][s:e][q].min(),'PM')]
        lv+=[(x,'DAY') for p,x in reversed(piv) if p+k<=i-1 and p>=i-look]     # pivot confirmed by yesterday's close
        last=780 if half else 960; r=r[tod[r]<last]
        x=np.searchsorted(M1['t'],mi(pd.DatetimeIndex([d]))[0]+last-5)
        days.append((s+r[0],s+r[-1]+1,adr[i],lv)); dates.append(d); pcl.append(dy.close.iloc[i-1]); ex.append(min(x,len(M1['t'])-1))
    rth=(M5['tod']>=570)&(M5['tod']<960)
    def ema_rth(a,b):
        import engine; o=[]
        for n in (a,b): z=pd.Series(np.nan,index=range(len(rth))); z[rth]=engine.ema(M5['c'][rth],n); o.append(z.ffill().bfill().to_numpy())
        return o
    return dict(sym=sym,m1=M1,m5=M5,days=days,dates=dates,exit1=ex,pclose=pcl,ema_rth=ema_rth,daily=dy)
