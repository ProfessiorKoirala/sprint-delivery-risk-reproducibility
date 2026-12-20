"""18_external_snapshot_check.py
Independent check of TAWOS-derived data against the live public ASF Jira (exports saved by the author on
2026-12-16; see 17). The exports carry the issue's CURRENT field values (2026) and day-level dates, but no
change history. Three checks:
  A. Sprint content: issues returned by the Jira search "Sprint = Mesosphere Sprint 57" vs issues whose final
     (last logged) TAWOS sprint set contains that sprint.
  B. Field agreement for every exported issue present in TAWOS: final sprint list, story points, type,
     priority, resolution, created day, resolved day.
  C. Minute-level timing for MESOS-6905, read from the author's screenshot of its History tab
     (times displayed in UTC: the export footer reports UTC and the resolution entry 08:23 follows a
     commit at 10:21 GMT+2 = 08:21 UTC). Compared with the TAWOS change log and the reconstruction.
Output: logs/18_external_snapshot_check.json, outputs/tables/T_external_snapshot_check.csv
"""
import json, os
import numpy as np, pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
J = pd.read_csv(P("data", "external", "jira_export_issues.csv"), parse_dates=["created_day", "resolved_day"])
iss = pd.read_parquet(P("data", "processed", "extract_issue.parquet"))
spr_all = pd.read_parquet(P("data", "processed", "extract_sprint.parquet")).sort_values("ID").drop_duplicates(["Repository_ID", "JiraID"])
mi = pd.read_parquet(P("data", "processed", "membership_intervals.parquet"))
cs = pd.read_parquet(P("data", "processed", "extract_chg_sprint.parquet"))
pairs = pd.read_parquet(P("data", "processed", "pairs.parquet"))
spr_clean = pd.read_parquet(P("data", "processed", "sprints_clean.parquet")).set_index("ID")
off = pd.read_parquet(P("data", "processed", "sprint_clock_offset.parquet")).set_index("ID")["offset_h"]

repo_mesos = int(iss.loc[iss["Issue_Key"].str.startswith("MESOS-"), "Repository_ID"].mode()[0])
name_of = spr_all[spr_all.Repository_ID == repo_mesos].set_index("JiraID")["Name"]
mi = mi[mi["Repository_ID"] == repo_mesos]   # sprint ids are unique only within a Jira instance
final = mi[mi["exit"] == mi["exit"].max()]
final_names = final.groupby("Issue_ID")["JiraID"].apply(lambda s: sorted({str(name_of.get(j, f"id{j}")) for j in s}))
T = iss.set_index("Issue_Key")
R = {"exports_parsed_issues": int(len(J)), "export_generated": "2026-12-16 (ASF Jira 10.3.26)",
     "tawos_snapshot_note": "TAWOS was mined c. 2020; Jira values may have been edited after that"}

# ---------- A. Sprint 57 content ----------
import re as _re
from bs4 import BeautifulSoup as _BS
_f = [f for f in os.listdir(P("data", "external", "jira_exports_2026-12-16")) if "07_56_19" in f][0]
_t = _BS(open(P("data", "external", "jira_exports_2026-12-16", _f), encoding="utf-8").read(), "html.parser").get_text("\n", strip=True)
jira_set = set(_re.findall(r"\n\[(MESOS-\d+)\]\n", "\n" + _t))
jid57 = [j for j, n in name_of.items() if n == "Mesosphere Sprint 57"]
ids57 = set(final[final["JiraID"].isin(jid57)]["Issue_ID"]) | set(mi[mi["JiraID"].isin(jid57)]["Issue_ID"])
key_of = iss.set_index("Issue_ID")["Issue_Key"]
tawos_final = {key_of[i] for i in final[final["JiraID"].isin(jid57)]["Issue_ID"]}
tawos_ever = {key_of[i] for i in ids57}
R["A_sprint57"] = {"jira_search_issues": len(jira_set), "tawos_final_members": len(tawos_final), "tawos_ever_members": len(tawos_ever),
                   "in_both_final": len(jira_set & tawos_final), "jira_only": sorted(jira_set - tawos_ever),
                   "tawos_final_only": sorted(tawos_final - jira_set)}
# sprint-level reconstruction for Sprint 57 (for the record)
sid = [i for i in spr_clean.index if spr_clean.loc[i, "Repository_ID"] == repo_mesos and spr_clean.loc[i, "Name"] == "Mesosphere Sprint 57"]
if sid:
    p57 = pairs[pairs.sprint_dbid == sid[0]]
    R["A_sprint57"]["reconstruction"] = {"committed": int(p57.committed.sum()), "added_after_start": int(p57.added.sum()),
        "start_raw": str(spr_clean.loc[sid[0], "Start_Date"]), "complete_raw": str(spr_clean.loc[sid[0], "Complete_Date"]),
        "clock_offset_h": (float(off[sid[0]]) if sid[0] in off.index else None)}

