import sys, numpy as np, pandas as pd
T = pd.read_csv(sys.argv[1], parse_dates=["exdate", "entry7", "exit_real"])
T["era"] = np.where(T.exdate >= "2024-10-01", "post Oct-24 (T+2 credit)", "pre Oct-24")
T["typ"] = np.where(T.kind == "split", "split", np.where(T.kind == "bonus", "bonus", "unknown(A/C)"))
def st(r):
    r = r.dropna(); return pd.Series(dict(n=len(r), mean=r.mean(), med=r.median(), win=(r > 0).mean()))
print("=== exit variants, all events ===")
rows = {}
for k in [5, 7, 10, 15]:
    for v, lab in [("r", "ideal T"), ("real", "realistic"), ("cum", "cum T-1")]:
        rows[(f"T-{k}", lab)] = st(T[f"{v}{k}"])
print(pd.DataFrame(rows).T.round(4).to_string())
print("\n=== exit variants by era (T-7 / T-10) ===")
for k in [7, 10]:
    print(T.groupby("era")[[f"r{k}", f"real{k}", f"cum{k}"]].agg(["count", "mean", "median"]).round(4).to_string())
print("\n=== by type x era (T-7) ===")
print(T.groupby(["typ", "era"])[["r7", "real7", "cum7"]].agg(["count", "mean", "median"]).round(4).to_string())
print("\n=== by year: cum-bonus exit ===")
print(T.groupby(T.exdate.dt.year)[["cum7", "cum10", "cum15"]].agg(["count", "mean", "median"]).round(4).to_string())
print("\n=== post-ex path (adjusted), by era ===")
cols = ["gap0", "oc0", "pop", "oc1", "d1", "oc2", "d2", "d3", "d5", "d10", "post20"]
print(T.groupby("era")[cols].mean().round(4).to_string())
print(T.groupby("era")[cols].median().round(4).to_string())
print("win share (>0):"); print(T.groupby("era")[cols].apply(lambda d: (d > 0).mean()).round(3).to_string())
T["liqb"] = pd.cut(T.liq, [0, 2, 10, 1e9], labels=["<2cr", "2-10cr", ">10cr"])
print("\n=== post-ex by liquidity (means) ===")
print(T.groupby("liqb", observed=True)[cols].mean().round(4).to_string())
print(T.groupby(["liqb"], observed=True)[["d5", "d10", "post20"]].agg(["count", "median"]).round(4).to_string())
print("\n=== post-ex >10cr/day names by year (d10/post20) ===")
big = T[T.liq > 10]
print(big.groupby(big.exdate.dt.year)[["d1", "d5", "d10", "post20"]].agg(["count", "mean", "median"]).round(4).to_string())
