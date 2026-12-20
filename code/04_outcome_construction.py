"""04_outcome_construction.py
Reconstructs, for each eligible sprint, the scope committed at sprint start and whether it was
completed by sprint completion, using only the change-log timelines from 03.

Definitions (primary):
  Sprint anchors are first moved onto the change-log clock using the per-sprint offset measured in
  03b (imputed by repository x DST-season median where unmeasured).
  t0  = corrected Start_Date + GRACE (GRACE = 5 min)
  tc  = corrected Complete_Date
  committed issue  = member of the sprint at t0 AND unresolved at t0
  SP_start         = story points held at t0 (0 if unestimated)
  completed issue  = committed, still a member at tc-60s, resolved at tc
  underachieved    = sum(SP_start of completed) < sum(SP_start of committed)   [needs committed SP > 0]
Writes data/processed/pairs.parquet (issue x sprint) and data/processed/sprint_outcomes.parquet.
Command-line: --clock raw|corrected and --grace-hours H for sensitivity variants (outputs suffixed).
"""
import argparse, json, os, re
import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--grace-hours", type=float, default=None)
ap.add_argument("--clock", choices=["corrected", "raw"], default="corrected")
args = ap.parse_args()
if args.grace_hours is None:
    args.grace_hours = 5 / 60 if args.clock == "corrected" else 1.0
GRACE = pd.Timedelta(hours=args.grace_hours)
DEFAULT = (args.clock == "corrected" and abs(args.grace_hours - 5 / 60) < 1e-9)
SUF = "" if DEFAULT else f"_{args.clock}_g{args.grace_hours:g}"

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
rd = lambda n: pd.read_parquet(P("data", "processed", f"{n}.parquet"))

spr = rd("sprints_clean")
# ---- clock correction (see 03b): shift sprint anchors onto the change-log clock ----
off = rd("sprint_clock_offset")[["ID", "offset_h"]]
spr = spr.merge(off, on="ID", how="left")
spr["offset_measured"] = spr["offset_h"].notna()
spr["dst_season"] = spr["Complete_Date"].dt.month.isin([4, 5, 6, 7, 8, 9, 10])
imp = spr.groupby(["Repository_ID", "dst_season"])["offset_h"].median()
imp_r = spr.groupby("Repository_ID")["offset_h"].median()
fill = [imp.get((r, d), np.nan) for r, d in zip(spr["Repository_ID"], spr["dst_season"])]
spr["offset_used_h"] = spr["offset_h"].fillna(pd.Series(fill, index=spr.index)).fillna(spr["Repository_ID"].map(imp_r)).fillna(0.0)
if args.clock == "raw":
    spr["offset_used_h"] = 0.0
spr["Start_Date"] = spr["Start_Date"] + pd.to_timedelta(spr["offset_used_h"], unit="h")
spr["Complete_Date"] = spr["Complete_Date"] + pd.to_timedelta(spr["offset_used_h"], unit="h")
mi = rd("membership_intervals")
iss = rd("extract_issue").set_index("Issue_ID")

# candidate pairs: membership interval overlapping the sprint window
for _c in ("Start_Date", "Complete_Date"):
    spr[_c] = spr[_c].astype("datetime64[ns]")
mi["enter"] = mi["enter"].astype("datetime64[ns]"); mi["exit"] = mi["exit"].astype("datetime64[ns]")
pr = mi.merge(spr[["Repository_ID", "JiraID", "ID", "Start_Date", "Complete_Date"]], on=["Repository_ID", "JiraID"])
pr = pr.rename(columns={"ID": "sprint_dbid"})
pr = pr[(pr["enter"] < pr["Complete_Date"]) & (pr["exit"] > pr["Start_Date"] - pd.Timedelta(days=3650))]
pr["t0"] = pr["Start_Date"] + GRACE
pr["tc"] = pr["Complete_Date"]
pr["tcm"] = pr["tc"] - pd.Timedelta(seconds=60)
pr["in_at_t0"] = (pr["enter"] <= pr["t0"]) & (pr["exit"] > pr["t0"])
pr["in_at_tc"] = (pr["enter"] <= pr["tcm"]) & (pr["exit"] > pr["tcm"])
pr["entered_during"] = (pr["enter"] > pr["t0"]) & (pr["enter"] < pr["tc"])
pr["first_enter"] = pr["enter"]
agg = pr.groupby(["Issue_ID", "sprint_dbid"]).agg(
    in_at_t0=("in_at_t0", "any"), in_at_tc=("in_at_tc", "any"), entered_during=("entered_during", "any"),
    first_enter=("first_enter", "min"), n_intervals=("enter", "size"),
    t0=("t0", "first"), tc=("tc", "first"), Repository_ID=("Repository_ID", "first")).reset_index()
