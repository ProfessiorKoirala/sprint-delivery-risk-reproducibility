"""22_claim_check.py  Recomputes key manuscript claims from an outputs tree and checks the manuscript text.
Usage: python 22_claim_check.py <research_project dir> <manuscript.txt> <out.csv>
Each claim: (id, description, value computed from files, string expected in manuscript).
"""
import json, os, sys, re
import numpy as np, pandas as pd

R = sys.argv[1]; TXT = open(sys.argv[2]).read(); OUT = sys.argv[3]
P = lambda *a: os.path.join(R, *a)
lj = lambda n: json.load(open(P("logs", n)))
T = lambda n: pd.read_csv(P("outputs", "tables", n))
f3 = lambda x: f"{x:.3f}"; f1p = lambda x: f"{100 * x:.1f}%"; f2 = lambda x: f"{x:.2f}"
txt = TXT.replace("\u2212", "-").replace("–", "-").replace(",", "")
claims = []
def C(cid, desc, val, s):
    claims.append({"id": cid, "claim": desc, "value_from_files": val, "expected_text": s,
                   "in_manuscript": s.replace("\u2212", "-").replace("–", "-").replace(",", "") in txt})

# ---- sample / reconstruction
c3 = lj("03_cleaning.json"); c4 = lj("04_outcome.json"); cb = lj("03b_clock_alignment.json")
F = pd.read_parquet(P("data", "processed", "features.parquet"))
C("n_sprints", "analysis sprints", len(F), f"{len(F):,}")
C("n_projects", "projects", F.modal_project.nunique(), f"{F.modal_project.nunique()} projects")
C("dedup", "unique sprints after dedup", c3["sprint_rows_after_dedup_repo_jiraid"], f"{c3['sprint_rows_after_dedup_repo_jiraid']:,}")
C("eligible", "eligible sprints", c3["sprints_after_stage1"], f"{c3['sprints_after_stage1']:,}")
C("chain", "sprint chain break rate", c3["sprint_changelog"]["chain_break_rate"], f"{100*c3['sprint_changelog']['chain_break_rate']:.2f}%")
C("final_cons", "final sprint consistency", c3["sprint_changelog"]["final_sprint_consistency_rate"], f"{100*c3['sprint_changelog']['final_sprint_consistency_rate']:.2f}%")
C("sp_cons", "SP last=final", c3["story_point_changelog"]["last_logged_equals_final_rate"], f"{100*c3['story_point_changelog']['last_logged_equals_final_rate']:.2f}%")
C("res_cons", "resolution last=final", c3["resolution_changelog"]["last_logged_equals_final_rate"], f"{100*c3['resolution_changelog']['last_logged_equals_final_rate']:.2f}%")
C("burst_n", "sprints with burst", cb["sprints_with_carryover_burst"], f"{cb['sprints_with_carryover_burst']:,}")
C("aligned", "aligned within 0.1h", cb["share_abs_offset_le_0p1h"], f1p(cb["share_abs_offset_le_0p1h"]))
C("aligned11", "aligned within 1.1h", cb["share_abs_offset_le_1p1h"], f1p(cb["share_abs_offset_le_1p1h"]))
od = {float(k): v for k, v in cb["offset_rounded_h_distribution"].items()}
C("off0", "offset 0h count", od.get(0.0, 0) + od.get(-0.0, 0), f"{int(od.get(0.0,0)):,}")
C("off1", "offset +1h count", od.get(1.0), f"{int(od.get(1.0)):,}")
C("off67", "offset -6/-7 count", od.get(-6.0, 0) + od.get(-7.0, 0), f"{int(od.get(-6.0,0)+od.get(-7.0,0))}")
ext = lj("04b_external_crosscheck.json")["ALL"]
C("ext_n", "matched sprints", ext["matched_sprints"], f"{ext['matched_sprints']}")
C("ext_exact", "issue exact", ext["issue_count_exact_match"], f1p(ext["issue_count_exact_match"]))
C("ext_rho", "issue rho", ext["issue_count_spearman"], f"{ext['issue_count_spearman']:.2f}")
C("ext_sp_rho", "sp rho", ext["sp_spearman"], f"{ext['sp_spearman']:.2f}")
C("ext_sp_exact", "sp exact", ext["sp_exact_match"], f1p(ext["sp_exact_match"]))
C("prevA", "Outcome A prevalence", F.underachieved.mean(), f1p(F.underachieved.mean()))
C("prevB", "Outcome B prevalence", (F.completion_ratio < 0.5).mean(), f1p((F.completion_ratio < 0.5).mean()))
C("med_ratio", "median completion ratio", F.completion_ratio.median(), f3(F.completion_ratio.median()))
C("zero", "zero completion share", (F.completion_ratio == 0).mean(), f1p((F.completion_ratio == 0).mean()))
C("full", "full completion share", (F.completion_ratio >= 1).mean(), f1p((F.completion_ratio >= 1).mean()))
# ---- leakage audit
la = lj("06_leakage_audit.json")
C("sp_diff", "SP t0 != final", la["temporal_leakage_issue_level"]["sp_at_start_differs_from_final_pct"], f"{la['temporal_leakage_issue_level']['sp_at_start_differs_from_final_pct']:.1f}%")
C("type_diff", "type t0 != final", la["temporal_leakage_issue_level"]["type_at_start_differs_from_final_pct"], f"{la['temporal_leakage_issue_level']['type_at_start_differs_from_final_pct']:.1f}%")
C("prio_diff", "priority t0 != final", la["temporal_leakage_issue_level"]["priority_at_start_differs_from_final_pct"], f"{la['temporal_leakage_issue_level']['priority_at_start_differs_from_final_pct']:.1f}%")
C("added_any", "sprints with added issues", la["scope_change_sprint_level"]["sprints_with_any_added_issue_pct"], f"{la['scope_change_sprint_level']['sprints_with_any_added_issue_pct']:.1f}%")
C("added_pct", "added as % committed", la["scope_change_sprint_level"]["added_issues_as_pct_of_committed_total"], f"{la['scope_change_sprint_level']['added_issues_as_pct_of_committed_total']:.1f}%")
C("final_sp_ne", "sprints final SP != start", la["scope_change_sprint_level"]["sprints_final_sp_ne_start_sp_pct"], f"{la['scope_change_sprint_level']['sprints_final_sp_ne_start_sp_pct']:.1f}%")
# ---- Outcome A main
S = T("T_main_performance.csv")
def row(sch, fs, m): return S[(S.scheme == sch) & (S.feature_set == fs) & (S.model == m)].iloc[0]
for sch, fs, m, cols in [("temporal", "strict", "logreg", ["roc_auc", "brier", "brier_skill_vs_train_prior", "calib_intercept", "calib_slope"]),
                         ("temporal", "size_only", "logreg", ["roc_auc", "calib_intercept", "calib_slope"]),
                         ("temporal", "history", "persistence", ["roc_auc"]), ("temporal", "retrospective", "logreg", ["roc_auc", "brier"]),
                         ("temporal", "strict", "hist_gb", ["roc_auc"]), ("temporal", "strict", "random_forest", ["roc_auc"]),
                         ("random_cv", "strict", "logreg", ["roc_auc"]), ("random_cv", "size_only", "logreg", ["roc_auc"]),
                         ("random_cv", "retrospective", "logreg", ["roc_auc"]), ("lopo", "strict", "logreg", ["roc_auc"]),
                         ("loro", "strict", "logreg", ["roc_auc"]), ("lopo", "retrospective", "hist_gb", ["roc_auc"])]:
    r = row(sch, fs, m)
    for c in cols: C(f"A_{sch}_{fs}_{m}_{c}", f"A {sch} {fs} {m} {c}", r[c], f3(r[c]))
