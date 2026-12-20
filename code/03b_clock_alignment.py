"""03b_clock_alignment.py
Tests whether Sprint table timestamps and Change_Log timestamps share one clock.
When a Jira sprint A is completed with unfinished issues moved to sprint B, Jira writes change-log
entries 'A' -> 'A, B' at the completion instant. For each sprint we take the carry-over entries
within +-24 h of Complete_Date and compute offset = entry time - Complete_Date (median per sprint).
A well-aligned sprint has offset ~ 0. Writes data/processed/sprint_clock_offset.parquet and
logs/03b_clock_alignment.json.
"""
import json, os
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
sp = pd.read_parquet(P("data", "processed", "sprints_clean.parquet"))
cs = pd.read_parquet(P("data", "processed", "extract_chg_sprint.parquet"))
iss = pd.read_parquet(P("data", "processed", "extract_issue.parquet"))[["Issue_ID", "Repository_ID"]]
cs = cs.merge(iss, on="Issue_ID")


def ps(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return set()
    return {int(t) for t in str(v).replace(" ", "").split(",") if t.strip().isdigit()}


cs["f"] = cs["From_Value"].map(ps); cs["t"] = cs["To_Value"].map(ps)
cs = cs[cs.apply(lambda r: len(r["f"]) > 0 and r["f"] < r["t"], axis=1)]  # pure additions keeping old sprints
cs = cs.explode("f").rename(columns={"f": "JiraID"})
cs["JiraID"] = cs["JiraID"].astype(int)
m = cs.drop(columns=["ID"]).merge(sp[["ID", "Repository_ID", "JiraID", "Complete_Date", "Start_Date"]], on=["Repository_ID", "JiraID"])
m["off_h"] = (m["Creation_Date"] - m["Complete_Date"]).dt.total_seconds() / 3600
m = m[m["off_h"].abs() <= 24]
# per sprint: take the densest burst (mode of offset rounded to 0.05 h)
def burst(g):
    r = (g["off_h"] / 0.05).round() * 0.05
    mode = r.value_counts().idxmax()
    return pd.Series({"offset_h": float(g.loc[(r - mode).abs() <= 0.05, "off_h"].median()), "n_entries": len(g),
                      "burst_size": int(((r - mode).abs() <= 0.05).sum())})
off = m.groupby("ID").apply(burst, include_groups=False).reset_index()
off = off[off["burst_size"] >= 2]
off["offset_rounded_h"] = off["offset_h"].round()
off.to_parquet(P("data", "processed", "sprint_clock_offset.parquet"), index=False)
spx = sp.merge(off, on="ID", how="left")
rep = {"sprints": len(sp), "sprints_with_carryover_burst": int(off.shape[0]),
       "offset_rounded_h_distribution": off["offset_rounded_h"].value_counts().sort_index().astype(int).to_dict(),
       "share_abs_offset_le_0p1h": float((off["offset_h"].abs() <= 0.1).mean()),
       "share_abs_offset_le_1p1h": float((off["offset_h"].abs() <= 1.1).mean()),
       "by_repository_share_aligned_0p1h": spx.dropna(subset=["offset_h"]).groupby("Repository_ID")["offset_h"].apply(lambda x: round(float((x.abs() <= 0.1).mean()), 3)).to_dict(),
       "by_repository_median_offset_h": spx.dropna(subset=["offset_h"]).groupby("Repository_ID")["offset_h"].median().round(2).to_dict()}
with open(P("logs", "03b_clock_alignment.json"), "w") as f:
    json.dump(rep, f, indent=2, default=str)
print(json.dumps(rep, indent=2, default=str))