agg = agg[agg["in_at_t0"] | agg["entered_during"]]


def value_at(q, chg, final, tcol, missing_final_ok=True):
    """Value of a field for each (Issue_ID, tcol) row in q using change log chg(Issue_ID, Creation_Date, From_String, To_String)."""
    q = q[["Issue_ID", tcol]].copy(); q["_ord"] = np.arange(len(q))
    q[tcol] = q[tcol].astype("datetime64[ns]")
    c = chg[["Issue_ID", "Creation_Date", "From_String", "To_String"]].dropna(subset=["Creation_Date"]).copy()
    c["Creation_Date"] = c["Creation_Date"].astype("datetime64[ns]")
    c = c.sort_values("Creation_Date")
    qs = q.sort_values(tcol)
    b = pd.merge_asof(qs, c.rename(columns={"Creation_Date": "_ts"}), left_on=tcol, right_on="_ts", by="Issue_ID", direction="backward")
    f = pd.merge_asof(qs, c.rename(columns={"Creation_Date": "_ts"}), left_on=tcol, right_on="_ts", by="Issue_ID",
                      direction="forward", allow_exact_matches=False)
    b = b.set_index("_ord").sort_index(); f = f.set_index("_ord").sort_index()
    out = b["To_String"].where(b["_ts"].notna(), f["From_String"])
    has_any = b["_ts"].notna() | f["_ts"].notna()
    fin = q.set_index("_ord")["Issue_ID"].map(final)
    out = out.where(has_any, fin)
    return out.values, has_any.values


q0 = agg.rename(columns={"t0": "t"})[["Issue_ID", "t"]]
qc = agg.rename(columns={"tc": "t"})[["Issue_ID", "t"]]
# story points at t0
sp0, sp_logged = value_at(q0, rd("extract_chg_sp"), iss["Story_Point"], "t")
agg["sp_t0"] = pd.to_numeric(pd.Series(sp0), errors="coerce").values
agg["sp_logged"] = sp_logged
# story points at tc (for diagnostic only)
spc, _ = value_at(qc, rd("extract_chg_sp"), iss["Story_Point"], "t")
agg["sp_tc"] = pd.to_numeric(pd.Series(spc), errors="coerce").values
agg["sp_final"] = agg["Issue_ID"].map(iss["Story_Point"]).values
# resolution at t0 / tc; fallback by Resolution_Date when never logged
chr_ = rd("extract_chg_res")
for tag, qq in (("t0", q0), ("tc", qc)):
    v, logged = value_at(qq, chr_, iss["Resolution"], "t")
    v = pd.Series(v, dtype=object)
    rdate = qq["Issue_ID"].map(iss["Resolution_Date"]).values
    fb = (~pd.Series(logged)) & v.notna() & ~(pd.Series(rdate) <= qq["t"].values)
    v[fb] = None
    agg[f"res_{tag}"] = v.values
agg["resolved_t0"] = agg["res_t0"].notna()
agg["resolved_tc"] = agg["res_tc"].notna()
# type, priority, status at t0
for fld, fin in (("type", iss["Type"]), ("priority", iss["Priority"]), ("status", iss["Status"])):
    v, _ = value_at(q0, rd(f"extract_chg_{fld}"), fin, "t")
    agg[f"{fld}_t0"] = v
