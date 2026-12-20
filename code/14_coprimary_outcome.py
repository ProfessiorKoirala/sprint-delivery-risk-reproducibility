"""14_coprimary_outcome.py
Full evaluation of the co-primary outcome: substantial underachievement (completion ratio < 0.5),
pre-declared in the feasibility report (Deliverable 1, written before any model was fitted).
  - persistence baseline: share of the project's last 5 sprints completed before t0 with ratio < 0.5
  - temporal rolling origin 2016-2020 (all models, size/strict/retrospective) with bootstrap CIs and
    paired AUC differences; within-project AUC with project-cluster bootstrap differences
  - LOPO and LORO
  - recalibration (Platt / intercept update on the most recent 25% of each training window)
Outputs: outputs/model_results/pred_*_coprimary.parquet, outputs/tables/T_coprimary_*.csv, logs/14_coprimary.json
"""
import json, os
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
import statsmodels.api as sm
from common import *

OUT = "under_ratio_lt_0p5"
F = load().reset_index(drop=True)
proj = pd.read_parquet(P("data", "processed", "extract_project.parquet")).set_index("Project_ID")
F["repository"] = F["modal_project"].map(proj["Repository"])
# persistence baseline for the co-primary outcome (strictly earlier, completed sprints only)
F["h_prior_sub_rate_last5"] = np.nan
for pj, idx in F.groupby("modal_project").groups.items():
    d = F.loc[idx]
    for i, r in d.iterrows():
        prior = d[d["tc"] < r["t0"]].sort_values("tc")
        if len(prior):
            F.at[i, "h_prior_sub_rate_last5"] = prior[OUT].tail(5).mean()


def run(splits, scheme, sets=("size_only", "strict", "retrospective"), models=MODELS):
    pred, params = run_scheme(F, splits, scheme, outcome=OUT, sets=sets, models=models)
    extra = []
    for fold, trm, tem in splits:
        tr, te = F[trm], F[tem]
        if len(te) == 0: continue
        prev = tr[OUT].mean()
        extra.append(te[["sprint_dbid", "modal_project", "year", OUT]].rename(columns={OUT: "y"}).assign(
            scheme=scheme, fold=str(fold), n_train=len(tr), train_prev=prev, feature_set="history", model="persistence",
            p=te["h_prior_sub_rate_last5"].fillna(prev).clip(0.001, 0.999).values))
    return pd.concat([pred] + extra, ignore_index=True), params


R = {}
tsplits = [(Y, (F["tc"] < pd.Timestamp(f"{Y}-01-01")).values, (F["year"] == Y).values) for Y in range(2016, 2021)]
T, pt = run(tsplits, "temporal")
T.to_parquet(P("outputs", "model_results", "pred_temporal_coprimary.parquet"), index=False)
vc = F["modal_project"].value_counts()
L, _ = run([(int(p), (F["modal_project"] != p).values, (F["modal_project"] == p).values) for p in vc[vc >= 30].index], "lopo",
           models=("logreg", "hist_gb"))
L.to_parquet(P("outputs", "model_results", "pred_lopo_coprimary.parquet"), index=False)
rv = F["repository"].value_counts()
RR, _ = run([(r, (F["repository"] != r).values, (F["repository"] == r).values) for r in rv[rv >= 30].index], "loro",
            sets=("size_only", "strict"), models=("logreg", "hist_gb"))
RR.to_parquet(P("outputs", "model_results", "pred_loro_coprimary.parquet"), index=False)
Rd = pd.read_parquet(P("outputs", "model_results", "pred_random_cv_under_ratio_lt_0p5.parquet")) if os.path.exists(
    P("outputs", "model_results", "pred_random_cv_under_ratio_lt_0p5.parquet")) else None
S = pd.concat([summarise(x) for x in (T, L, RR) + ((Rd,) if Rd is not None else ())], ignore_index=True)
S.to_csv(P("outputs", "tables", "T_coprimary_performance.csv"), index=False)

