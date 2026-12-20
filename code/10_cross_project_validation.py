"""10_cross_project_validation.py
(a) Leave-one-project-out (LOPO): each project with >= 30 sprints is held out; train on all sprints of all
    other projects. (b) Leave-one-repository-out (LORO): stricter, because projects inside one Jira
    instance can share sprints/teams. (c) Within-project temporal: projects with >= 80 sprints, first 60%
    (by start) train (only sprints completed before the first test start), last 40% test; project-specific
    LR and prior vs the pooled strict LR trained on all *earlier* sprints of all projects.
"""
import pandas as pd, numpy as np
from common import *

F = load().reset_index(drop=True)
proj = pd.read_parquet(P("data", "processed", "extract_project.parquet")).set_index("Project_ID")
F["repository"] = F["modal_project"].map(proj["Repository"])
vc = F["modal_project"].value_counts()
lopo = [(int(p), (F["modal_project"] != p).values, (F["modal_project"] == p).values) for p in vc[vc >= 30].index]
import os, sys
SKIP = "--within-only" in sys.argv
if SKIP:
    pred = pd.read_parquet(P("outputs", "model_results", "pred_lopo.parquet")); pred2 = pd.read_parquet(P("outputs", "model_results", "pred_loro.parquet"))
if not SKIP:
  pred, params = run_scheme(F, lopo, "lopo", sets=("size_only", "strict", "retrospective"), log=True)
  pred.to_parquet(P("outputs", "model_results", "pred_lopo.parquet"), index=False); params.to_csv(P("outputs", "model_results", "params_lopo.csv"), index=False)
rv = F["repository"].value_counts()
if not SKIP:
  loro = [(r, (F["repository"] != r).values, (F["repository"] == r).values) for r in rv[rv >= 30].index]
  pred2, params2 = run_scheme(F, loro, "loro", sets=("size_only", "strict"), log=True)
  pred2.to_parquet(P("outputs", "model_results", "pred_loro.parquet"), index=False); params2.to_csv(P("outputs", "model_results", "params_loro.csv"), index=False)

rows = []
for p in vc[vc >= 80].index:
    d = F[F["modal_project"] == p].sort_values("t0")
    cut_t0 = d["t0"].iloc[int(len(d) * 0.6)]
    te = d[d["t0"] >= cut_t0]; tr_local = d[d["tc"] < cut_t0]
    tr_pooled = F[F["tc"] < cut_t0]
    y = te["underachieved"].values
    res = {"project": int(p), "n_train_local": len(tr_local), "n_test": len(te), "test_prev": float(y.mean())}
    res["p_prior"] = np.full(len(te), tr_local["underachieved"].mean())
    if tr_local["underachieved"].nunique() == 2:
        res["p_local_lr"], _, _ = fit_predict("logreg", STRICT, tr_local, te)
    res["p_pooled_lr"], _, _ = fit_predict("logreg", STRICT, tr_pooled, te)
    for k in [k for k in list(res) if k.startswith("p_")]:
        m = metrics(y, res[k]); rows.append({"project": int(p), "approach": k[2:], "n_train_local": res["n_train_local"],
                                            "n_test": len(te), **{x: m[x] for x in ("prevalence", "roc_auc", "pr_auc", "brier")}})
W = pd.DataFrame(rows); W["project_key"] = W["project"].map(proj["Project_Key"])
W.to_csv(P("outputs", "tables", "T_within_project_temporal.csv"), index=False)
print(summarise(pred)[["feature_set", "model", "n", "roc_auc", "pr_auc", "brier", "calib_intercept", "calib_slope"]].round(3).to_string())
print(summarise(pred2)[["feature_set", "model", "n", "roc_auc", "pr_auc", "brier"]].round(3).to_string())
print(W.round(3).to_string())
