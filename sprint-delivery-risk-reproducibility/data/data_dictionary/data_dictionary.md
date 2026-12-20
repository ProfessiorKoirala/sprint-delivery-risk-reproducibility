# Data dictionary (fields used and derived)

## Source tables (TAWOS v1.1, official schema in `TAWOS_Database_Schema_Creation_Script.sql`)
| Table.field | Use in this study |
|---|---|
| Sprint.ID / JiraID / Project_ID | DB key; Jira sprint id (unique within a Jira instance = Repository); project listing |
| Sprint.State | only CLOSED sprints retained |
| Sprint.Start_Date / Complete_Date | sprint anchors t0 / tc after clock correction (see 03b) |
| Sprint.End_Date | planned end; *uncertain* (editable) |
| Sprint.Activated_Date | 93% missing; used only to check Start_Date |
| Issue.Creation_Date | issue age at t0; start of membership when the sprint was set at creation |
| Issue.Story_Point / Type / Priority / Status / Resolution | *final* values; used only (a) when no change was ever logged, (b) as retrospective features |
| Issue.Sprint_ID | final sprint; consistency check only (55%+ of multi-sprint issues lack it) |
| Change_Log (Field='Sprint') | From_Value/To_Value = comma-separated Jira sprint ids; membership timelines |
| Change_Log (Field='Story Points'/'resolution'/'issuetype'/'priority'/'status') | value-at-time reconstruction |
| Comment.Creation_Date | retrospective in-sprint activity |
| Project / Repository | grouping for cross-project validation |

## Processed files (`data/processed/`)
| File | Grain | Key columns |
|---|---|---|
| extract_*.parquet | raw extracts | as in source |
| sprints_clean.parquet | unique sprint | ID, Repository_ID, JiraID, Start/Complete_Date, sprint_projects |
| sprint_clock_offset.parquet | sprint | offset_h = change-log time − Complete_Date of the carry-over burst |
| membership_intervals.parquet | issue × sprint interval | enter, exit |
| pairs[_variant].parquet | issue × sprint | in_at_t0, in_at_tc, committed, added, completed, removed, sp_t0, sp_tc, sp_final, res_t0/tc, type/priority/status_t0 |
| sprint_outcomes[_variant].parquet | sprint | committed_sp, completed_sp, completion_ratio, underachieved (+ alternatives) |
| features[_variant].parquet | sprint | s_* strict snapshot, h_* strict history, u_* uncertain, r_* retrospective |

## Outcome variables
- `underachieved` (primary): completed_sp < committed_sp; SP valued at t0; completed = still in sprint at tc−60 s and resolved at tc.
- `under_ratio_lt_0p5` (secondary, pre-declared before modelling): completion_ratio < 0.5.
- `under_ratio_lt_0p9`, `under_ratio_lt_0p7`, `under_positive_res` (only Fixed/Done/Complete/Resolved/Answered/Implemented/Delivered count), `under_issue_count` (issue counts instead of SP): robustness.

## Feature classes
See `outputs/tables/T_leakage_audit.csv` for the source field, timestamp basis and class of each feature.
