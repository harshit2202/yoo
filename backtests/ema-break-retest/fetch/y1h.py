import sys,requests
from concurrent.futures import ThreadPoolExecutor
B=sys.argv[1]
T=['SPY','QQQ','IWM','NVDA','TSLA','AAPL','AMZN','META','MSFT','GOOGL','AMD','NFLX','AVGO','PLTR','COIN','MSTR','DIA']
def g(t):
    r=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=730d&interval=1h&includePrePost=true',headers={'User-Agent':'Mozilla/5.0'},timeout=30); open(f'{B}/yahoo/{t}_1h.json','w').write(r.text); return t,r.status_code,len(r.text)
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(g,T): print(*r)
