"""03_data_cleaning.py
Sprint de-duplication and eligibility filtering, plus per-issue state timelines rebuilt from the
change log (sprint membership, story points, resolution). Writes:
  data/processed/sprints_clean.parquet        one row per unique sprint (repository, JiraID)
  data/processed/membership_intervals.parquet (issue, sprint) membership intervals
  logs/03_cleaning.json                       every exclusion with counts and change-log consistency checks

Key Jira behaviour handled: a field value set when the issue is created is NOT logged; the first
logged change's From value therefore gives the value held since creation.
"""
import json, os
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
rd = lambda n: pd.read_parquet(P("data", "processed", f"extract_{n}.parquet"))
log = {}

# ---------------- sprints ----------------
s = rd("sprint")
log["sprint_rows_raw"] = len(s)
s = s.sort_values("ID")
s_d = s.drop_duplicates(["Repository_ID", "JiraID"], keep="first").copy()
log["sprint_rows_after_dedup_repo_jiraid"] = len(s_d)
log["dedup_note"] = ("Rows sharing (Repository_ID, JiraID) are one Jira sprint listed under several projects; "
                     "conflicting rows differ by exactly 1 h (timezone artefact). Kept lowest DB ID.")
# record list of projects attached to each sprint
proj_lists = s.groupby(["Repository_ID", "JiraID"])["Project_ID"].apply(lambda x: sorted(set(x))).rename("sprint_projects")
s_d = s_d.merge(proj_lists, left_on=["Repository_ID", "JiraID"], right_index=True)

excl = {}
m = s_d["State"] != "CLOSED"; excl["not_closed"] = int(m.sum()); s_d = s_d[~m]
m = s_d["Start_Date"].isna() | s_d["Complete_Date"].isna(); excl["missing_start_or_complete"] = int(m.sum()); s_d = s_d[~m]
dur = (s_d["Complete_Date"] - s_d["Start_Date"]).dt.total_seconds() / 86400
m = (dur < 1) | (dur > 60); excl["duration_outside_1_to_60_days"] = int(m.sum()); s_d = s_d[~m]
s_d["duration_days"] = (s_d["Complete_Date"] - s_d["Start_Date"]).dt.total_seconds() / 86400
s_d["planned_days"] = (s_d["End_Date"] - s_d["Start_Date"]).dt.total_seconds() / 86400
log["sprint_exclusions_stage1"] = excl
log["sprints_after_stage1"] = len(s_d)
s_d.to_parquet(P("data", "processed", "sprints_clean.parquet"), index=False)

# ---------------- issues ----------------
iss = rd("issue")
sp_all = rd("sprint")
dbid_to_key = sp_all.set_index("ID")[["Repository_ID", "JiraID"]]
iss = iss.merge(dbid_to_key.rename(columns={"JiraID": "final_sprint_jiraid", "Repository_ID": "_r"}),
                left_on="Sprint_ID", right_index=True, how="left").drop(columns="_r")


