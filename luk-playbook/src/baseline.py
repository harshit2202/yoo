"""Iteration 1: his rules taken literally, no fitting. Development years only (2016-2023)."""
import numpy as np, study, sim
S = study.load(); X = S["X"]; k = S["k"]; rs = X.rs.to_numpy()
allok = np.ones(len(k), bool)
bull = (X.q21 > 0).to_numpy() & (X.br50 > .45).to_numpy(); bear = (X.q21 < 0).to_numpy() | (X.br50 < .45).to_numpy()
pb = np.isin(k, [1, 2]); lead = (rs > .85) & (X.adr > .03).to_numpy() & (X.dv >= 8).to_numpy()
strongsec = (X.srk > .6).to_numpy() & (X.sx21 > -.5).to_numpy(); sht = np.isin(k, [-1, -2, -3, -4]) & (X.adr > .03).to_numpy() & (X.dv >= 8).to_numpy()
C = {"pullbacks, all": pb, "+ leaders only": pb & lead, "+ strong sector": pb & lead & strongsec, "+ index healthy": pb & lead & strongsec & bull,
     "+ recent big gap": pb & lead & strongsec & bull & (X.ep60 > 0).to_numpy(), "+ EMAs clustered": pb & lead & strongsec & bull & (X.clus < 1.2).to_numpy(),
     "shorts only, weak market": sht & bear, "full playbook (long+short)": (pb & lead & strongsec & bull) | (sht & bear & (X.type < -1).to_numpy())}
for risk, gm in ((.003, 2.0), (.01, 4.0)):
    for tl in (9, 21):
        print(f"--- risk {risk*100:.1f}% per trade, max exposure {gm:.0f}x, trail EMA{tl}")
        for n, ok in C.items():
            eq, g, tr = sim.run(S, rs, ok, 2016, 2023, risk=risk, grossmax=gm, trail=tl, maxpos=15); sim.show(n, eq, tr, g)
