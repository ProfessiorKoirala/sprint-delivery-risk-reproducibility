"""12_results_generation.py
Assembles result tables/figures from saved predictions (no refitting except the coefficient-stability
and permutation-importance analyses, which refit on training folds only).
"""
import json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score
from scipy.stats import spearmanr
from common import *

TAB = lambda n: P("outputs", "tables", n)
rd = lambda n: pd.read_parquet(P("outputs", "model_results", n))
proj = pd.read_parquet(P("data", "processed", "extract_project.parquet")).set_index("Project_ID")
R = {}

# ---------- Table: main comparison across validation schemes ----------
preds = {"random_cv": rd("pred_random_cv.parquet"), "temporal": rd("pred_temporal.parquet"),
         "lopo": rd("pred_lopo.parquet"), "loro": rd("pred_loro.parquet")}
S = pd.concat([summarise(p) for p in preds.values()], ignore_index=True)
S.to_csv(TAB("T_main_performance.csv"), index=False)
S[~((S.feature_set == "size_only") & (S.model == "random_forest"))][["scheme", "feature_set", "model", "n", "prevalence", "roc_auc", "pr_auc", "brier", "brier_skill_vs_train_prior", "calib_intercept", "calib_slope"]].round(3).to_csv(TAB("T2_main_performance_compact.csv"), index=False)  # manuscript Table 2

# ---------- bootstrap CIs and paired differences on temporal pooled predictions ----------
T = preds["temporal"]
key = lambda fs, m: f"{fs}|{m}"
W = T.pivot_table(index="sprint_dbid", columns=["feature_set", "model"], values="p")
y = T.drop_duplicates("sprint_dbid").set_index("sprint_dbid").loc[W.index, "y"].values
pd_ = {key(*c): W[c].values for c in W.columns}
pairs = [("strict|logreg", "size_only|logreg"), ("strict|logreg", "history|persistence"), ("retrospective|logreg", "strict|logreg"),
         ("strict|logreg", "strict|hist_gb"), ("strict|logreg", "strict|random_forest"), ("retrospective|hist_gb", "strict|hist_gb")]
ci, dci = bootstrap_ci(y, pd_, B=2000, pairs=pairs)
R["temporal_bootstrap_ci"] = ci; R["temporal_paired_auc_differences"] = dci

# ---------- per-year and within-project AUC (temporal) ----------
rows = []
for (fs, m), g in T.groupby(["feature_set", "model"]):
    for Y, gy in g.groupby("year"):
        rows.append({"feature_set": fs, "model": m, "year": Y, "n": len(gy), "prev": gy["y"].mean(),
                     "roc_auc": roc_auc_score(gy["y"], gy["p"]) if gy["y"].nunique() == 2 else np.nan})
PY = pd.DataFrame(rows); PY.to_csv(TAB("T_temporal_by_year.csv"), index=False)
rows = []
for (fs, m), g in T.groupby(["feature_set", "model"]):
    aucs = [(roc_auc_score(gp["y"], gp["p"]), len(gp)) for _, gp in g.groupby("modal_project")
            if len(gp) >= 20 and gp["y"].nunique() == 2 and gp["y"].value_counts().min() >= 3]
    a = np.array([x for x, _ in aucs])
    rows.append({"feature_set": fs, "model": m, "projects": len(a), "mean_within_project_auc": a.mean() if len(a) else np.nan,
                 "median": np.median(a) if len(a) else np.nan, "min": a.min() if len(a) else np.nan, "max": a.max() if len(a) else np.nan})
WP = pd.DataFrame(rows); WP.to_csv(TAB("T_temporal_within_project_auc.csv"), index=False)

# ---------- LOPO per-project table ----------
L = preds["lopo"]; rows = []
for (fs, m, f), g in L.groupby(["feature_set", "model", "fold"]):
    mt = metrics(g["y"].values, g["p"].values)
    rows.append({"feature_set": fs, "model": m, "project": proj.loc[int(f), "Project_Key"], "n": mt["n"], "prev": mt["prevalence"],
                 "roc_auc": mt["roc_auc"], "brier": mt["brier"], "mean_pred": g["p"].mean(),
                 "brier_prior_train": float(np.mean((g["y"] - g["train_prev"]) ** 2))})
