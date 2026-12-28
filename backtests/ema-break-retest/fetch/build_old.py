import pandas as pd,numpy as np,json,sys,glob,requests
B=sys.argv[1]; T=['SPY','QQQ','NVDA','TSLA','AAPL','AMZN','META','MSFT','GOOGL','AMD']
hf=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(B+'/hf/*.parquet'))]); hf['t']=hf.timestamp.dt.tz_convert('America/New_York').dt.tz_localize(None); print(hf.t.min(),hf.t.max())
for t in T:
    r=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=10y&interval=1d',headers={'User-Agent':'Mozilla/5.0'},timeout=30).json()['chart']['result'][0]; q=r['indicators']['quote'][0]
    dy=pd.DataFrame(q,index=pd.to_datetime(r['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize())[['open','high','low','close','volume']].dropna(); dy=dy[~dy.index.duplicated()]
    a=hf[hf.ticker==t].set_index('t')[['open','high','low','close','volume']].sort_index(); a=a[~a.index.duplicated()]
    if t=='META': a=a['2022-06-09':]   # the ticker belonged to an unrelated ETF before this date
    c=a.between_time('09:30','15:59'); c=c.groupby(c.index.normalize()).close.last(); k=(c/dy.close.reindex(c.index)).dropna(); s=np.round(k); f=s.where((np.abs(k-s)/s<.02)&(s>0)).ffill().bfill(); off=(np.abs(k/f-1)>.004).sum()
    m=a.index.normalize().map(f); a=a.assign(**{z:a[z]/m for z in ('open','high','low','close')})[pd.notna(m)]
    a.to_parquet(f'{B}/store/{t}_hf.parquet'); a.iloc[:0].to_parquet(f'{B}/store/{t}_iex.parquet'); a.iloc[:0].to_parquet(f'{B}/store/{t}_y5.parquet'); dy.to_parquet(f'{B}/store/{t}_d.parquet'); print(t,sorted(f.unique()),'offdays',off,'/',len(k))
