"""11_calibration_analysis.py
Calibration under rolling-origin temporal validation (test years 2016-2020).
For each fold: the training window (sprints completed before 1 Jan Y) is split by time into an
early 75% (model fitting, with inner TimeSeriesSplit tuning) and a late 25% (recalibration only).
Compared on the test year:
  uncalibrated (model refit on 100% of training, as in 09), Platt (logistic on logit p),
  isotonic, and recalibration-in-the-large (intercept-only update on the late window).
"""
import json
import numpy as np, pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import statsmodels.api as sm
from common import *

F = load().reset_index(drop=True)
logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
rows = []
for fs, model in (("strict", "logreg"), ("strict", "hist_gb"), ("retrospective", "logreg")):
    for Y in range(2016, 2021):
        tr = F[F["tc"] < pd.Timestamp(f"{Y}-01-01")].sort_values("t0"); te = F[F["year"] == Y]
        k = int(len(tr) * 0.75); early, late = tr.iloc[:k], tr.iloc[k:]
        p_full, _, _ = fit_predict(model, FEATURE_SETS[fs], tr, te)
        p_late, _, _ = fit_predict(model, FEATURE_SETS[fs], early, late)
        p_test, _, _ = fit_predict(model, FEATURE_SETS[fs], early, te)
        yl = late["underachieved"].values
        platt = LogisticRegression(C=1e6).fit(logit(p_late)[:, None], yl)
        iso = IsotonicRegression(out_of_bounds="clip", y_min=1e-3, y_max=1 - 1e-3).fit(p_late, yl)
        a = sm.GLM(yl, np.ones((len(yl), 1)), family=sm.families.Binomial(), offset=logit(p_late)).fit().params[0]
        base = te[["sprint_dbid", "underachieved"]].rename(columns={"underachieved": "y"}).assign(fold=Y, feature_set=fs, model=model)
        for meth, p in (("uncalibrated", p_full), ("early_fit_uncalibrated", p_test),
                        ("platt", platt.predict_proba(logit(p_test)[:, None])[:, 1]),
                        ("isotonic", iso.predict(p_test)),
                        ("intercept_update", 1 / (1 + np.exp(-(logit(p_test) + a))))):
            rows.append(base.assign(method=meth, p=p, train_prev=tr["underachieved"].mean()))
C = pd.concat(rows, ignore_index=True)
C.to_parquet(P("outputs", "model_results", "pred_calibration.parquet"), index=False)
S = []
for (fs, m, meth), g in C.groupby(["feature_set", "model", "method"]):
    mt = metrics(g["y"].values, g["p"].values)
    S.append({"feature_set": fs, "model": m, "method": meth, **{k: mt[k] for k in ("n", "roc_auc", "brier", "log_loss", "calib_intercept", "calib_slope")},
              "mean_pred": float(g["p"].mean()), "observed": float(g["y"].mean())})
S = pd.DataFrame(S); S.to_csv(P("outputs", "tables", "T_calibration.csv"), index=False)
print(S.round(3).to_string())

# Reliability diagram (Figure 5): strict LR uncalibrated vs Platt, quantile bins
BLUE, ORANGE, GREY, INK2 = "#257de0", "#f47230", "#9c9c9c", "#666666"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e6e6", "axes.axisbelow": True, "axes.edgecolor": GREY, "xtick.color": INK2, "ytick.color": INK2})
fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.2), sharey=True)
for ax, (fs, m, title) in zip(axes, (("strict", "logreg", "(a) Strict features, logistic regression"),
                                     ("strict", "hist_gb", "(b) Strict features, gradient boosting"))):
    ax.plot([0, 1], [0, 1], color=GREY, lw=1, ls="--")
    for meth, col, lab in (("uncalibrated", BLUE, "Uncalibrated"), ("platt", ORANGE, "Platt (recent window)")):
        g = C[(C.feature_set == fs) & (C.model == m) & (C.method == meth)]
        q = pd.qcut(g["p"], 10, duplicates="drop")
        r = g.groupby(q, observed=True).agg(mp=("p", "mean"), obs=("y", "mean"))
        ax.plot(r["mp"], r["obs"], "o-", color=col, lw=2, ms=4, label=lab)
    ax.set_xlim(0.3, 1.0); ax.set_ylim(0.3, 1.02); ax.set_title(title, loc="left", fontsize=8.5)
    ax.set_xlabel("Mean predicted probability (decile)")
axes[0].set_ylabel("Observed underachievement rate"); axes[0].legend(frameon=False, fontsize=7.5, loc="lower right")
fig.suptitle("Figure 5. Reliability under temporal validation (test years 2016–2020, n = 1,721)", x=0.01, ha="left", fontsize=9.5)
fig.tight_layout(); fig.savefig(P("outputs", "figures", "Fig5_reliability.png"), dpi=300); plt.close(fig)