agg["type_final"] = agg["Issue_ID"].map(iss["Type"]).values
agg["priority_final"] = agg["Issue_ID"].map(iss["Priority"]).values
agg["created"] = agg["Issue_ID"].map(iss["Creation_Date"]).values
agg["Project_ID"] = agg["Issue_ID"].map(iss["Project_ID"]).values
agg["assignee_final"] = agg["Issue_ID"].map(iss["Assignee_ID"]).values
agg["committed"] = agg["in_at_t0"] & ~agg["resolved_t0"]
agg["added"] = ~agg["in_at_t0"] & agg["entered_during"]
agg["completed"] = agg["committed"] & agg["in_at_tc"] & agg["resolved_tc"]
agg["removed"] = agg["committed"] & ~agg["in_at_tc"]
POS = {"Fixed", "Done", "Complete", "Resolved", "Answered", "Implemented", "Delivered"}
agg["completed_positive"] = agg["completed"] & agg["res_tc"].isin(POS)
agg.to_parquet(P("data", "processed", f"pairs{SUF}.parquet"), index=False)

# ---------------- sprint-level outcome ----------------
c = agg[agg["committed"]].copy()
c["sp0"] = c["sp_t0"].fillna(0)
g = c.groupby("sprint_dbid")
so = pd.DataFrame({
    "n_committed": g.size(),
    "committed_sp": g["sp0"].sum(),
    "completed_sp": g.apply(lambda d: d.loc[d["completed"], "sp0"].sum(), include_groups=False),
    "completed_sp_positive": g.apply(lambda d: d.loc[d["completed_positive"], "sp0"].sum(), include_groups=False),
    "n_completed": g["completed"].sum(),
    "n_removed": g["removed"].sum(),
    "modal_project": g["Project_ID"].agg(lambda x: x.mode().iloc[0]),
}).reset_index()
so = so.merge(spr.rename(columns={"ID": "sprint_dbid"}), on="sprint_dbid", how="left")
so["completion_ratio"] = np.where(so["committed_sp"] > 0, so["completed_sp"] / so["committed_sp"], np.nan)
so["underachieved"] = (so["completed_sp"] < so["committed_sp"] - 1e-9).astype(int)
so["under_ratio_lt_0p9"] = (so["completion_ratio"] < 0.9).astype(int)
so["under_ratio_lt_0p7"] = (so["completion_ratio"] < 0.7).astype(int)
so["under_positive_res"] = (so["completed_sp_positive"] < so["committed_sp"] - 1e-9).astype(int)
so["under_issue_count"] = (so["n_completed"] < so["n_committed"]).astype(int)
so.to_parquet(P("data", "processed", f"sprint_outcomes{SUF}.parquet"), index=False)

rep = {
    "clock": args.clock, "grace_hours": args.grace_hours,
    "sprints_offset_measured": int(spr["offset_measured"].sum()),
    "eligible_sprints_input": int(len(spr)),
    "pairs_total": int(len(agg)),
    "committed_pairs": int(agg["committed"].sum()),
    "added_after_start_pairs": int(agg["added"].sum()),
    "member_at_start_but_already_resolved": int((agg["in_at_t0"] & agg["resolved_t0"]).sum()),
    "sprints_with_any_committed_issue": int(len(so)),
    "sprints_with_committed_sp_gt0": int((so["committed_sp"] > 0).sum()),
    "committed_pairs_unestimated_at_start": int((c["sp_t0"].isna()).sum()),
    "committed_pairs_sp_t0_ne_final": int(((c["sp_t0"].fillna(-1) != c["sp_final"].fillna(-1))).sum()),
    "underachieved_rate_sp_gt0": float(so.loc[so.committed_sp > 0, "underachieved"].mean()),
}
with open(P("logs", f"04_outcome{SUF}.json"), "w") as f:
    json.dump(rep, f, indent=2, default=str)
print(json.dumps(rep, indent=2, default=str))
