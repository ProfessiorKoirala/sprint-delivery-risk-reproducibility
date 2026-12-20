"""Shared definitions: feature sets, model pipelines, metrics, bootstrap. Seeds fixed at 42."""
import os
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, log_loss
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
import statsmodels.api as sm

SEED = 42
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)

STRICT_SNAPSHOT = ["s_log_n_committed", "s_log_committed_sp", "s_mean_sp", "s_max_sp", "s_frac_unestimated",
                   "s_frac_bug", "s_frac_story", "s_frac_subtask", "s_frac_high_priority", "s_frac_in_progress",
                   "s_mean_issue_age_days", "s_frac_carried_over"]
STRICT_HISTORY = ["h_prior_ratio_last3", "h_prior_under_rate_last5", "h_prev_under", "h_prior_completed_sp_last3",
                  "h_commit_vs_prior_velocity", "h_days_since_prev_complete", "h_n_concurrent_active",
                  "h_has_history", "h_log_n_prior"]
STRICT = STRICT_SNAPSHOT + STRICT_HISTORY
SIZE_ONLY = ["s_log_n_committed", "s_log_committed_sp"]
UNCERTAIN = ["u_planned_days"]
RETRO_ONLY = ["r_log_committed_sp_final", "r_frac_bug_final", "r_frac_high_priority_final",
              "r_n_distinct_assignees_final", "r_frac_sp_changed_during", "r_n_added", "r_added_sp",
              "r_frac_removed", "r_status_changes_per_issue", "r_comments_per_issue", "r_actual_duration_days"]
FEATURE_SETS = {"size_only": SIZE_ONLY, "strict": STRICT, "strict_plus_uncertain": STRICT + UNCERTAIN,
                "retrospective": STRICT + UNCERTAIN + RETRO_ONLY}
SKEWED = {"s_mean_sp", "s_max_sp", "s_mean_issue_age_days", "h_days_since_prev_complete", "u_planned_days",
          "r_n_distinct_assignees_final", "r_n_added", "r_added_sp", "r_status_changes_per_issue",
          "r_comments_per_issue", "r_actual_duration_days"}


def _pre(features, scale):
    sk = [f for f in features if f in SKEWED]; ot = [f for f in features if f not in SKEWED]
    steps_sk = [("imp", SimpleImputer(strategy="median", add_indicator=True)),
                ("log", FunctionTransformer(lambda z: np.log1p(np.clip(z, 0, None)), feature_names_out="one-to-one"))]
    steps_ot = [("imp", SimpleImputer(strategy="median", add_indicator=True))]
    if scale:
        steps_sk.append(("sc", StandardScaler())); steps_ot.append(("sc", StandardScaler()))
    tr = []
    if sk: tr.append(("sk", Pipeline(steps_sk), sk))
    if ot: tr.append(("ot", Pipeline(steps_ot), ot))
    return ColumnTransformer(tr)


def make_model(name, features):
    """Returns (estimator, param_grid). Grids are tuned with time-ordered inner CV on training data only."""
    if name == "logreg":
        return (Pipeline([("pre", _pre(features, True)),
                          ("clf", LogisticRegression(max_iter=5000, solver="lbfgs"))]),
                {"clf__C": [0.01, 0.1, 1.0, 10.0]})
    if name == "random_forest":
        return (Pipeline([("pre", _pre(features, False)),
                          ("clf", RandomForestClassifier(n_estimators=400, max_features="sqrt", random_state=SEED, n_jobs=2))]),
                {"clf__min_samples_leaf": [5, 20, 50]})
    if name == "hist_gb":
        return (Pipeline([("pre", _pre(features, False)),
                          ("clf", HistGradientBoostingClassifier(learning_rate=0.05, max_iter=200, random_state=SEED))]),
                {"clf__max_leaf_nodes": [7, 15], "clf__min_samples_leaf": [20, 50]})
    raise ValueError(name)


MODELS = ["logreg", "random_forest", "hist_gb"]


def fit_predict(name, features, train, test, y="underachieved", inner="time"):
    est, grid = make_model(name, features)
    tr = train.sort_values("t0")
    cv = TimeSeriesSplit(n_splits=3) if inner == "time" else StratifiedKFold(3, shuffle=True, random_state=SEED)
    gs = GridSearchCV(est, grid, scoring="neg_log_loss", cv=cv, n_jobs=1, refit=True)
    gs.fit(tr[features], tr[y])
    return gs.predict_proba(test[features])[:, 1], gs.best_estimator_, gs.best_params_


def calib_intercept_slope(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6); lp = np.log(p / (1 - p))
    try:
        slope = sm.GLM(y, sm.add_constant(lp), family=sm.families.Binomial()).fit().params[1]
        citl = sm.GLM(y, np.ones((len(y), 1)), family=sm.families.Binomial(), offset=lp).fit().params[0]
    except Exception:
        slope, citl = np.nan, np.nan
    return float(citl), float(slope)


