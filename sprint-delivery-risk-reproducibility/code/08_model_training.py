"""08_model_training.py
Conventional (non-temporal) evaluation for contrast: stratified 5-fold CV with random sprint
assignment, as commonly used in prior work. Inner tuning uses stratified 3-fold CV.
Outputs outputs/model_results/pred_random_cv{_outcome}.parquet and hyper-parameters.
"""
import sys
import numpy as np, pandas as pd
from sklearn.model_selection import StratifiedKFold
from common import *

OUT = sys.argv[1] if len(sys.argv) > 1 else "underachieved"
F = load().reset_index(drop=True)
skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
splits = []
for k, (tr, te) in enumerate(skf.split(F, F[OUT])):
    a = np.zeros(len(F), bool); a[tr] = True
    splits.append((k, a, ~a))
pred, params = run_scheme(F, splits, "random_cv", outcome=OUT, inner="random", log=True)
tag = "" if OUT == "underachieved" else f"_{OUT}"
pred.to_parquet(P("outputs", "model_results", f"pred_random_cv{tag}.parquet"), index=False)
params.to_csv(P("outputs", "model_results", f"params_random_cv{tag}.csv"), index=False)
print(summarise(pred)[["feature_set", "model", "n", "roc_auc", "pr_auc", "brier"]].round(3).to_string())