R12 = lj("12_results.json")
ci = R12["temporal_bootstrap_ci"]["strict|logreg"]["roc_auc"]; C("A_ci", "A strict LR AUC CI", ci, f"{ci[0]:.3f}-{ci[1]:.3f}")
for k, v in R12["temporal_paired_auc_differences"].items():
    C(f"A_diff_{k}", f"A paired diff {k}", v["mean_diff"], f"{v['mean_diff']:+.3f}")
WP = T("T_temporal_within_project_auc.csv")
for fs, m in [("strict", "logreg"), ("size_only", "logreg"), ("history", "persistence"), ("retrospective", "logreg")]:
    v = WP[(WP.feature_set == fs) & (WP.model == m)].mean_within_project_auc.iloc[0]; C(f"A_wp_{fs}", f"A within-project {fs}", v, f3(v))
d13 = lj("13_within_project_diff.json")
for k, v in d13.items(): C(f"A_wpdiff_{k}", f"A within diff {k}", v["mean_diff"], f"{v['mean_diff']:+.3f}" if v["mean_diff"] >= 0 else f"{v['mean_diff']:.3f}")
C("A_lopo_mean", "A LOPO mean per-project strict LR", [x for x in R12["lopo_summary"] if x["feature_set"] == "strict" and x["model"] == "logreg"][0]["mean_auc"],
  f3([x for x in R12["lopo_summary"] if x["feature_set"] == "strict" and x["model"] == "logreg"][0]["mean_auc"]))
