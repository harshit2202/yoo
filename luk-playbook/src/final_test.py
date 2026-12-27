"""THE UNSEEN TEST: 2024, 2025, 2026 (to Dec 24). Strategies come from results/frozen.json and are not edited afterwards."""
import json, pickle, sys, numpy as np, pandas as pd, search, sim, setups, study
from panel import DATA, ROOT
Y0, Y1 = 2024, 2026
def scores():
    f = DATA / "evscore_test.npz"
    if not f.exists():
        from model_events import wf
        S = study.load(); np.savez(f, m_t50_L=wf(S, "t50", range(Y0, Y1 + 1), True)[0])
    return np.load(f)
def line(n, e, tr=None, g=None):
    d, y = sim.stats(e, tr, g); x = "" if tr is None else f"trades/yr {d['trades_yr']:.0f} avgR {d['avgR']:.2f} win {d['win']*100:.0f}%"
    print(f"{n:46s} 2024 {y[2024]*100:6.0f}%  2025 {y[2025]*100:6.0f}%  2026 {y[2026]*100:6.0f}% | CAGR {d['cagr']*100:5.0f}% maxDD {d['maxdd']*100:4.0f}% Sharpe {d['sharpe']:5.2f} {x}", flush=True); return {"y2024": y[2024], "y2025": y[2025], "y2026": y[2026], **d}
def blend(rs, L=1.0): return (1 + pd.concat(rs, axis=1).mean(axis=1) * L - max(L - 1, 0) * .07 / 252).cumprod() * 1e5
def ret(e): return e / e.shift(1).fillna(1e5) - 1
def intra_cfg(S, F, E, g, p):
    t, j = E["t"].to_numpy() - 1, E["j"].to_numpy(); f = lambda k: F[k][t, j]; q = lambda k: np.asarray(S["mk"][k])[t]
    m = np.isin(E["k"], [x for x in g["types"] if x in (1, 2, 3)]) & (f("rs") >= g["rs"]) & (f("adr") >= g["adr"]) & (f("adr") <= g["adrmax"]) & (f("dv") >= g["dv"]) & (f("srk") >= g["srk"]) & (f("ep60") >= g["ep"]) & (f("dhi") >= g["dhi"]) & (q("q21") >= g["q21"]) & (q("br50") >= g["br"]) & (q("dbr") >= g["dbr"])
    if g["r252"] > -9: m &= f("r252") >= g["r252"]
    e = E[m].reset_index(drop=True); return sim.run_intra(S, e, F["rs"][e["t"].to_numpy() - 1, e["j"].to_numpy()].astype(float), Y0, Y1, **p)
if __name__ == "__main__":
    np.seterr(all="ignore"); search.init(); S = search.S; search.SC["m_t50_L"] = scores()["m_t50_L"]; fz = json.load(open(ROOT / "results" / "frozen.json")); out = {}; R = []; C = pd.DataFrame(S["P"]["close"], S["dates"], S["cols"]).ffill()
    print("--- benchmarks"); 
    for s in ("SPY", "QQQ", "TQQQ", "SOXL"): out[s] = line(s + " buy and hold", (1 + C[s].pct_change()[str(Y0):str(Y1)]).cumprod() * 1e5)
    print("--- the six locked strategies")
    for i, (g, p) in enumerate(fz["strategies"], 1):
        g = {**g, "types": tuple(g["types"]), "shorts": tuple(g["shorts"])}; m, sc = search.mask(g); e, gr, tr = sim.run(S, sc, m, Y0, Y1, **p); R.append(ret(e)); out[f"S{i}"] = line(f"strategy {i}", e, tr, gr)
    print("--- PRIMARY RESULT"); out["blend1"] = line("A) blend of six, 1x", blend(R)); blend(R).to_csv(ROOT / "results" / "blend_equity_2024_2026.csv"); out["blend15"] = line("B) blend of six, 1.5x leverage", blend(R, 1.5))
    X = S["X"]; k = S["k"]; lit = np.isin(k, [1, 2]) & (X.rs > .85) & (X.adr > .03) & (X.dv >= 8) & (X.srk > .6) & (X.sx21 > -.5) & (X.q21 > 0) & (X.br50 > .45) & (X.ep60 > 0)
    e, gr, tr = sim.run(S, X.rs.to_numpy().astype(float), lit.to_numpy(), Y0, Y1, risk=.01, grossmax=4., trail=21, maxpos=15); out["literal"] = line("C) his rules literally + recent big gap", e, tr, gr)
    F = setups.compute(feats_only=True); E = pd.read_parquet(DATA / "intraday_events.parquet"); H = []
    for g, p in fz["strategies"]: e, gr, tr = intra_cfg(S, F, E, g, p); H.append(ret(e)); line("     intraday " + str(len(H)), e, tr, gr)
    out["intraday"] = line("D) blend, hourly undercut-and-reclaim entries", blend(H)); json.dump(out, open(ROOT / "results" / "test_2024_2026.json", "w"), indent=1, default=float)