LP = pd.DataFrame(rows); LP.to_csv(TAB("T_lopo_by_project.csv"), index=False)
R["lopo_summary"] = LP.groupby(["feature_set", "model"]).agg(projects_with_auc=("roc_auc", "count"), mean_auc=("roc_auc", "mean"),
    median_auc=("roc_auc", "median"), min_auc=("roc_auc", "min"), max_auc=("roc_auc", "max"),
    projects_brier_worse_than_train_prior=("brier", lambda s: int((s > LP.loc[s.index, "brier_prior_train"]).sum()))).reset_index().to_dict("records")

# ---------- thresholds (temporal, strict LR) ----------
g = T[(T.feature_set == "strict") & (T.model == "logreg")]
rows = []
for thr in (0.5, 0.8, 0.9, float(g["train_prev"].mean())):
    mt = metrics(g["y"].values, g["p"].values, thr=thr)
    rows.append({k: mt[k] for k in ("threshold", "tp", "fp", "fn", "tn", "precision", "recall", "specificity", "f1")})
pd.DataFrame(rows).to_csv(TAB("T_thresholds_strict_logreg_temporal.csv"), index=False)

# ---------- explainability: LR coefficient stability across temporal folds & LOPO folds ----------
F = load().reset_index(drop=True)
coefs = []
folds = [("temporal", Y, F[F["tc"] < pd.Timestamp(f"{Y}-01-01")]) for Y in range(2016, 2021)]
vc = F["modal_project"].value_counts()
folds += [("lopo", proj.loc[p, "Project_Key"], F[F["modal_project"] != p]) for p in vc[vc >= 30].index]
for sch, f, tr in folds:
    est, _ = make_model("logreg", STRICT); est.set_params(clf__C=0.1); est.fit(tr[STRICT], tr["underachieved"])
    names = est.named_steps["pre"].get_feature_names_out()
    coefs.append(pd.Series(est.named_steps["clf"].coef_[0], index=names).rename(f"{sch}:{f}"))
CO = pd.concat(coefs, axis=1)
CO.index = [i.split("__", 1)[1] for i in CO.index]
CO = CO.loc[[i for i in CO.index if not i.startswith("missingindicator")]]
stab = pd.DataFrame({"mean_coef": CO.mean(1), "sd_coef": CO.std(1), "min": CO.min(1), "max": CO.max(1),
                     "sign_consistency": (np.sign(CO).eq(np.sign(CO.mean(1)), axis=0)).mean(1)}).sort_values("mean_coef", key=abs, ascending=False)
stab.to_csv(TAB("T_logreg_coefficient_stability.csv"))
rk = CO.abs().rank(ascending=False)
rho = [spearmanr(rk.iloc[:, i], rk.iloc[:, j])[0] for i in range(rk.shape[1]) for j in range(i + 1, rk.shape[1])]
R["coef_rank_stability_spearman"] = {"mean": float(np.mean(rho)), "min": float(np.min(rho)), "n_fits": int(rk.shape[1])}

# permutation importance: HGB strict, train < 2019, test 2019-2020
tr = F[F["tc"] < pd.Timestamp("2019-01-01")]; te = F[F["year"] >= 2019]
_, est, _ = fit_predict("hist_gb", STRICT, tr, te)
pi = permutation_importance(est, te[STRICT], te["underachieved"], scoring="roc_auc", n_repeats=20, random_state=SEED)
PI = pd.DataFrame({"feature": STRICT, "auc_drop_mean": pi.importances_mean, "auc_drop_sd": pi.importances_std}).sort_values("auc_drop_mean", ascending=False)
PI.to_csv(TAB("T_permutation_importance_hgb_strict.csv"), index=False)

with open(P("logs", "12_results.json"), "w") as f:
    json.dump(R, f, indent=2, default=float)

# ---------- Figure 4: AUC by validation scheme and feature set (LR and HGB) ----------
BLUE, ORANGE, AQUA, YEL, GREY, INK2 = "#257de0", "#f47230", "#00b894", "#f2a600", "#9c9c9c", "#666666"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6",
                     "axes.axisbelow": True, "axes.edgecolor": GREY, "xtick.color": INK2, "ytick.color": INK2})
fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.3), sharey=True)
schemes = ["random_cv", "temporal", "lopo", "loro"]; labels = ["Random\n5-fold", "Temporal\n(rolling)", "Leave-one-\nproject-out", "Leave-one-\nrepository-out"]
for ax, m in zip(axes, ("logreg", "hist_gb")):
    for i, (fs, col, lab) in enumerate((("size_only", YEL, "Size only"), ("strict", BLUE, "Strict"), ("retrospective", ORANGE, "Retrospective (diagnostic)"))):
        vals = [S[(S.scheme == s) & (S.feature_set == fs) & (S.model == m)]["roc_auc"].squeeze() if len(S[(S.scheme == s) & (S.feature_set == fs) & (S.model == m)]) else np.nan for s in schemes]
        x = np.arange(4) + (i - 1) * 0.22
        ax.bar(x, vals, width=0.2, color=col, label=lab, edgecolor="white", linewidth=1)
    pers = [S[(S.scheme == s) & (S.model == "persistence")]["roc_auc"].squeeze() for s in schemes]
    ax.plot(np.arange(4), pers, "_", color="#191919", ms=18, mew=2, label="History persistence baseline")
    ax.set_xticks(np.arange(4)); ax.set_xticklabels(labels, fontsize=7.5); ax.set_ylim(0.5, 1.0)
    ax.set_title("(a) Logistic regression" if m == "logreg" else "(b) Gradient boosting", loc="left", fontsize=8.5)
axes[0].set_ylabel("Pooled ROC-AUC")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, fontsize=7.5, loc="lower center", ncol=4)
fig.suptitle("Figure 4. Discrimination by validation scheme and feature availability class", x=0.01, ha="left", fontsize=9.5)
fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(P("outputs", "figures", "Fig4_auc_by_scheme.png"), dpi=300); plt.close(fig)

show = S[S.model.isin(["prior", "persistence", "logreg", "hist_gb", "random_forest"])][["scheme", "feature_set", "model", "n", "roc_auc", "pr_auc", "brier", "brier_skill_vs_train_prior", "calib_intercept", "calib_slope"]]
print(show.round(3).to_string()); print(WP.round(3).to_string()); print(json.dumps(R, indent=1, default=float)[:4000])

# ---------- Figure 6: pooled vs within-project AUC, both co-primary outcomes (temporal) ----------
import os
if os.path.exists(P("logs", "14_coprimary.json")):
    CP = pd.read_csv(P("outputs", "tables", "T_coprimary_performance.csv")); CJ = json.load(open(P("logs", "14_coprimary.json")))
    keys = [("history", "persistence", "History\npersistence"), ("size_only", "logreg", "Size only\n(LR)"), ("strict", "logreg", "Strict\n(LR)"), ("retrospective", "logreg", "Retrospective\n(LR, diagnostic)")]
    St = S[S.scheme == "temporal"]
    prim_pool = {(f, m): St[(St.feature_set == f) & (St.model == m)]["roc_auc"].squeeze() for f, m, _ in keys}
    prim_wp = {(f, m): WP[(WP.feature_set == f) & (WP.model == m)]["mean_within_project_auc"].squeeze() for f, m, _ in keys}
    Ct = CP[CP.scheme == "temporal"]
    co_pool = {(f, m): Ct[(Ct.feature_set == f) & (Ct.model == m)]["roc_auc"].squeeze() for f, m, _ in keys}
    co_wp = {(f, m): CJ["within_project_mean_auc"][f"{f}|{m}"]["mean"] for f, m, _ in keys}
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.3), sharey=True)
    for ax, (title, pool, wp) in zip(axes, (("(a) Any shortfall (prevalence 90%)", prim_pool, prim_wp),
                                           ("(b) Completion ratio < 0.5 (prevalence 67%)", co_pool, co_wp))):
        x = np.arange(len(keys))
        ax.bar(x - 0.17, [pool[(f, m)] for f, m, _ in keys], width=0.32, color=BLUE, edgecolor="white", label="Pooled across projects")
        ax.bar(x + 0.17, [wp[(f, m)] for f, m, _ in keys], width=0.32, color=ORANGE, edgecolor="white", label="Mean within-project")
        ax.axhline(0.5, color=GREY, lw=1, ls="--")
        ax.set_xticks(x); ax.set_xticklabels([l for _, _, l in keys], fontsize=7)
        ax.set_ylim(0.4, 1.0); ax.set_title(title, loc="left", fontsize=8.5)
    axes[0].set_ylabel("ROC-AUC")
    h, l = axes[0].get_legend_handles_labels(); fig.legend(h, l, frameon=False, fontsize=7.5, loc="lower center", ncol=2)
    fig.suptitle("Figure 6. Temporal validation (test 2016–2020): pooled versus within-project discrimination", x=0.01, ha="left", fontsize=9.5)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(P("outputs", "figures", "Fig6_pooled_vs_within_project.png"), dpi=300); plt.close(fig)