# bootstrap CIs + paired differences (temporal pooled)
W = T.pivot_table(index="sprint_dbid", columns=["feature_set", "model"], values="p")
y = T.drop_duplicates("sprint_dbid").set_index("sprint_dbid").loc[W.index, "y"].values
pdict = {f"{a}|{b}": W[(a, b)].values for a, b in W.columns}
pairs = [("strict|logreg", "size_only|logreg"), ("strict|logreg", "history|persistence"), ("retrospective|logreg", "strict|logreg"),
         ("strict|logreg", "strict|hist_gb"), ("strict|logreg", "strict|random_forest"), ("strict|hist_gb", "size_only|hist_gb")]
ci, dci = bootstrap_ci(y, pdict, B=2000, pairs=pairs)
R["temporal_bootstrap_ci"] = ci; R["temporal_paired_auc_differences"] = dci

# within-project AUC + cluster bootstrap
def wp(g):
    out = {}
    for pj, x in g.groupby("modal_project"):
        if len(x) >= 20 and x["y"].nunique() == 2 and x["y"].value_counts().min() >= 3:
            out[pj] = roc_auc_score(x["y"], x["p"])
    return out
WP = {f"{fs}|{m}": wp(g) for (fs, m), g in T.groupby(["feature_set", "model"])}
R["within_project_mean_auc"] = {k: {"projects": len(v), "mean": float(np.mean(list(v.values())))} for k, v in WP.items() if v}
rng = np.random.default_rng(SEED); diffs = {}
for a, b in pairs:
    common_p = sorted(set(WP[a]) & set(WP[b])); d = np.array([WP[a][p] - WP[b][p] for p in common_p])
    bs = [rng.choice(d, len(d)).mean() for _ in range(5000)]
    diffs[f"{a} - {b}"] = {"projects": len(d), "mean_diff": float(d.mean()), "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                           "projects_positive": int((d > 0).sum())}
R["within_project_differences"] = diffs
# per-year AUC strict LR / persistence
R["per_year_auc"] = {f"{fs}|{m}": {int(Y): float(roc_auc_score(g2["y"], g2["p"])) for Y, g2 in g.groupby("year") if g2["y"].nunique() == 2}
                     for (fs, m), g in T.groupby(["feature_set", "model"]) if (fs, m) in [("strict", "logreg"), ("size_only", "logreg"), ("history", "persistence"), ("retrospective", "logreg")]}
# LOPO per-project
lp = []
for (fs, m, f), g in L.groupby(["feature_set", "model", "fold"]):
    if g["y"].nunique() == 2:
        lp.append({"feature_set": fs, "model": m, "project": proj.loc[int(f), "Project_Key"], "n": len(g), "auc": roc_auc_score(g["y"], g["p"]),
                   "brier": float(np.mean((g["y"] - g["p"]) ** 2)), "brier_prior": float(np.mean((g["y"] - g["train_prev"]) ** 2))})
LP = pd.DataFrame(lp); LP.to_csv(P("outputs", "tables", "T_coprimary_lopo_by_project.csv"), index=False)
R["lopo_per_project"] = LP.groupby(["feature_set", "model"]).agg(projects=("auc", "size"), mean_auc=("auc", "mean"), median_auc=("auc", "median"),
    min_auc=("auc", "min"), max_auc=("auc", "max"), worse_than_prior=("brier", lambda s: int((s > LP.loc[s.index, "brier_prior"]).sum()))).reset_index().to_dict("records")

# recalibration, strict LR
logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
rows = []
for Y in range(2016, 2021):
    tr = F[F["tc"] < pd.Timestamp(f"{Y}-01-01")].sort_values("t0"); te = F[F["year"] == Y]
    k = int(len(tr) * 0.75); early, late = tr.iloc[:k], tr.iloc[k:]
    p_late, _, _ = fit_predict("logreg", STRICT, early, late, y=OUT)
    p_test, _, _ = fit_predict("logreg", STRICT, early, te, y=OUT)
    yl = late[OUT].values
    pl = LogisticRegression(C=1e6).fit(logit(p_late)[:, None], yl)
    a = sm.GLM(yl, np.ones((len(yl), 1)), family=sm.families.Binomial(), offset=logit(p_late)).fit().params[0]
    p_full = T[(T.fold == str(Y)) & (T.feature_set == "strict") & (T.model == "logreg")].set_index("sprint_dbid").loc[te["sprint_dbid"], "p"].values
    for meth, p in (("uncalibrated", p_full), ("platt", pl.predict_proba(logit(p_test)[:, None])[:, 1]), ("intercept_update", 1 / (1 + np.exp(-(logit(p_test) + a))))):
        rows.append(pd.DataFrame({"y": te[OUT].values, "p": p, "method": meth}))
C = pd.concat(rows)
CT = []
for meth, g in C.groupby("method"):
    mt = metrics(g["y"].values, g["p"].values)
    CT.append({"method": meth, **{k: mt[k] for k in ("n", "roc_auc", "brier", "log_loss", "calib_intercept", "calib_slope")}, "mean_pred": g["p"].mean(), "observed": g["y"].mean()})
pd.DataFrame(CT).to_csv(P("outputs", "tables", "T_coprimary_calibration.csv"), index=False)
# thresholds strict LR temporal
g = T[(T.feature_set == "strict") & (T.model == "logreg")]
TH = [{k: metrics(g["y"].values, g["p"].values, thr=t)[k] for k in ("threshold", "precision", "recall", "specificity", "f1")} for t in (0.5, 0.7, float(g["train_prev"].mean()))]
pd.DataFrame(TH).to_csv(P("outputs", "tables", "T_coprimary_thresholds.csv"), index=False)
# coefficients (strict LR, temporal training sets)
co = []
for Y in range(2016, 2021):
    tr = F[F["tc"] < pd.Timestamp(f"{Y}-01-01")]
    est, _ = make_model("logreg", STRICT); est.set_params(clf__C=0.1); est.fit(tr[STRICT], tr[OUT])
    nm = [n.split("__", 1)[1] for n in est.named_steps["pre"].get_feature_names_out()]
    co.append(pd.Series(est.named_steps["clf"].coef_[0], index=nm))
CO = pd.concat(co, axis=1); CO = CO.loc[[i for i in CO.index if not i.startswith("missingindicator")]]
pd.DataFrame({"mean_coef": CO.mean(1), "sign_consistency": np.sign(CO).eq(np.sign(CO.mean(1)), axis=0).mean(1)}).sort_values(
    "mean_coef", key=abs, ascending=False).to_csv(P("outputs", "tables", "T_coprimary_coefficients.csv"))
json.dump(R, open(P("logs", "14_coprimary.json"), "w"), indent=2, default=float)
print(S[S.model.isin(["prior", "persistence", "logreg", "hist_gb", "random_forest"])][["scheme", "feature_set", "model", "n", "prevalence", "roc_auc", "pr_auc", "brier", "brier_skill_vs_train_prior", "calib_intercept", "calib_slope"]].round(3).to_string())
print(json.dumps({k: R[k] for k in ("within_project_mean_auc", "within_project_differences", "per_year_auc", "lopo_per_project")}, indent=1, default=float))
for k, v in R["temporal_paired_auc_differences"].items(): print(k, round(v["mean_diff"], 3), [round(x, 3) for x in v["ci95"]])
for k, v in R["temporal_bootstrap_ci"].items(): print(k, {m: [round(x, 3) for x in c] for m, c in v.items()})
print(pd.DataFrame(CT).round(3).to_string()); print(pd.DataFrame(TH).round(3).to_string())
print(CO.mean(1).sort_values(key=abs, ascending=False).head(8).round(3))
