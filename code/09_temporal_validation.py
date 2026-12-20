"""09_temporal_validation.py
Rolling-origin temporal validation. For each test year Y in 2016..2020: train on all sprints whose
(corrected) completion precedes 1 Jan Y (labels known at that date), test on sprints starting in Y.
Inner tuning uses TimeSeriesSplit on the time-ordered training set.
"""
import sys
import pandas as pd
from common import *

OUT = sys.argv[1] if len(sys.argv) > 1 else "underachieved"
SUF = sys.argv[2] if len(sys.argv) > 2 else ""
SUBSET = sys.argv[3] if len(sys.argv) > 3 else ""
F = load(SUF).reset_index(drop=True)
if SUBSET == "measured_clock":
    off = pd.read_parquet(P("data", "processed", "sprint_clock_offset.parquet"))
    F = F[F["sprint_dbid"].isin(off["ID"])].reset_index(drop=True)
splits = [(Y, (F["tc"] < pd.Timestamp(f"{Y}-01-01")).values, (F["year"] == Y).values) for Y in range(2016, 2021)]
pred, params = run_scheme(F, splits, "temporal", outcome=OUT, log=True)
tag = "".join(f"_{t}" for t in (OUT if OUT != "underachieved" else "", SUF.strip("_"), SUBSET) if t)
pred.to_parquet(P("outputs", "model_results", f"pred_temporal{tag}.parquet"), index=False)
params.to_csv(P("outputs", "model_results", f"params_temporal{tag}.csv"), index=False)
print(summarise(pred)[["feature_set", "model", "n", "roc_auc", "pr_auc", "brier", "brier_skill_vs_train_prior", "calib_intercept", "calib_slope"]].round(3).to_string())
