import sys,os,time,requests,pyarrow.parquet as pq,pyarrow.compute as pc,pyarrow as pa
from concurrent.futures import ThreadPoolExecutor
B=sys.argv[1]
T=['SPY','QQQ','IWM','DIA','NVDA','TSLA','AAPL','AMZN','META','MSFT','GOOGL','AMD','NFLX','AVGO','PLTR','COIN','MSTR']
months=[f'{y}-{m:02d}' for y in range(2022,2027) for m in range(1,13) if '2022-11'<=f'{y}-{m:02d}'<='2026-03']
def go(m):
    out=f'{B}/hf/{m}.parquet'
    if os.path.exists(out): return
    p=f'{B}/tmpdl/{m}.parquet'; t=time.time()
    for a in range(4):
        try:
            with requests.get(f'https://huggingface.co/datasets/DissidentAI/OHLCV-1m-PARQUET_1992_2026_MARKET_DATA/resolve/main/ohlcv_{m}.parquet',stream=True,timeout=60) as r:
                r.raise_for_status()
                with open(p,'wb') as f:
                    for c in r.iter_content(1<<20): f.write(c)
            break
        except Exception as e: print(m,'retry',repr(e)[:100],flush=True); time.sleep(5*(a+1))
    pf=pq.ParquetFile(p); parts=[]
    for i in range(pf.num_row_groups):
        t_=pf.read_row_group(i); parts.append(t_.filter(pc.is_in(t_['ticker'],value_set=pa.array(T))))
    x=pa.concat_tables(parts); pq.write_table(x,out+'.tmp'); os.rename(out+'.tmp',out); os.remove(p)
    print(m,x.num_rows,round(time.time()-t),'s',flush=True)
with ThreadPoolExecutor(3) as ex: list(ex.map(go,months))
print('DONE',flush=True)
