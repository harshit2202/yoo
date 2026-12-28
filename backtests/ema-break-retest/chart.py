import pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md, data
from study import go; from engine import P; from extra import account
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#c9c9c9','text.color':'#191919','axes.labelcolor':'#666666','xtick.color':'#666666','ytick.color':'#666666'})
B,O,A,INK,SUB='#257de0','#f47230','#00b894','#191919','#666666'
T=go(('SPY',P())); n=account(T).groupby('day')['eq'].last(); z=account(T.assign(nbps=T.bps)).groupby('day')['eq'].last()
c=pd.read_parquet(f'{data.B}/store/SPY_d.parquet').close[data.START:data.END]; bh=1e5*c/c.iloc[0]
f,ax=plt.subplots(figsize=(8,5.4),facecolor='white')
for s,col,lab in ((bh,A,'Buy & hold SPY'),(z,O,'Strategy, zero costs'),(n,B,'Strategy, after costs')):
    ax.plot(s.index,s/1e3,color=col,lw=2,solid_capstyle='round'); ax.plot(s.index[-1],s.iloc[-1]/1e3,'o',ms=8,color=col,mec='white',mew=2,clip_on=False)
    ax.annotate(f'{lab}\n${s.iloc[-1]/1e3:,.0f}k',(s.index[-1],s.iloc[-1]/1e3),xytext=(10,0),textcoords='offset points',va='center',fontsize=10.5,color=INK,annotation_clip=False)
ax.axhline(100,color='#c9c9c9',lw=1); ax.grid(axis='y',color='#ededed',lw=1); ax.set_axisbelow(True); ax.yaxis.set_major_formatter(lambda v,_:f'${v:.0f}k'); ax.set_ylim(0,None); ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('Jan %Y')); ax.tick_params(length=0)
f.text(.075,.95,'$100k trading the 8/21 EMA break & retest on SPY',fontsize=14.5,fontweight='bold'); f.text(.075,.905,'Dec 28, 2022 – Dec 24, 2026 · 2,151 trades · 1% risk per trade, 4× leverage cap · shares, not options',fontsize=10,color=SUB)
f.subplots_adjust(left=.075,right=.77,top=.86,bottom=.07); f.savefig('results/equity.png',dpi=200)
v=pd.read_csv('results/variants_index.csv').set_index('name'); v=pd.concat([v.loc[['BASELINE']],v.drop('BASELINE').sort_values('netR',ascending=False)])[::-1]; v=v.rename(index={'BASELINE':'Rules as posted (my reading)'})
f,ax=plt.subplots(figsize=(8,10),facecolor='white'); y=range(len(v))
ax.axvline(0,color='#8a8a8a',lw=1); ax.hlines(y,v.lo,v.hi,color=B,lw=2,alpha=.45); ax.plot(v.netR,y,'o',ms=8,color=B,mec='white',mew=1.5); ax.set_yticks(list(y),v.index,fontsize=10.5,color=INK); ax.get_yticklabels()[-1].set_fontweight('bold')
ax.grid(axis='x',color='#ededed',lw=1); ax.set_axisbelow(True); ax.tick_params(length=0); ax.spines['left'].set_visible(False); ax.set_xlabel('Average net result per trade (R)'); ax.set_ylim(-.8,len(v)-.2)
up=(v.netR>0).sum(); f.text(.03,.965,f'{up} of {len(v)} rule versions made money after costs, and not reliably',fontsize=14.5,fontweight='bold'); f.text(.03,.943,'SPY + QQQ, Dec 2022 – Dec 2026, one rule changed at a time · 1R = amount risked · line = 95% confidence range',fontsize=10,color=SUB)
f.subplots_adjust(left=.36,right=.97,top=.925,bottom=.06); f.savefig('results/variants.png',dpi=200)
