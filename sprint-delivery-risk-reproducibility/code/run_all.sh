#!/usr/bin/env bash
# Full pipeline. Prerequisite: TAWOS dump loaded into a local MySQL/MariaDB database named TAWOS (see 01).
set -euo pipefail
cd "$(dirname "$0")"
python3 01_data_acquisition.py
python3 02_data_inspection.py
python3 03_data_cleaning.py
python3 03b_clock_alignment.py
python3 04_outcome_construction.py                                   # primary: corrected clock, 5-min grace
for a in "--clock raw --grace-hours 0" "--clock raw --grace-hours 1" "--clock corrected --grace-hours 0" "--clock corrected --grace-hours 1"; do
  python3 04_outcome_construction.py $a; done
# External cross-check (Table 1) needs a clone of https://github.com/morakotch/datasets (commit 133a5f5).
if [ -n "${CHOETKIERTIKUL_DATASETS:-}" ]; then
  for v in "" _raw_g0 _raw_g1 _corrected_g0 _corrected_g1; do python3 04b_external_crosscheck.py "$CHOETKIERTIKUL_DATASETS" "$v"; done
else echo "SKIP 04b: set CHOETKIERTIKUL_DATASETS to a clone of github.com/morakotch/datasets to rerun the external cross-check"; fi
python3 05_feature_engineering.py; python3 05_feature_engineering.py _raw_g1; python3 05_feature_engineering.py _corrected_g1
python3 06_leakage_audit.py
python3 07_exploratory_analysis.py
python3 08_model_training.py
python3 09_temporal_validation.py
python3 10_cross_project_validation.py
python3 11_calibration_analysis.py
python3 08_model_training.py under_ratio_lt_0p5
python3 13_robustness.py
python3 14_coprimary_outcome.py
python3 12_results_generation.py
python3 15_validation_sample.py
# Live-tracker field check: the Jira Word exports contain people's names and are not published (see data/external/README.md).
# Step 17 parses them into data/external/jira_export_issues.csv (published, no personal data), which step 18 uses.
if ls ../data/external/jira_exports_2026-12-16/*.doc >/dev/null 2>&1; then python3 17_parse_jira_exports.py
else echo "SKIP 17: raw Jira exports not in the public release; using the published data/external/jira_export_issues.csv"; fi
python3 18_external_snapshot_check.py
python3 04_outcome_construction.py --clock corrected --grace-hours 24
python3 05_feature_engineering.py _corrected_g24
python3 19_planning_window_sensitivity.py
