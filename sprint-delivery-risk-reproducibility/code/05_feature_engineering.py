"""05_feature_engineering.py
Builds sprint-level features in three availability classes (see 06 for the audit):
  STRICT        - computed only from states reconstructed at t0 (corrected sprint start + 5 min)
                  or from earlier sprints of the same project whose completion precedes t0.
  UNCERTAIN     - value exists in the dump but may have been edited after t0 (planned length).
  RETROSPECTIVE - uses information recorded after t0 (final snapshot values, in-sprint activity).
Usage: python 05_feature_engineering.py [suffix]   (suffix selects a reconstruction variant from 04)
Writes data/processed/features{suffix}.parquet
"""
import json, os, re, sys
import numpy as np
import pandas as pd

SUF = sys.argv[1] if len(sys.argv) > 1 else ""
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
rd = lambda n: pd.read_parquet(P("data", "processed", f"{n}.parquet"))

so = rd(f"sprint_outcomes{SUF}")
pairs = rd(f"pairs{SUF}")
mi = rd("membership_intervals")
so = so[so["committed_sp"] > 0].copy()
# corrected anchors (same as used in 04) are carried on pairs
anch = pairs.groupby("sprint_dbid")[["t0", "tc"]].first()
so = so.merge(anch, left_on="sprint_dbid", right_index=True, how="left")

c = pairs[pairs["committed"] & pairs["sprint_dbid"].isin(so["sprint_dbid"])].copy()
c["sp0"] = c["sp_t0"].fillna(0)
HIGH = {"Blocker", "Critical", "Highest", "High", "Major", "P1", "P2", "Major - P3", "Critical - P2", "Blocker - P1"}
INPROG = re.compile(r"progress|review|develop|test|implement|integrat|verif|\bqa\b|coding|merge", re.I)
c["is_bug_t0"] = c["type_t0"].fillna("").str.lower().eq("bug")
c["is_story_t0"] = c["type_t0"].fillna("").str.lower().str.contains("story")
c["is_sub_t0"] = c["type_t0"].fillna("").str.lower().str.contains("sub")
c["is_high_t0"] = c["priority_t0"].isin(HIGH)
c["inprog_t0"] = c["status_t0"].fillna("").map(lambda s: bool(INPROG.search(s)))
c["age_days_t0"] = (c["t0"] - c["created"]).dt.total_seconds() / 86400
c["unest_t0"] = c["sp_t0"].isna()
# carry-over: issue was a member of a *different* sprint before t0
prev = mi.merge(c[["Issue_ID", "sprint_dbid", "t0"]], on="Issue_ID")
sp_key = rd("sprints_clean").set_index("ID")[["JiraID"]]
prev = prev.merge(sp_key, left_on="sprint_dbid", right_index=True, suffixes=("", "_this"))
prev = prev[(prev["JiraID"] != prev["JiraID_this"]) & (prev["enter"] < prev["t0"])]
carried = prev.groupby(["Issue_ID", "sprint_dbid"]).size().rename("carried").reset_index()
c = c.merge(carried, on=["Issue_ID", "sprint_dbid"], how="left"); c["carried"] = c["carried"].notna()
# retrospective issue-level quantities
c["is_bug_final"] = c["type_final"].fillna("").str.lower().eq("bug")
c["is_high_final"] = c["priority_final"].isin(HIGH)
c["sp_changed_during"] = (c["sp_tc"].fillna(-1) != c["sp_t0"].fillna(-1))
c["spf"] = c["sp_final"].fillna(0)

g = c.groupby("sprint_dbid")
F = pd.DataFrame({
    # STRICT
    "s_log_n_committed": np.log1p(g.size()),
    "s_log_committed_sp": np.log1p(g["sp0"].sum()),
    "s_mean_sp": g["sp0"].mean(),
    "s_max_sp": g["sp0"].max(),
    "s_frac_unestimated": g["unest_t0"].mean(),
    "s_frac_bug": g["is_bug_t0"].mean(),
    "s_frac_story": g["is_story_t0"].mean(),
    "s_frac_subtask": g["is_sub_t0"].mean(),
    "s_frac_high_priority": g["is_high_t0"].mean(),
    "s_frac_in_progress": g["inprog_t0"].mean(),
    "s_mean_issue_age_days": g["age_days_t0"].mean(),
    "s_frac_carried_over": g["carried"].mean(),
    # RETROSPECTIVE (issue-level, final snapshot)
    "r_log_committed_sp_final": np.log1p(g["spf"].sum()),
    "r_frac_bug_final": g["is_bug_final"].mean(),
    "r_frac_high_priority_final": g["is_high_final"].mean(),
    "r_frac_sp_changed_during": g["sp_changed_during"].mean(),
    "r_n_distinct_assignees_final": g["assignee_final"].nunique(),
}).reset_index()