def parse_set(v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip() == "":
        return frozenset()
    out = set()
    for t in str(v).split(","):
        t = t.strip()
        if t:
            try:
                out.add(int(t))
            except ValueError:
                pass
    return frozenset(out)


cs = rd("chg_sprint").sort_values(["Issue_ID", "Creation_Date", "ID"])
cs["f"] = cs["From_Value"].map(parse_set)
cs["t"] = cs["To_Value"].map(parse_set)

created = iss.set_index("Issue_ID")["Creation_Date"]
final_key = iss.set_index("Issue_ID")["final_sprint_jiraid"]
repo_of = iss.set_index("Issue_ID")["Repository_ID"]

rows = []
chain_breaks = 0; chain_total = 0
final_match = 0; final_checked = 0; final_mismatch_ids = []
for iid, g in cs.groupby("Issue_ID", sort=False):
    c0 = created.get(iid, pd.NaT)
    states = [(c0, g["f"].iloc[0])]
    prev_to = g["f"].iloc[0]
    for f, t, ts in zip(g["f"], g["t"], g["Creation_Date"]):
        chain_total += 1
        if f != prev_to:
            chain_breaks += 1
        states.append((ts, t)); prev_to = t
    fk = final_key.get(iid, np.nan)
    if not pd.isna(fk):
        final_checked += 1
        if int(fk) in states[-1][1]:
            final_match += 1
        else:
            final_mismatch_ids.append(iid)
    # convert to intervals per sprint
    open_ = {}
    for k, (ts, st) in enumerate(states):
        for j in st - set(open_):
            open_[j] = ts
        for j in [j for j in open_ if j not in st]:
            rows.append((iid, j, open_.pop(j), ts))
    for j, ts in open_.items():
        rows.append((iid, j, ts, pd.Timestamp.max))

# issues with a final sprint but no sprint change log: member since creation
no_log = iss[iss["final_sprint_jiraid"].notna() & ~iss["Issue_ID"].isin(cs["Issue_ID"].unique())]
for iid, j, c0 in zip(no_log["Issue_ID"], no_log["final_sprint_jiraid"], no_log["Creation_Date"]):
    rows.append((iid, int(j), c0, pd.Timestamp.max))

mi = pd.DataFrame(rows, columns=["Issue_ID", "JiraID", "enter", "exit"])
mi["Repository_ID"] = mi["Issue_ID"].map(repo_of)
mi.to_parquet(P("data", "processed", "membership_intervals.parquet"), index=False)

log["sprint_changelog"] = {
    "issues_with_sprint_changelog": int(cs["Issue_ID"].nunique()),
    "transitions": chain_total,
    "chain_breaks_from_ne_previous_to": chain_breaks,
    "chain_break_rate": chain_breaks / max(chain_total, 1),
    "issues_final_sprint_checked": final_checked,
    "final_sprint_in_last_logged_state": final_match,
    "final_sprint_consistency_rate": final_match / max(final_checked, 1),
    "issues_with_final_sprint_and_no_sprint_log": int(len(no_log)),
    "issues_with_sprint_log_but_no_final_sprint_id": int(len(set(cs["Issue_ID"]) - set(iss.loc[iss.final_sprint_jiraid.notna(), "Issue_ID"]))),
    "membership_intervals": int(len(mi)),
}

# ---------------- story points & resolution consistency ----------------
csp = rd("chg_sp").sort_values(["Issue_ID", "Creation_Date", "ID"])
last_sp = csp.groupby("Issue_ID")["To_String"].last()
fin_sp = iss.set_index("Issue_ID")["Story_Point"]
j = pd.DataFrame({"last": pd.to_numeric(last_sp, errors="coerce"), "final": fin_sp.reindex(last_sp.index)})
ok = (j["last"].isna() & j["final"].isna()) | (np.isclose(j["last"].fillna(-1), j["final"].fillna(-2)))
spb = csp.groupby("Issue_ID").apply(lambda g: int((g["From_String"].iloc[1:].values != g["To_String"].iloc[:-1].values).sum()), include_groups=False)
log["story_point_changelog"] = {"issues": int(len(last_sp)), "last_logged_equals_final_rate": float(ok.mean()),
                                "chain_breaks": int(spb.sum()), "transitions": int(len(csp))}
cr = rd("chg_res").sort_values(["Issue_ID", "Creation_Date", "ID"])
last_res = cr.groupby("Issue_ID")["To_String"].last()
fin_res = iss.set_index("Issue_ID")["Resolution"].reindex(last_res.index)
okr = (last_res.isna() & fin_res.isna()) | (last_res.fillna("~") == fin_res.fillna("~"))
log["resolution_changelog"] = {"issues": int(len(last_res)), "last_logged_equals_final_rate": float(okr.mean())}

with open(P("logs", "03_cleaning.json"), "w") as f:
    json.dump(log, f, indent=2, default=str)
print(json.dumps(log, indent=2, default=str))
