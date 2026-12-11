import sys, numpy as np, pandas as pd
p=pd.read_parquet(sys.argv[1]).sort_values(['isin','date']).reset_index(drop=True)
g=p.groupby('isin',sort=False)
for c in ['uc_close','lc_close','uc_locked','ret_open','ret','hole']: p['n_'+c]=g[c].shift(-1)
uc=p[p.uc_close & p.n_uc_close.notna() & (p.n_hole==False)].copy()
uc['kbin']=pd.cut(uc.uc_k,[0,1,2,3,5,10,20,40,1000],labels=['1','2','3','4-5','6-10','11-20','21-40','41+'])
f=lambda s: s.median()
print(uc.groupby('kbin',observed=True).agg(n=('uc_k','size'),p_next_uc=('n_uc_close','mean'),p_next_lc=('n_lc_close','mean'),
  p_next_locked=('n_uc_locked','mean'),mean_gap=('n_ret_open','mean'),mean_next=('n_ret','mean'),
  fwd5_med=('fwd_cc_5',f),fwd20_med=('fwd_cc_20',f),fwd60_med=('fwd_cc_60',f),fwd60_mean=('fwd_cc_60','mean')).round(4).to_string())
lc=p[p.lc_close & p.n_lc_close.notna() & (p.n_hole==False)].copy()
lc['kbin']=pd.cut(lc.lc_k,[0,1,2,3,5,10,1000],labels=['1','2','3','4-5','6-10','11+'])
print(lc.groupby('kbin',observed=True).agg(n=('lc_k','size'),p_next_lc=('n_lc_close','mean'),p_next_uc=('n_uc_close','mean'),
  mean_gap=('n_ret_open','mean'),fwd5_med=('fwd_cc_5',f),fwd20_med=('fwd_cc_20',f),fwd60_med=('fwd_cc_60',f),fwd60_mean=('fwd_cc_60','mean')).round(4).to_string())