C("coef_rho", "coef rank stability", R12["coef_rank_stability_spearman"]["mean"], f3(R12["coef_rank_stability_spearman"]["mean"]))
# ---- Outcome B
CP = T("T_coprimary_performance.csv"); J14 = lj("14_coprimary.json")
def rb(sch, fs, m): return CP[(CP.scheme == sch) & (CP.feature_set == fs) & (CP.model == m)].iloc[0]
for sch, fs, m, cols in [("temporal", "strict", "logreg", ["roc_auc", "brier", "calib_intercept", "calib_slope"]),
                         ("temporal", "history", "persistence", ["roc_auc"]), ("temporal", "size_only", "logreg", ["roc_auc"]),
                         ("temporal", "retrospective", "logreg", ["roc_auc"]), ("temporal", "retrospective", "hist_gb", ["roc_auc"]),
                         ("random_cv", "strict", "logreg", ["roc_auc"]), ("lopo", "strict", "logreg", ["roc_auc"]),
                         ("lopo", "history", "persistence", ["roc_auc"]), ("loro", "strict", "logreg", ["roc_auc"])]:
    r = rb(sch, fs, m)
    for c in cols: C(f"B_{sch}_{fs}_{m}_{c}", f"B {sch} {fs} {m} {c}", r[c], f3(r[c]))
for k, v in J14["temporal_paired_auc_differences"].items():
    C(f"B_diff_{k}", f"B paired diff {k}", v["mean_diff"], (f"{v['mean_diff']:+.3f}" if v["mean_diff"] >= 0 else f"{v['mean_diff']:.3f}"))
for k, v in J14["within_project_mean_auc"].items():
    if k in ("strict|logreg", "size_only|logreg", "history|persistence", "retrospective|logreg"): C(f"B_wp_{k}", f"B within {k}", v["mean"], f3(v["mean"]))
for k, v in J14["within_project_differences"].items():
    if k.startswith("strict|logreg") or k.startswith("retrospective|logreg"):
        C(f"B_wpdiff_{k}", f"B within diff {k}", v["mean_diff"], f"{v['mean_diff']:+.3f}")
lp = [x for x in J14["lopo_per_project"] if x["feature_set"] == "strict" and x["model"] == "logreg"][0]
C("B_lopo_mean", "B LOPO mean per-project strict LR", lp["mean_auc"], f3(lp["mean_auc"]))
# ---- calibration
CA = T("T_calibration.csv"); r = CA[(CA.feature_set == "strict") & (CA.model == "logreg") & (CA.method == "platt")].iloc[0]
C("A_platt_citl", "A Platt CITL", r.calib_intercept, f3(r.calib_intercept))
CB = T("T_coprimary_calibration.csv"); r = CB[CB.method == "platt"].iloc[0]
C("B_platt_citl", "B Platt CITL", r.calib_intercept, f3(r.calib_intercept))
# ---- external snapshot / planning window
E = lj("18_external_snapshot_check.json")
C("ext_issues", "issues in both", E["B_field_agreement"]["issues_in_both"], f"{E['B_field_agreement']['issues_in_both']:,}")
C("ext_sprintlist", "sprint list agreement", E["B_field_agreement"]["sprint_list_agree_among_issues_with_any_sprint"]["agree_rate"],
  f1p(E["B_field_agreement"]["sprint_list_agree_among_issues_with_any_sprint"]["agree_rate"]))
C("ext_created", "created day agreement", E["B_field_agreement"]["created_day_agree"]["agree_rate"], f1p(E["B_field_agreement"]["created_day_agree"]["agree_rate"]))
C("ext_s57", "Sprint 57 jira count", E["A_sprint57"]["jira_search_issues"], f"{E['A_sprint57']['jira_search_issues']} issues")
PW = T("T_planning_window_sensitivity.csv")
for o, fs in [("underachieved", "strict"), ("under_ratio_lt_0p5", "strict")]:
    r = PW[(PW.outcome == o) & (PW.feature_set == fs)].iloc[0]; C(f"PW_{o}_{fs}", f"24h window {o} {fs} AUC", r.roc_auc, f3(r.roc_auc))
J19 = lj("19_planning_window.json")
C("PW_n", "24h eligible sprints", J19["sprints"], f"{J19['sprints']:,}")
D = pd.DataFrame(claims); D.to_csv(OUT, index=False)
print("claims:", len(D), " found in manuscript:", int(D.in_manuscript.sum()))
print(D[~D.in_manuscript][["id", "value_from_files", "expected_text"]].to_string())
