import sys,requests,json
from concurrent.futures import ThreadPoolExecutor
B=sys.argv[1]
T=['SPY','QQQ','IWM','DIA','NVDA','TSLA','AAPL','AMZN','META','MSFT','GOOGL','AMD','NFLX','AVGO','PLTR','COIN','MSTR']
def g(a):
    t,k,q=a; r=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?{q}',headers={'User-Agent':'Mozilla/5.0'},timeout=30); open(f'{B}/yahoo/{t}_{k}.json','w').write(r.text); return t,k,r.status_code,len(r.text)
jobs=[(t,'5m','range=60d&interval=5m&includePrePost=true') for t in T]+[(t,'1d','range=6y&interval=1d&events=split') for t in T+['%5EGSPC','%5ENDX','%5EVIX']]
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(g,jobs): print(*r)
