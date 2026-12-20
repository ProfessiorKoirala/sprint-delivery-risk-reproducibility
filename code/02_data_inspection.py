"""02_data_inspection.py
Exports the tables needed for sprint reconstruction from the loaded TAWOS MariaDB database into
parquet (data/processed/extract_*.parquet; read-only extracts, raw dump untouched) and writes an
inspection report (logs/02_inspection.json).
"""
import json, os
import numpy as np
import pandas as pd
import pymysql

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PROC = os.path.join(ROOT, "data", "processed")
LOGS = os.path.join(ROOT, "logs")
os.makedirs(PROC, exist_ok=True); os.makedirs(LOGS, exist_ok=True)

conn = pymysql.connect(unix_socket="/run/mysqld/mysqld.sock", user="root", database="TAWOS")


def q(sql):
    return pd.read_sql(sql, conn)


tables = {
    "project": "SELECT p.ID Project_ID, p.Project_Key, p.Name, p.Repository_ID, r.Name Repository FROM Project p JOIN Repository r ON p.Repository_ID=r.ID",
    "sprint": "SELECT s.ID, s.JiraID, s.Name, s.State, s.Start_Date, s.End_Date, s.Activated_Date, s.Complete_Date, s.Project_ID, p.Repository_ID FROM Sprint s JOIN Project p ON s.Project_ID=p.ID",
    "issue": ("SELECT i.ID Issue_ID, i.Issue_Key, i.Type, i.Priority, i.Status, i.Resolution, i.Creation_Date, "
              "i.Estimation_Date, i.Resolution_Date, i.Story_Point, i.Story_Point_Changed_After_Estimation, "
              "i.Assignee_ID, i.Reporter_ID, i.Creator_ID, i.Project_ID, i.Sprint_ID, p.Repository_ID "
              "FROM Issue i JOIN Project p ON i.Project_ID=p.ID"),
    "chg_sprint": "SELECT ID, Issue_ID, From_Value, To_Value, From_String, To_String, Creation_Date FROM Change_Log WHERE Field='Sprint' AND Issue_ID IS NOT NULL",
    "chg_sp": "SELECT ID, Issue_ID, From_String, To_String, Creation_Date FROM Change_Log WHERE Field='Story Points' AND Issue_ID IS NOT NULL",
    "chg_res": "SELECT ID, Issue_ID, From_String, To_String, Creation_Date FROM Change_Log WHERE Field='resolution' AND Issue_ID IS NOT NULL",
    "chg_status": "SELECT ID, Issue_ID, From_String, To_String, Creation_Date FROM Change_Log WHERE Field='status' AND Issue_ID IS NOT NULL",
    "chg_assignee": "SELECT ID, Issue_ID, Creation_Date FROM Change_Log WHERE Field='assignee' AND Issue_ID IS NOT NULL",
    "chg_type": "SELECT ID, Issue_ID, From_String, To_String, Creation_Date FROM Change_Log WHERE Field='issuetype' AND Issue_ID IS NOT NULL",
    "chg_priority": "SELECT ID, Issue_ID, From_String, To_String, Creation_Date FROM Change_Log WHERE Field='priority' AND Issue_ID IS NOT NULL",
    "chg_comment_ts": "SELECT Issue_ID, Creation_Date FROM Comment WHERE Issue_ID IS NOT NULL",
}
dfs = {}
for name, sql in tables.items():
    df = q(sql)
    df.to_parquet(os.path.join(PROC, f"extract_{name}.parquet"), index=False)
    dfs[name] = df
    print(name, df.shape)

rep = {}
rep["row_counts"] = {k: int(len(v)) for k, v in dfs.items()}
rep["db_table_counts"] = {t: int(q(f"SELECT COUNT(*) c FROM `{t}`")["c"][0]) for t in
                          ["Repository", "Project", "Sprint", "Issue", "Change_Log", "Comment", "User"]}
s = dfs["sprint"]
rep["sprint_missing"] = {c: int(s[c].isna().sum()) for c in ["Start_Date", "End_Date", "Activated_Date", "Complete_Date"]}
rep["sprint_states"] = s["State"].value_counts().to_dict()
rep["sprint_rows"] = int(len(s))
rep["sprint_distinct_repo_jiraid"] = int(s[["Repository_ID", "JiraID"]].drop_duplicates().shape[0])
g = s.groupby(["Repository_ID", "JiraID"])
rep["sprint_repo_jiraid_with_multiple_project_rows"] = int((g.size() > 1).sum())
# are duplicated rows identical in dates?
dd = g[["Start_Date", "Complete_Date", "Name"]].nunique(dropna=False)
rep["shared_sprints_with_conflicting_dates_or_names"] = int(((dd > 1).any(axis=1)).sum())
cs = s.dropna(subset=["Start_Date", "Complete_Date"])
rep["sprints_complete_before_start"] = int((cs["Complete_Date"] < cs["Start_Date"]).sum())
dur = (cs["Complete_Date"] - cs["Start_Date"]).dt.total_seconds() / 86400
rep["sprint_duration_days_quantiles"] = {str(k): float(v) for k, v in dur.quantile([0, .05, .25, .5, .75, .95, 1]).items()}

i = dfs["issue"]
rep["issues_with_final_sprint_id"] = int(i["Sprint_ID"].notna().sum())
rep["issues_with_final_story_point"] = int(i["Story_Point"].notna().sum())
cs_ = dfs["chg_sprint"]
rep["sprint_changelog_rows"] = int(len(cs_))
rep["issues_with_sprint_changelog"] = int(cs_["Issue_ID"].nunique())
rep["sprint_changelog_multivalued_to"] = int(cs_["To_Value"].fillna("").str.contains(",").sum())
with open(os.path.join(LOGS, "02_inspection.json"), "w") as f:
    json.dump(rep, f, indent=2, default=str)
print(json.dumps(rep, indent=2, default=str))
