"""04b_external_crosscheck.py
External validity check of the sprint-start reconstruction.
Compares this study's reconstructed start-of-sprint scope with the independently mined values in
Choetkiertikul et al. (2018) public dataset (github.com/morakotch/datasets, 'agile sprints/IEEE TSE2017',
files *_iteration_0.csv: no_issue_starttime, vel_starttime). Sprints are matched on
(TAWOS repository, Jira sprint id) AND identical sprint name.
Usage: python 04b_external_crosscheck.py <path-to-cloned-datasets-repo>
"""
import json, os, sys
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
ext = os.path.join(sys.argv[1], "agile sprints", "IEEE TSE2017", "dataset")
REPO = {"Spring": ("Spring", "spring"), "MongoDB": ("MongoDB", "mongodb"), "JIRA": ("Atlassian", "jira"), "Apache": ("Apache", "apache")}

proj = pd.read_parquet(P("data", "processed", "extract_project.parquet"))
repo_id = proj.drop_duplicates("Repository").set_index("Repository")["Repository_ID"]
sprints = pd.read_parquet(P("data", "processed", "extract_sprint.parquet")).sort_values("ID").drop_duplicates(["Repository_ID", "JiraID"])
SUF = sys.argv[2] if len(sys.argv) > 2 else ""
pairs = pd.read_parquet(P("data", "processed", f"pairs{SUF}.parquet"))
pairs["sp0"] = pairs["sp_t0"].fillna(0)
mine = pairs[pairs["in_at_t0"]].groupby("sprint_dbid").agg(n_in_t0=("Issue_ID", "size"), sp_in_t0=("sp0", "sum")).reset_index()
clean = pd.read_parquet(P("data", "processed", "sprints_clean.parquet"))[["ID", "Repository_ID", "JiraID", "Name"]]
mine = clean.merge(mine, left_on="ID", right_on="sprint_dbid", how="left").fillna({"n_in_t0": 0, "sp_in_t0": 0})

rows = []
for fam, (repo, pre) in REPO.items():
    d = pd.read_csv(os.path.join(ext, fam, f"{pre}_iteration_0.csv"), on_bad_lines="skip", encoding="latin-1")
    d = d.drop_duplicates(["sprintid"])  # same sprint on several boards
    d["Repository_ID"] = repo_id[repo]
    m = d.merge(mine, left_on=["Repository_ID", "sprintid"], right_on=["Repository_ID", "JiraID"], how="inner")
    m = m[m["name"].astype(str).str.strip() == m["Name"].astype(str).str.strip()]
    m["family"] = fam
    rows.append(m[["family", "sprintid", "name", "no_issue_starttime", "vel_starttime", "n_in_t0", "sp_in_t0"]])
cmp = pd.concat(rows)
cmp.to_csv(P("outputs", "tables", f"external_crosscheck_choetkiertikul{SUF}.csv"), index=False)
res = {}
for fam, g in list(cmp.groupby("family")) + [("ALL", cmp)]:
    res[fam] = {
        "matched_sprints": int(len(g)),
        "issue_count_exact_match": float((g["no_issue_starttime"] == g["n_in_t0"]).mean()),
        "issue_count_within_1": float(((g["no_issue_starttime"] - g["n_in_t0"]).abs() <= 1).mean()),
        "issue_count_spearman": float(g[["no_issue_starttime", "n_in_t0"]].corr("spearman").iloc[0, 1]),
        "sp_exact_match": float(np.isclose(g["vel_starttime"], g["sp_in_t0"]).mean()),
        "sp_within_10pct": float(((g["vel_starttime"] - g["sp_in_t0"]).abs() <= 0.1 * g["vel_starttime"].abs().clip(lower=1)).mean()),
        "sp_spearman": float(g[["vel_starttime", "sp_in_t0"]].corr("spearman").iloc[0, 1]),
    }
with open(P("logs", f"04b_external_crosscheck{SUF}.json"), "w") as f:
    json.dump(res, f, indent=2)
print(json.dumps(res, indent=2))
