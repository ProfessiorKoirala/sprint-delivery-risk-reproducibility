"""13_robustness.py  Sensitivity analyses under the rolling-origin temporal design (test years 2016-2020).
Each variant reports pooled AUC, mean within-project AUC (projects with >=20 test sprints and >=3 of each
class), Brier and calibration for size-only / strict / retrospective feature sets (LR and HGB).
Also: project-cluster bootstrap of the within-project AUC difference strict-LR minus size-only-LR.
"""
import json
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from common import *

def wp_auc(g):
    a = [roc_auc_score(x["y"], x["p"]) for _, x in g.groupby("modal_project")
         if len(x) >= 20 and x["y"].nunique() == 2 and x["y"].value_counts().min() >= 3]
    return (float(np.mean(a)) if a else np.nan), len(a)

def temporal(F, outcome, label):
    F = F.reset_index(drop=True)
    splits = [(Y, (F["tc"] < pd.Timestamp(f"{Y}-01-01")).values, (F["year"] == Y).values) for Y in range(2016, 2021)]
    pred, _ = run_scheme(F, splits, label, outcome=outcome, models=("logreg", "hist_gb"))
    rows = []
    for (fs, m), g in pred.groupby(["feature_set", "model"]):
        mt = metrics(g["y"].values, g["p"].values); w, k = wp_auc(g)
        rows.append({"variant": label, "outcome": outcome, "n": mt["n"], "prevalence": mt["prevalence"], "feature_set": fs, "model": m,
                     "roc_auc": mt["roc_auc"], "within_project_auc": w, "wp_projects": k, "brier": mt["brier"],
                     "calib_intercept": mt.get("calib_intercept"), "calib_slope": mt.get("calib_slope")})
    pred.to_parquet(P("outputs", "model_results", f"pred_robust_{label}.parquet"), index=False)
    return pd.DataFrame(rows)

F = load()
off = pd.read_parquet(P("data", "processed", "sprint_clock_offset.parquet"))
V = []
V.append(temporal(F, "under_ratio_lt_0p5", "secondary_ratio_lt_0p5"))
V.append(temporal(F, "under_ratio_lt_0p7", "alt_ratio_lt_0p7"))
V.append(temporal(F, "under_positive_res", "alt_positive_resolutions"))
V.append(temporal(F, "under_issue_count", "alt_issue_count"))
V.append(temporal(F[F["sprint_dbid"].isin(off["ID"])], "underachieved", "measured_clock_only"))
V.append(temporal(F[F["s_frac_unestimated"] <= 0.5], "underachieved", "estimated_coverage_ge_50pct"))
V.append(temporal(load("_raw_g1"), "underachieved", "raw_clock_grace1h"))
V.append(temporal(load("_corrected_g1"), "underachieved", "corrected_clock_grace1h"))
R = pd.concat(V, ignore_index=True); R.to_csv(P("outputs", "tables", "T_robustness.csv"), index=False)

# project-cluster bootstrap of within-project AUC difference on the main temporal predictions
T = pd.read_parquet(P("outputs", "model_results", "pred_temporal.parquet"))
res = {}
for a, b in (("strict|logreg", "size_only|logreg"), ("retrospective|logreg", "strict|logreg"), ("strict|hist_gb", "size_only|hist_gb")):
    per = []
    for pj, g in T.groupby("modal_project"):
        ga = g[(g.feature_set + "|" + g.model) == a]; gb = g[(g.feature_set + "|" + g.model) == b]
        if len(ga) >= 20 and ga["y"].nunique() == 2 and ga["y"].value_counts().min() >= 3:
            per.append(roc_auc_score(ga["y"], ga["p"]) - roc_auc_score(gb["y"], gb["p"]))
    per = np.array(per); rng = np.random.default_rng(SEED)
    bs = [rng.choice(per, len(per)).mean() for _ in range(5000)]
    res[f"{a} - {b}"] = {"projects": len(per), "mean_diff": float(per.mean()), "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                         "projects_positive": int((per > 0).sum())}
json.dump(res, open(P("logs", "13_within_project_diff.json"), "w"), indent=2)
print(json.dumps(res, indent=2))
print(R.round(3).to_string())
