"""Circuit-ride (buy UC streak, exit at first non-UC close) by segment and year. Usage: python circuit_ride_by_segment.py work/panel_v2.parquet"""
import os
import sys, numpy as np, pandas as pd, importlib.util
# ---- 1) circuit ride by segment, break_close exit ----
sys.argv=[sys.argv[0], sys.argv[1]]  # path to panel_v2.parquet
spec=importlib.util.spec_from_file_location("R",os.path.join(os.path.dirname(os.path.abspath(__file__)), "ride2.py")); R=importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
S=R.S
for lab,m in [('k=1',S.uc_k==1),('k>=1',S.uc_k>=1)]:
    d=R.annotate(R.ride(m,"break_close",1))
    print(lab, 'break_close by segment'); print(d.groupby('seg').apply(R.stats,include_groups=False).round(4).to_string())
    d2=d[d.seg!='SME']
    print(lab,'non-SME by year'); print(d2.groupby('year').apply(R.stats,include_groups=False).round(4).to_string())
