# Licences

This repository combines the author's own work with third-party material. Each part keeps its own terms.

| Material | Location | Licence |
|---|---|---|
| Analysis and validation code written for this study | `code/`, `validation/scripts/`, `audit/*.py` | MIT (`LICENSE`) |
| Author-generated derived data, outputs, figures, logs, validation workbook and documentation | `data/processed/` (files other than `extract_*`), `data/external/jira_export_issues.csv`, `outputs/`, `logs/`, `validation/results/`, `validation/validation_workbook.xlsx`, `audit/*.csv`, `docs/`, `README.md`, `MANIFEST.md` | Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/ |
| Extracts of the TAWOS dataset and data derived from it | `data/processed/extract_*.parquet` and the TAWOS-derived columns of the other files in `data/processed/` | Apache License 2.0, as released by the TAWOS authors (Copyright (c) 2022 The TAWOS Dataset). Source: https://doi.org/10.5522/04/21308124 |
| Official TAWOS README and database schema | `data/data_dictionary/TAWOS_official_README.md`, `data/data_dictionary/TAWOS_Database_Schema_Creation_Script.sql` | Apache License 2.0 (TAWOS authors) |
| Minimised issue-tracker metadata (timestamps, sprint ids, names and dates, story points, resolution names) | `validation/jira_responses_minimised/` | Factual records retrieved from public trackers (jira.mongodb.org, jira.atlassian.com, moodle.atlassian.net, rubinobs.atlassian.net) where robots.txt permits automated access. Personal data removed. The trackers' own terms apply; no licence is granted by the author for these records. |
| robots.txt snapshots | `validation/access_records/*_robots.txt` | Third-party text reproduced as evidence of the access rules in force on 18 December 2026; owners' terms apply. |

## TAWOS notice

The TAWOS dataset is "Copyright (c) 2022 The TAWOS Dataset", licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0). The extracts here are a subset of its tables and columns; no TAWOS values were altered. Data in `data/processed/` other than `extract_*` were computed from these extracts by the scripts in `code/`.

## Not included

The Choetkiertikul et al. (2018) sprint dataset (https://github.com/morakotch/datasets) carries no licence statement, so neither the dataset nor per-sprint tables copying its values are redistributed. Script `code/04b_external_crosscheck.py` regenerates them from a local clone.
