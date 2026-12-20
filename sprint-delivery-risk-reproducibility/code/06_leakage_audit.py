"""06_leakage_audit.py
Explicit leakage audit. Produces
  outputs/tables/T_leakage_audit.csv   feature | source field | timestamp basis | available at start? | class | univariate AUC
  logs/06_leakage_audit.json           temporal, duplicate and project-level leakage diagnostics
"""
import json, os
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
F = pd.read_parquet(P("data", "processed", "features.parquet"))
pairs = pd.read_parquet(P("data", "processed", "pairs.parquet"))

AUDIT = [
    # feature, source, timestamp basis, available?, class
    ("s_log_n_committed", "Change_Log[Sprint], Change_Log[resolution]", "membership & resolution state rebuilt at t0", "Yes", "Strict"),
    ("s_log_committed_sp", "Change_Log[Story Points] + Issue.Story_Point", "story points rebuilt at t0", "Yes", "Strict"),
    ("s_mean_sp", "as above", "t0", "Yes", "Strict"),
    ("s_max_sp", "as above", "t0", "Yes", "Strict"),
    ("s_frac_unestimated", "as above", "t0", "Yes", "Strict"),
    ("s_frac_bug", "Change_Log[issuetype] + Issue.Type", "type rebuilt at t0", "Yes", "Strict"),
    ("s_frac_story", "as above", "t0", "Yes", "Strict"),
    ("s_frac_subtask", "as above", "t0", "Yes", "Strict"),
    ("s_frac_high_priority", "Change_Log[priority] + Issue.Priority", "priority rebuilt at t0", "Yes", "Strict"),
    ("s_frac_in_progress", "Change_Log[status] + Issue.Status", "status rebuilt at t0", "Yes", "Strict"),
    ("s_mean_issue_age_days", "Issue.Creation_Date", "creation < t0 (immutable)", "Yes", "Strict"),
    ("s_frac_carried_over", "Change_Log[Sprint]", "membership of another sprint before t0", "Yes", "Strict"),
    ("h_prior_ratio_last3", "outcomes of earlier sprints", "earlier sprints with corrected tc < t0", "Yes", "Strict"),
    ("h_prior_under_rate_last5", "as above", "tc < t0", "Yes", "Strict"),
    ("h_prev_under", "as above", "tc < t0", "Yes", "Strict"),
    ("h_prior_completed_sp_last3", "as above", "tc < t0", "Yes", "Strict"),
    ("h_commit_vs_prior_velocity", "as above + committed SP at t0", "tc < t0", "Yes", "Strict"),
    ("h_days_since_prev_complete", "Sprint.Complete_Date of earlier sprints", "tc < t0", "Yes", "Strict"),
    ("h_n_concurrent_active", "Sprint dates", "sprints started before and not completed at t0", "Yes", "Strict"),
    ("h_has_history", "as above", "tc < t0", "Yes", "Strict"),
    ("h_log_n_prior", "as above", "tc < t0", "Yes", "Strict"),
    ("u_planned_days", "Sprint.End_Date - Start_Date", "final stored values; editable after start", "Uncertain", "Uncertain"),
    ("r_log_committed_sp_final", "Issue.Story_Point (final)", "final snapshot (post-start edits included)", "No", "Retrospective"),
    ("r_frac_bug_final", "Issue.Type (final)", "final snapshot", "No", "Retrospective"),
    ("r_frac_high_priority_final", "Issue.Priority (final)", "final snapshot", "No", "Retrospective"),
    ("r_n_distinct_assignees_final", "Issue.Assignee_ID (final)", "final snapshot", "No", "Retrospective"),
    ("r_frac_sp_changed_during", "Change_Log[Story Points]", "changes in (t0, tc]", "No", "Retrospective"),
    ("r_n_added", "Change_Log[Sprint]", "issues entering in (t0, tc)", "No", "Retrospective"),
    ("r_added_sp", "as above", "(t0, tc)", "No", "Retrospective"),
    ("r_frac_removed", "Change_Log[Sprint]", "committed issues leaving before tc", "No", "Retrospective (target-adjacent)"),
    ("r_status_changes_per_issue", "Change_Log[status]", "(t0, tc]", "No", "Retrospective"),
    ("r_comments_per_issue", "Comment.Creation_Date", "(t0, tc]", "No", "Retrospective"),
    ("r_actual_duration_days", "Sprint.Complete_Date", "known only at completion", "No", "Retrospective"),
]
y = F["underachieved"].values
rows = []
for f, src, ts, av, cl in AUDIT:
    x = F[f].astype(float)
    ok = x.notna()
    auc = roc_auc_score(y[ok], x[ok]) if ok.sum() > 50 else np.nan
    rows.append({"feature": f, "source_field": src, "timestamp_basis": ts, "available_at_sprint_start": av,
                 "classification": cl, "missing_pct": round(100 * (1 - ok.mean()), 1),
                 "univariate_auc_full_sample": round(max(auc, 1 - auc), 3), "direction": "+" if auc >= 0.5 else "-"})
T = pd.DataFrame(rows)
T.to_csv(P("outputs", "tables", "T_leakage_audit.csv"), index=False)

c = pairs[pairs["committed"] & pairs["sprint_dbid"].isin(F["sprint_dbid"])]
rep = {
    "temporal_leakage_issue_level": {
        "committed_issue_sprint_pairs": int(len(c)),
        "sp_at_start_differs_from_final_pct": round(100 * float((c["sp_t0"].fillna(-1) != c["sp_final"].fillna(-1)).mean()), 2),
        "unestimated_at_start_but_estimated_finally_pct": round(100 * float((c["sp_t0"].isna() & c["sp_final"].notna()).mean()), 2),
        "type_at_start_differs_from_final_pct": round(100 * float((c["type_t0"].fillna("") != c["type_final"].fillna("")).mean()), 2),
        "priority_at_start_differs_from_final_pct": round(100 * float((c["priority_t0"].fillna("") != c["priority_final"].fillna("")).mean()), 2),
    },
    "scope_change_sprint_level": {
        "sprints_with_any_added_issue_pct": round(100 * float((F["r_n_added"] > 0).mean()), 1),
        "median_added_issues": float(F["r_n_added"].median()),
        "added_issues_as_pct_of_committed_total": round(100 * F["r_n_added"].sum() / np.expm1(F["s_log_n_committed"]).sum(), 1),
        "sprints_final_sp_ne_start_sp_pct": round(100 * float((~np.isclose(F["r_log_committed_sp_final"], F["s_log_committed_sp"])).mean()), 1),
    },
    "duplicate_leakage": {
        "duplicate_sprint_rows_removed": 416,
        "remaining_exact_duplicate_start_complete_within_project": int(F.duplicated(["modal_project", "t0", "tc"]).sum()),
    },
    "project_level_leakage": {
        "sprints_listed_under_more_than_one_project": int(F["sprint_projects"].map(len).gt(1).sum()),
        "note": "shared sprints are assigned to their modal project; leave-one-repository-out is run as a stricter check",
    },
    "target_leakage_notes": [
        "r_frac_removed: removed committed issues count as not completed, so this is partly a component of the target.",
        "h_* features use only earlier sprints whose (corrected) completion precedes t0; sprints overlapping t0 are excluded.",
        "All imputation/scaling/tuning are fitted inside training folds only (see 08)."],
}
with open(P("logs", "06_leakage_audit.json"), "w") as f:
    json.dump(rep, f, indent=2)
print(T.to_string()); print(json.dumps(rep, indent=2))
