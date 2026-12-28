"""Merge the sources into one clean minute store; ET-naive timestamps; prices rescaled to today's split basis via Yahoo daily."""
import pandas as pd,numpy as np,json,sys,glob,os
B=sys.argv[1]; T=['SPY','QQQ','IWM','NVDA','TSLA','AAPL','AMZN','META','MSFT','GOOGL','AMD','NFLX','AVGO','PLTR','COIN','MSTR','DIA']
os.makedirs(B+'/store',exist_ok=True)
def yj(f):
    r=json.load(open(f))['chart']['result'][0]; q=r['indicators']['quote'][0]
    return pd.DataFrame(q,index=pd.to_datetime(r['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None))[['open','high','low','close','volume']].dropna()
hf=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(B+'/hf/*.parquet'))]); hf['t']=hf.timestamp.dt.tz_convert('America/New_York').dt.tz_localize(None)
ix=pd.concat([pd.read_parquet(f,columns=['symbol','timestamp','open','high','low','close','volume']) for f in (B+'/ext/s0.parquet',B+'/ext/s1.parquet')]); ix=ix[ix.symbol.isin(T)]; ix['t']=ix.timestamp.dt.tz_convert('America/New_York').dt.tz_localize(None)
for t in T:
    dy=yj(f'{B}/yahoo/{t}_1d.json'); dy.index=dy.index.normalize(); dy=dy[~dy.index.duplicated()]
    a=hf[hf.ticker==t].set_index('t')[['open','high','low','close','volume']].sort_index(); a=a[~a.index.duplicated()]
    b=ix[ix.symbol==t].set_index('t')[['open','high','low','close','volume']].sort_index(); b=b[~b.index.duplicated()]
    def rescale(x,nm):
        r=x.between_time('09:30','15:59'); c=r.groupby(r.index.normalize()).close.last(); k=(dy.close.reindex(c.index)/c)
        # snap to split ratios
        rr=k.copy(); s=np.where(k>1,k,1/k); snap=np.round(s*2)/2; f=np.where(np.abs(s-snap)/snap<0.02,snap,np.nan); f=np.where(k>1,f,1/f); rr=pd.Series(f,index=k.index).ffill().bfill()
        bad=k[(np.abs(k/rr-1)>0.004)]
        m=x.index.normalize().map(rr); x=x.assign(**{c_:x[c_]*m for c_ in ('open','high','low','close')}); return x[pd.notna(m)],sorted(set(np.round(rr,4))),len(bad),len(c)
    a,ra,ba,na=rescale(a,'hf'); 
    msg=[t,'hf',ra,'offdays',ba,'/',na,a.index.min().date(),a.index.max().date()]
    if len(b): b,rb,bb,nb=rescale(b,'iex'); msg+=['| iex',rb,bb,'/',nb]
    a.to_parquet(f'{B}/store/{t}_hf.parquet'); b.to_parquet(f'{B}/store/{t}_iex.parquet'); yj(f'{B}/yahoo/{t}_5m.json').to_parquet(f'{B}/store/{t}_y5.parquet'); yj(f'{B}/yahoo/{t}_1h.json').to_parquet(f'{B}/store/{t}_y1h.parquet'); dy.to_parquet(f'{B}/store/{t}_d.parquet')
    print(*msg,flush=True)
