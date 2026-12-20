"""19_planning_window_sensitivity.py
Sensitivity of all main conclusions to the definition of 'committed': issues entering the sprint up to
24 h after the recorded start count as committed (teams sometimes activate a sprint and plan the next
day; in the external check of Mesosphere Sprint 57, 25 of 49 'added' issues entered ~23.9 h after
activation). Reconstruction from 04 (--clock corrected --grace-hours 24), features from 05.
Temporal rolling origin 2016-2020, LR + baselines, both co-primary outcomes; pooled and within-project AUC
with project-cluster bootstrap for strict vs size-only and strict vs persistence.
Output: outputs/tables/T_planning_window_sensitivity.csv, logs/19_planning_window.json
"""
import json
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from common import *

F = load("_corrected_g24").reset_index(drop=True)
F["under_ratio_lt_0p5"] = (F["completion_ratio"] < 0.5).astype(int)
for out, hist in (("underachieved", "underachieved"), ("under_ratio_lt_0p5", "under_ratio_lt_0p5")):
    col = f"pers_{out}"; F[col] = np.nan
    for pj, idx in F.groupby("modal_project").groups.items():
        d = F.loc[idx]
        for i, r in d.iterrows():
            pr = d[d["tc"] < r["t0"]].sort_values("tc")
            if len(pr): F.at[i, col] = pr[hist].tail(5).mean()
R = {"sprints": int(len(F)), "prevalence": {o: float(F[o].mean()) for o in ("underachieved", "under_ratio_lt_0p5")}}
rows = []
for out in ("underachieved", "under_ratio_lt_0p5"):
    preds = []
    for Y in range(2016, 2021):
        tr = F[F["tc"] < pd.Timestamp(f"{Y}-01-01")]; te = F[F["year"] == Y]
        base = te[["sprint_dbid", "modal_project", out]].rename(columns={out: "y"})
        preds.append(base.assign(fs="history", m="persistence", p=te[f"pers_{out}"].fillna(tr[out].mean()).clip(.001, .999).values))
        for fs in ("size_only", "strict", "retrospective"):
            p, _, _ = fit_predict("logreg", FEATURE_SETS[fs], tr, te, y=out)
            preds.append(base.assign(fs=fs, m="logreg", p=p))
    Pd = pd.concat(preds)
    wp = {}
    for (fs, m), g in Pd.groupby(["fs", "m"]):
        w = {pj: roc_auc_score(x["y"], x["p"]) for pj, x in g.groupby("modal_project")
             if len(x) >= 20 and x["y"].nunique() == 2 and x["y"].value_counts().min() >= 3}
        wp[fs] = w
        mt = metrics(g["y"].values, g["p"].values)
        rows.append({"outcome": out, "feature_set": fs, "model": m, "n": mt["n"], "prevalence": mt["prevalence"], "roc_auc": mt["roc_auc"],
                     "within_project_auc": float(np.mean(list(w.values()))), "wp_projects": len(w), "brier": mt["brier"],
                     "calib_intercept": mt["calib_intercept"], "calib_slope": mt["calib_slope"]})
    rng = np.random.default_rng(SEED)
    for a, b in (("strict", "size_only"), ("strict", "history"), ("retrospective", "strict")):
        ks = sorted(set(wp[a]) & set(wp[b])); d = np.array([wp[a][k] - wp[b][k] for k in ks])
        bs = [rng.choice(d, len(d)).mean() for _ in range(5000)]
        R[f"{out}: {a} - {b} (within-project)"] = {"projects": len(d), "mean_diff": float(d.mean()), "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
S = pd.DataFrame(rows); S.to_csv(P("outputs", "tables", "T_planning_window_sensitivity.csv"), index=False)
json.dump(R, open(P("logs", "19_planning_window.json"), "w"), indent=1)
print(S.round(3).to_string()); print(json.dumps(R, indent=1))