# ---------- B. field agreement ----------
rows = []
for _, j in J.iterrows():
    if j["issue_key"] not in T.index: continue
    t = T.loc[j["issue_key"]]
    if isinstance(t, pd.DataFrame): t = t.iloc[0]
    r = {"issue_key": j["issue_key"]}
    r["created_day_agree"] = bool(pd.Timestamp(t["Creation_Date"]).normalize() == j["created_day"]) if pd.notna(j["created_day"]) else None
    r["resolved_day_agree"] = (bool(pd.notna(t["Resolution_Date"]) and pd.Timestamp(t["Resolution_Date"]).normalize() == j["resolved_day"])
                               if pd.notna(j["resolved_day"]) else None)
    r["type_agree"] = (str(t["Type"]) == str(j["type"])) if pd.notna(j["type"]) else None
    r["priority_agree"] = (str(t["Priority"]) == str(j["priority"])) if pd.notna(j["priority"]) else None
    jr = None if j["resolution"] in (None, "Unresolved") or pd.isna(j["resolution"]) else j["resolution"]
    r["resolution_agree"] = (str(t["Resolution"]) if pd.notna(t["Resolution"]) else None) == jr
    jsp = j["story_points"]; tsp = t["Story_Point"]
    r["story_points_agree"] = (bool(np.isclose(jsp, tsp)) if pd.notna(jsp) and pd.notna(tsp) else (pd.isna(jsp) and pd.isna(tsp)))
    js = sorted(x.strip() for x in str(j["sprint"]).split(",") if x.strip()) if pd.notna(j["sprint"]) else []
    ts = final_names.get(t["Issue_ID"], [])
    r["sprint_list_agree"] = js == ts
    r["jira_sprints"] = "; ".join(js); r["tawos_final_sprints"] = "; ".join(ts)
    rows.append(r)
B = pd.DataFrame(rows)
B.to_csv(P("outputs", "tables", "T_external_snapshot_check.csv"), index=False)
R["B_field_agreement"] = {"issues_in_both": int(len(B)), **{c: {"n": int(B[c].notna().sum()), "agree_rate": float(B[c].dropna().astype(bool).mean())}
                          for c in ["created_day_agree", "resolved_day_agree", "type_agree", "priority_agree", "resolution_agree",
                                    "story_points_agree", "sprint_list_agree"] if B[c].notna().sum()}}
withsp = B[(B["jira_sprints"] != "") | (B["tawos_final_sprints"] != "")]
mm = withsp[~withsp["sprint_list_agree"]]
unresolved_name = mm["tawos_final_sprints"].str.contains(r"\bid\d+")
cnt_equal = mm.apply(lambda r: len([x for x in r["jira_sprints"].split("; ") if x]) == len([x for x in r["tawos_final_sprints"].split("; ") if x]), axis=1)
R["B_sprint_mismatch_explained"] = {"mismatches": int(len(mm)), "tawos_sprint_missing_from_Sprint_table_same_count": int((unresolved_name & cnt_equal).sum()),
                                    "genuine": mm.loc[~(unresolved_name & cnt_equal), ["issue_key", "jira_sprints", "tawos_final_sprints"]].to_dict("records")}
cd = B[B["created_day_agree"] == False]["issue_key"]
ct = T.loc[cd, "Creation_Date"]
R["B_created_day_mismatch_explained"] = {"mismatches": int(len(cd)), "tawos_hour_is_00": int((ct.dt.hour == 0).sum()),
    "months": ct.dt.month.value_counts().sort_index().to_dict(),
    "interpretation": "TAWOS timestamps 00:00-00:59 fall on the previous UTC day: TAWOS is one hour ahead of Jira's UTC display in these (Mar-Oct) months, consistent with UK local time (BST)"}
R["B_field_agreement"]["sprint_list_agree_among_issues_with_any_sprint"] = {"n": int(len(withsp)), "agree_rate": float(withsp["sprint_list_agree"].mean())}

# ---------- C. MESOS-6905 minute-level timing ----------
k = "MESOS-6905"; iid = int(T.loc[k, "Issue_ID"])
log = cs[cs.Issue_ID == iid].sort_values("Creation_Date")
screenshot = {"sprint_set_utc": "2017-05-11 10:26", "assignee_set_utc": "2017-05-11 10:25", "status_accepted_utc": "2017-05-16 16:25",
              "in_progress_utc": "2017-05-19 10:15", "reviewable_utc": "2017-05-19 10:16", "resolved_fixed_utc": "2017-05-22 08:23",
              "story_points_in_history": "no change logged (current value 3)", "source": "author screenshot of History tab, 2026-12-16"}
pr = pairs[pairs.Issue_ID == iid].merge(spr_clean[["Name", "Start_Date", "Complete_Date"]], left_on="sprint_dbid", right_index=True)
R["C_MESOS_6905"] = {"jira_history": screenshot,
    "tawos_sprint_changelog": [{"ts": str(a), "from": b, "to": c} for a, b, c in zip(log.Creation_Date, log.From_String, log.To_String)],
    "tawos_resolution_date": str(T.loc[k, "Resolution_Date"]), "tawos_story_points": float(T.loc[k, "Story_Point"]),
    "reconstruction": [{"sprint": r.Name, "start_raw": str(r.Start_Date), "t0_corrected": str(r.t0), "tc_corrected": str(r.tc),
                        "offset_h": (float(off[r.sprint_dbid]) if r.sprint_dbid in off.index else None),
                        "class": "committed" if r.committed else ("added" if r.added else "other"), "completed": bool(r.completed),
                        "sp_t0": (None if pd.isna(r.sp_t0) else float(r.sp_t0))} for r in pr.itertuples()]}
samp = pd.read_csv(P("outputs", "validation", "sample_issues.csv"))
R["D_validation_sample_coverage"] = {"sample_issues": int(len(samp)), "in_exports": int(samp["issue_key"].isin(J["issue_key"]).sum()),
    "sample_sprints_with_any_issue_in_exports": int(samp[samp["issue_key"].isin(J["issue_key"])]["sample_no"].nunique()),
    "mesos_issues_in_sample": int(samp["issue_key"].str.startswith("MESOS-").sum())}
json.dump(R, open(P("logs", "18_external_snapshot_check.json"), "w"), indent=1, default=str)
print(json.dumps(R, indent=1, default=str)[:6000])