# in-sprint dynamics (retrospective)
a = pairs[pairs["added"] & pairs["sprint_dbid"].isin(so["sprint_dbid"])]
add = a.groupby("sprint_dbid").agg(r_n_added=("Issue_ID", "size"), r_added_sp=("sp_tc", lambda x: x.fillna(0).sum())).reset_index()
F = F.merge(add, on="sprint_dbid", how="left").fillna({"r_n_added": 0, "r_added_sp": 0})
rem = c.groupby("sprint_dbid")["removed"].mean().rename("r_frac_removed").reset_index()
F = F.merge(rem, on="sprint_dbid", how="left")
st = rd("extract_chg_status")[["Issue_ID", "Creation_Date"]]
cm = rd("extract_chg_comment_ts")
win = c[["Issue_ID", "sprint_dbid", "t0", "tc"]]
for nm, ev in (("status_changes", st), ("comments", cm)):
    e = ev.merge(win, on="Issue_ID")
    e = e[(e["Creation_Date"] > e["t0"]) & (e["Creation_Date"] <= e["tc"])]
    cnt = e.groupby("sprint_dbid").size().rename(f"r_{nm}_during").reset_index()
    F = F.merge(cnt, on="sprint_dbid", how="left").fillna({f"r_{nm}_during": 0})
    F[f"r_{nm}_per_issue"] = F[f"r_{nm}_during"] / np.expm1(F["s_log_n_committed"])
    F = F.drop(columns=f"r_{nm}_during")

so = so.merge(F, on="sprint_dbid", how="left")
so["r_actual_duration_days"] = (so["tc"] - so["t0"]).dt.total_seconds() / 86400
so["u_planned_days"] = so["planned_days"]

# ---------------- STRICT project-history features ----------------
so = so.sort_values("t0").reset_index(drop=True)
hist_cols = ["h_n_prior", "h_prior_ratio_last3", "h_prior_under_rate_last5", "h_prior_completed_sp_last3",
             "h_commit_vs_prior_velocity", "h_days_since_prev_complete", "h_n_concurrent_active", "h_prev_under"]
H = {k: np.full(len(so), np.nan) for k in hist_cols}
for proj, idx in so.groupby("modal_project").groups.items():
    d = so.loc[idx].sort_values("t0")
    for i, r in d.iterrows():
        prior = d[d["tc"] < r["t0"]].sort_values("tc")   # completed strictly before this sprint starts
        H["h_n_prior"][i] = len(prior)
        H["h_n_concurrent_active"][i] = int(((d["t0"] < r["t0"]) & (d["tc"] > r["t0"])).sum())
        if len(prior):
            H["h_prior_ratio_last3"][i] = prior["completion_ratio"].tail(3).mean()
            H["h_prior_under_rate_last5"][i] = prior["underachieved"].tail(5).mean()
            H["h_prev_under"][i] = prior["underachieved"].iloc[-1]
            v = prior["completed_sp"].tail(3).mean()
            H["h_prior_completed_sp_last3"][i] = np.log1p(v)
            H["h_commit_vs_prior_velocity"][i] = np.log1p(r["committed_sp"]) - np.log1p(v)
            H["h_days_since_prev_complete"][i] = (r["t0"] - prior["tc"].iloc[-1]).total_seconds() / 86400
for k, v in H.items():
    so[k] = v
so["h_has_history"] = (so["h_n_prior"] > 0).astype(int)
so["h_log_n_prior"] = np.log1p(so["h_n_prior"])
so = so.drop(columns=["h_n_prior"])

out = P("data", "processed", f"features{SUF}.parquet")
so.to_parquet(out, index=False)
feat = [c for c in so.columns if c[:2] in ("s_", "h_", "u_", "r_")]
print("sprints", len(so), "features", len(feat))
print(so[feat].describe().T[["count", "mean", "min", "max"]].round(3).to_string())