def metrics(y, p, thr=0.5, prevalence_train=None):
    y = np.asarray(y); p = np.asarray(p)
    out = {"n": int(len(y)), "prevalence": float(y.mean())}
    two = len(np.unique(y)) == 2
    out["roc_auc"] = float(roc_auc_score(y, p)) if two else np.nan
    out["pr_auc"] = float(average_precision_score(y, p)) if two else np.nan
    out["brier"] = float(brier_score_loss(y, p))
    ref = prevalence_train if prevalence_train is not None else y.mean()
    _b0 = brier_score_loss(y, np.full(len(y), ref))
    out["brier_skill_vs_train_prior"] = float(1 - out["brier"] / _b0) if _b0 > 0 else np.nan
    out["log_loss"] = float(log_loss(y, np.clip(p, 1e-6, 1 - 1e-6), labels=[0, 1]))
    pred = (p >= thr).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    out.update({"threshold": thr, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": tp / (tp + fp) if tp + fp else np.nan, "recall": tp / (tp + fn) if tp + fn else np.nan,
                "specificity": tn / (tn + fp) if tn + fp else np.nan})
    pr, rc = out["precision"], out["recall"]
    out["f1"] = 2 * pr * rc / (pr + rc) if pr and rc and not np.isnan(pr) else np.nan
    if two:
        out["calib_intercept"], out["calib_slope"] = calib_intercept_slope(y, p)
    return out


def bootstrap_ci(y, preds: dict, B=2000, seed=SEED, pairs=()):
    """Percentile CIs for AUC/PR-AUC/Brier per model and for paired AUC differences."""
    rng = np.random.default_rng(seed); y = np.asarray(y); n = len(y)
    res = {k: {"roc_auc": [], "pr_auc": [], "brier": []} for k in preds}
    diffs = {f"{a}-{b}": [] for a, b in pairs}
    for _ in range(B):
        i = rng.integers(0, n, n)
        if len(np.unique(y[i])) < 2:
            continue
        aucs = {}
        for k, p in preds.items():
            p = np.asarray(p)
            aucs[k] = roc_auc_score(y[i], p[i])
            res[k]["roc_auc"].append(aucs[k]); res[k]["pr_auc"].append(average_precision_score(y[i], p[i]))
            res[k]["brier"].append(brier_score_loss(y[i], p[i]))
        for a, b in pairs:
            diffs[f"{a}-{b}"].append(aucs[a] - aucs[b])
    q = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
    ci = {k: {m: q(v) for m, v in d.items()} for k, d in res.items()}
    dci = {k: {"mean_diff": float(np.mean(v)), "ci95": q(v), "p_two_sided_approx": float(2 * min(np.mean(np.array(v) <= 0), np.mean(np.array(v) >= 0)))}
           for k, v in diffs.items()}
    return ci, dci


def load(suffix=""):
    F = pd.read_parquet(P("data", "processed", f"features{suffix}.parquet"))
    F["year"] = F["t0"].dt.year
    F["under_ratio_lt_0p5"] = (F["completion_ratio"] < 0.5).astype(int)
    return F


def run_scheme(F, splits, scheme, outcome="underachieved", sets=("size_only", "strict", "retrospective"),
               models=MODELS, inner="time", log=None):
    """splits: list of (fold_name, train_mask, test_mask). Returns long DataFrame of test predictions."""
    out = []; params = []
    for fold, trm, tem in splits:
        tr, te = F[trm], F[tem]
        if len(te) == 0 or tr[outcome].nunique() < 2:
            continue
        prev = tr[outcome].mean()
        base = te[["sprint_dbid", "modal_project", "year", outcome]].rename(columns={outcome: "y"}).assign(
            scheme=scheme, fold=str(fold), n_train=len(tr), train_prev=prev)
        out.append(base.assign(feature_set="none", model="prior", p=prev))
        if outcome == "underachieved":
            pers = te["h_prior_under_rate_last5"].fillna(prev).clip(0.001, 0.999)
            out.append(base.assign(feature_set="history", model="persistence", p=pers.values))
        for fs in sets:
            for m in models:
                p, est, bp = fit_predict(m, FEATURE_SETS[fs], tr, te, y=outcome, inner=inner)
                out.append(base.assign(feature_set=fs, model=m, p=p))
                params.append({"scheme": scheme, "fold": str(fold), "feature_set": fs, "model": m, **{k: str(v) for k, v in bp.items()}})
        if log: print(scheme, fold, len(tr), len(te), flush=True)
    return pd.concat(out, ignore_index=True), pd.DataFrame(params)


def summarise(pred, by=("scheme", "feature_set", "model")):
    rows = []
    for k, g in pred.groupby(list(by)):
        m = metrics(g["y"].values, g["p"].values)
        m["brier_skill_vs_train_prior"] = float(1 - m["brier"] / np.mean((g["y"] - g["train_prev"]) ** 2))
        rows.append({**dict(zip(by, k)), **m})
    return pd.DataFrame(rows)
