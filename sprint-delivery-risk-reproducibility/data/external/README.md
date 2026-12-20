# External tracker evidence

`jira_export_issues.csv` holds the fields parsed by `code/17_parse_jira_exports.py` from Jira "Export → Word" files of the Apache MESOS project (retrieved by the author on 16 December 2026): issue key, created and resolved day, status, type, priority, resolution, sprint and story points. It contains no personal data. `code/18_external_snapshot_check.py` uses it directly.

The original exports (four `.doc` files) and six History-tab screenshots are **not** included in this public repository because they show the names of Jira users (assignees, reporters and history authors). They are retained by the author. Their role in the paper is fully represented by `jira_export_issues.csv`, `outputs/tables/T_external_snapshot_check.csv` and `logs/18_external_snapshot_check.json`.
