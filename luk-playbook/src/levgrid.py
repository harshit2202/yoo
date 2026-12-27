"""Both locked versions at 1-4x leverage in every year 2005-2026 with one consistent financing rule (6%/yr on borrowed money)."""
import pandas as pd, numpy as np, final2 as f2, final3 as f3
from panel import DATA, ROOT
rd = lambda f: pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0]; import port_dev as pv
def v2():
    A = pv.setup(); return pd.concat([rd(DATA / "v2_2005_2017.csv"), f2.book(A, 2018, 2023), rd(ROOT / "results/v2_daily_returns_2024_2026.csv")])
if __name__ == "__main__":
    np.seterr(all="ignore"); a = v2(); b = pd.concat([rd(ROOT / "results/v3_daily_returns_2005_2023.csv"), rd(ROOT / "results/v3_daily_returns_2024_2026.csv")]); a.to_csv(ROOT / "results/v2_daily_returns_2005_2026.csv"); b.to_csv(ROOT / "results/v3_daily_returns_2005_2026.csv")
    for n, r in (("v2", a), ("v3", b), ("v2+v3 half each", (a + b.reindex(a.index).fillna(0)) / 2)):
        for L in (1, 2, 3, 4): f2.line(f"{n} {L}x", f3.lev(r, L))
