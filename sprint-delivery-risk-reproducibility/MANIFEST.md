# Manifest

Every file in this repository, with its purpose, its role in reproduction and its SHA-256 checksum.

Roles: **Required** files are needed to rerun the analysis; **Required input** files are inputs that are not regenerated; **Regenerated** files are written by the pipeline and are included so results can be checked without rerunning; **Evidence** and **Validation evidence** document checks; **Optional** scripts need material or network access described in README.md.

The folder `validation/jira_responses_minimised/` also holds 110 minimised tracker responses (`<ISSUE>__issue.json`, `<ISSUE>__changelog*.json`); their checksums are in `redacted_manifest.csv` there.

| File | Bytes | Purpose | Role | SHA-256 |
|---|---|---|---|---|
| `.gitignore` | 92 | Files Git should ignore | Repository | `37c555bea4ce89f9…` |
| `CITATION.cff` | 1,291 | Citation metadata | Documentation | `48e4f25b6786bd49…` |
| `LICENSE` | 1,233 | MIT licence for the code | Licence | `9db5f874b0ba51de…` |
| `LICENSES.md` | 2,507 | Licence of each part of the repository | Licence | `1c3b3c8cf0ae0b73…` |
| `MANIFEST.md` | 26,876 | This file list | Documentation | `07cb0cf3391e2c49…` |
| `README.md` | 13,282 | Overview, reproduction instructions, data restrictions | Documentation | `c0239e4ed799ad2f…` |
| `audit/21_reference_audit.py` | 4,144 | Fresh DOI-level audit of the manuscript reference list (pre-submission audit, 18 Dec 2026). For each APA entry with a DOI: exact OpenAlex lo… | Audit | `fec3458a4a4c1b3a…` |
| `audit/22_claim_check.py` | 10,839 | Recomputes key manuscript claims from an outputs tree and checks the manuscript text. Usage: python 22_claim_check.py <research_project dir>… | Audit | `0c73d9be8c21be13…` |
| `audit/23_diff_rerun.py` | 2,680 |  | Audit | `0af1a8cb9c67edd0…` |
| `audit/claims_check.csv` | 8,675 | Headline numbers recomputed from outputs and found in the manuscript | Evidence | `d2d2795ea897ab88…` |
| `audit/reference_audit.csv` | 32,897 | DOI-level check of every reference | Evidence | `9bff52b87df58b5a…` |
| `audit/rerun_diff.csv` | 5,959 | Clean rerun of the submitted package compared file by file | Evidence | `2c70cdda8138c01b…` |
| `code/01_data_acquisition.py` | 1,755 | Downloads the official TAWOS v1.1 dump from the UCL Research Data Repository (figshare), verifies its MD5 against the repository-published c… | Optional (only when starting from the TAWOS dump) | `2aac78c4494d0d6b…` |
| `code/02_data_inspection.py` | 4,560 | Exports the tables needed for sprint reconstruction from the loaded TAWOS MariaDB database into parquet (data/processed/extract_*.parquet; r… | Optional (only when starting from the TAWOS dump) | `ec679b228fd818c6…` |
| `code/03_data_cleaning.py` | 6,900 | Sprint de-duplication and eligibility filtering, plus per-issue state timelines rebuilt from the change log (sprint membership, story points… | Required | `4a201c1c527dbdda…` |
| `code/03b_clock_alignment.py` | 3,136 | Tests whether Sprint table timestamps and Change_Log timestamps share one clock. When a Jira sprint A is completed with unfinished issues mo… | Required | `2dbdead95ca1d58e…` |
| `code/04_outcome_construction.py` | 9,539 | Reconstructs, for each eligible sprint, the scope committed at sprint start and whether it was completed by sprint completion, using only th… | Required | `12fbd4809820ea37…` |
| `code/04b_external_crosscheck.py` | 3,311 | External validity check of the sprint-start reconstruction. Compares this study's reconstructed start-of-sprint scope with the independently… | Required for Table 1 (needs Choetkiertikul clone) | `4321b9c9358e5872…` |
| `code/05_feature_engineering.py` | 6,880 | Builds sprint-level features in three availability classes (see 06 for the audit): STRICT - computed only from states reconstructed at t0 (c… | Required | `8e9343a5763078ae…` |
| `code/06_leakage_audit.py` | 6,556 | Explicit leakage audit. Produces outputs/tables/T_leakage_audit.csv feature / source field / timestamp basis / available at start? / class /… | Required | `4d998649057894a3…` |
| `code/07_exploratory_analysis.py` | 5,269 | Descriptive tables and figures (static PNG, 300 dpi). | Required | `c8baea24b36115f7…` |
| `code/08_model_training.py` | 1,123 | Conventional (non-temporal) evaluation for contrast: stratified 5-fold CV with random sprint assignment, as commonly used in prior work. Inn… | Required | `1b55490345c31e96…` |
| `code/09_temporal_validation.py` | 1,360 | Rolling-origin temporal validation. For each test year Y in 2016..2020: train on all sprints whose (corrected) completion precedes 1 Jan Y (… | Required | `b459ac43ebc44b8f…` |
| `code/10_cross_project_validation.py` | 3,249 | (a) Leave-one-project-out (LOPO): each project with >= 30 sprints is held out; train on all sprints of all other projects. (b) Leave-one-rep… | Required | `c067a8ff6a915f89…` |
| `code/11_calibration_analysis.py` | 4,525 | Calibration under rolling-origin temporal validation (test years 2016-2020). For each fold: the training window (sprints completed before 1 … | Required | `11fbd1f0c84bcc28…` |
| `code/12_results_generation.py` | 11,296 | Assembles result tables/figures from saved predictions (no refitting except the coefficient-stability and permutation-importance analyses, w… | Required | `66fd87765d3f3c55…` |
| `code/13_robustness.py` | 3,624 | Sensitivity analyses under the rolling-origin temporal design (test years 2016-2020). Each variant reports pooled AUC, mean within-project A… | Required | `3a0d111fd3042058…` |
| `code/14_coprimary_outcome.py` | 9,742 | Full evaluation of the co-primary outcome: substantial underachievement (completion ratio < 0.5), pre-declared in the feasibility report (De… | Required | `2f3ee9db230f1b7b…` |
| `code/15_validation_sample.py` | 11,984 | Draws a documented random sample for MANUAL validation of the sprint-start reconstruction against the public Jira trackers, and writes outpu… | Required | `3ae13c4965e85ee4…` |
| `code/16_verify_references.py` | 6,973 | Verifies candidate references against OpenAlex metadata (api.openalex.org, Crossref-derived; Crossref's API returned HTTP 429 rate limits). … | Optional (reference check, needs internet) | `6c1d4f7b2fa3af9b…` |
| `code/16b_verify_by_doi.py` | 1,403 | Exact DOI lookups (OpenAlex) for candidate references; appends to logs/16b_doi_verification.json. | Optional (reference check, needs internet) | `3d1e9f024c7aad33…` |
| `code/17_parse_jira_exports.py` | 2,471 | Parses Jira 'Export -> Word' HTML files saved by the author from the public ASF Jira on 2026-12-16 (data/external/jira_exports_2026-12-16/*.… | Optional (raw exports withheld) | `9c7f51d0c59e956b…` |
| `code/18_external_snapshot_check.py` | 9,465 | Independent check of TAWOS-derived data against the live public ASF Jira (exports saved by the author on 2026-12-16; see 17). The exports ca… | Required | `de93ff54cbaf4152…` |
| `code/19_planning_window_sensitivity.py` | 3,440 | Sensitivity of all main conclusions to the definition of 'committed': issues entering the sprint up to 24 h after the recorded start count a… | Required | `f777d2188d3e6b68…` |
| `code/common.py` | 9,398 | Shared feature sets, model pipelines, metrics and bootstrap (seed 42) | Required | `7450fce85fcd28fd…` |
| `code/run_all.sh` | 2,176 | Runs the whole pipeline in order | Required | `7ddb1f712a73bb1c…` |
| `data/data_dictionary/TAWOS_Database_Schema_Creation_Script.sql` | 8,380 | Official TAWOS documentation (Apache-2.0) | Documentation | `8ca1814707279d39…` |
| `data/data_dictionary/TAWOS_official_README.md` | 17,394 | Official TAWOS documentation (Apache-2.0) | Documentation | `90e965860041a672…` |
| `data/data_dictionary/data_dictionary.md` | 2,699 | Data dictionary for the derived datasets | Documentation | `e4bc568bea9acc15…` |
| `data/external/README.md` | 810 | Explains the withheld Jira exports | Documentation | `34138e14d3b4ff55…` |
| `data/external/jira_export_issues.csv` | 116,168 | Fields parsed from the MESOS Jira exports (no personal data); input to script 18 | Required input | `99b2f90023a41668…` |
| `data/processed/extract_chg_assignee.parquet` | 5,431,246 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `18688f01e6f6a531…` |
| `data/processed/extract_chg_comment_ts.parquet` | 14,319,789 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `11e615bd42f9d6e3…` |
| `data/processed/extract_chg_priority.parquet` | 2,201,282 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `a30044d5f2173209…` |
| `data/processed/extract_chg_res.parquet` | 7,057,867 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `c39031a1b3352984…` |
| `data/processed/extract_chg_sp.parquet` | 1,048,363 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `b9e42047de31f409…` |
| `data/processed/extract_chg_sprint.parquet` | 5,030,233 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `87b3bf060a57b9fb…` |
| `data/processed/extract_chg_status.parquet` | 19,719,395 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `3f4b9cf002aff9e5…` |
| `data/processed/extract_chg_type.parquet` | 1,679,740 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `28c4bbc0015cb4c7…` |
| `data/processed/extract_issue.parquet` | 14,873,552 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `a2e91e2a5d37e4bf…` |
| `data/processed/extract_project.parquet` | 4,779 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `c2a0294aa8395e59…` |
| `data/processed/extract_sprint.parquet` | 202,381 | TAWOS extract (input to stage 03); pseudonymised ids only | Required input | `9a9fd88a59bbc5fb…` |
| `data/processed/features.parquet` | 506,277 | Derived dataset written by the pipeline | Regenerated | `2f197b665b889e20…` |
| `data/processed/features_corrected_g1.parquet` | 515,641 | Derived dataset written by the pipeline | Regenerated | `3e03eec178b6ceec…` |
| `data/processed/features_corrected_g24.parquet` | 536,728 | Derived dataset written by the pipeline | Regenerated | `2ff837a7be8c9fbf…` |
| `data/processed/features_raw_g1.parquet` | 500,631 | Derived dataset written by the pipeline | Regenerated | `2f56a80a94ab3b1d…` |
| `data/processed/membership_intervals.parquet` | 2,685,187 | Derived dataset written by the pipeline | Regenerated | `7defd18142ab847b…` |
| `data/processed/pairs.parquet` | 2,281,541 | Derived dataset written by the pipeline | Regenerated | `673a624f674eaa3f…` |
| `data/processed/pairs_corrected_g0.parquet` | 2,285,594 | Derived dataset written by the pipeline | Regenerated | `1856fbb602705d2c…` |
| `data/processed/pairs_corrected_g1.parquet` | 2,284,358 | Derived dataset written by the pipeline | Regenerated | `58aa6637d5e4b129…` |
| `data/processed/pairs_corrected_g24.parquet` | 2,274,414 | Derived dataset written by the pipeline | Regenerated | `343ed617dbb85dc2…` |
| `data/processed/pairs_raw_g0.parquet` | 2,292,591 | Derived dataset written by the pipeline | Regenerated | `ee5c9d4f5cd7b46c…` |
| `data/processed/pairs_raw_g1.parquet` | 2,295,273 | Derived dataset written by the pipeline | Regenerated | `93537bef20505964…` |
| `data/processed/sprint_clock_offset.parquet` | 25,653 | Derived dataset written by the pipeline | Regenerated | `b133d575e4311e22…` |
| `data/processed/sprint_outcomes.parquet` | 251,563 | Derived dataset written by the pipeline | Regenerated | `68219cfa2211459e…` |
| `data/processed/sprint_outcomes_corrected_g0.parquet` | 249,956 | Derived dataset written by the pipeline | Regenerated | `59bb1d33cfb3cb3b…` |
| `data/processed/sprint_outcomes_corrected_g1.parquet` | 256,462 | Derived dataset written by the pipeline | Regenerated | `23052409283b7768…` |
| `data/processed/sprint_outcomes_corrected_g24.parquet` | 265,609 | Derived dataset written by the pipeline | Regenerated | `33c224b156f08fe9…` |
| `data/processed/sprint_outcomes_raw_g0.parquet` | 207,846 | Derived dataset written by the pipeline | Regenerated | `5f432afe593a1715…` |
| `data/processed/sprint_outcomes_raw_g1.parquet` | 247,830 | Derived dataset written by the pipeline | Regenerated | `7b7833434f55c9cb…` |
| `data/processed/sprints_clean.parquet` | 233,612 | Derived dataset written by the pipeline | Regenerated | `dd7d666dba422b39…` |
| `data/raw/acquisition_record.json` | 334 | TAWOS download record: DOI, URL, MD5, date, licence | Evidence | `dbf3cfc763703a7c…` |
| `docs/feasibility_report.md` | 7,621 | Feasibility report written before any modelling | Documentation | `b74451a4adce352c…` |
| `docs/feasibility_report_erratum.md` | 748 | Correction to one table in the feasibility report | Documentation | `4aa4082116c43bbf…` |
| `docs/headline_check.csv` | 614 | Six headline numbers checked against output files | Evidence | `b12c1a3260f1c338…` |
| `docs/literature_evidence_and_novelty.md` | 11,284 | Literature notes and novelty assessment | Documentation | `7a2a66ffd1eda716…` |
| `logs/02_inspection.json` | 1,350 | Log of stage 02 (needs the database) | Evidence | `96047626b2427f3a…` |
| `logs/02_inspection_stdout.txt` | 1,587 | Log written by a pipeline stage | Regenerated | `078c575cfc72d80c…` |
| `logs/03_cleaning.json` | 1,191 | Log written by a pipeline stage | Regenerated | `65670009064db304…` |
| `logs/03b_clock_alignment.json` | 971 | Log written by a pipeline stage | Regenerated | `addc2274a6534ec6…` |
| `logs/04_outcome.json` | 496 | Log written by a pipeline stage | Regenerated | `2c6fc2ee7870997d…` |
| `logs/04_outcome_corrected_g0.json` | 480 | Log written by a pipeline stage | Regenerated | `73641632b49b2ba3…` |
| `logs/04_outcome_corrected_g1.json` | 480 | Log written by a pipeline stage | Regenerated | `1faca5bc32584a9a…` |
| `logs/04_outcome_corrected_g24.json` | 481 | Log written by a pipeline stage | Regenerated | `79325ca7a49eb6ba…` |
| `logs/04_outcome_g24_stdout.txt` | 482 | Log written by a pipeline stage | Regenerated | `cbe6c3a40fec01a5…` |
| `logs/04_outcome_raw_g0.json` | 472 | Log written by a pipeline stage | Regenerated | `90339f20f09a06da…` |
| `logs/04_outcome_raw_g1.json` | 474 | Log written by a pipeline stage | Regenerated | `c6dbf770b7b402ad…` |
| `logs/04b_external_crosscheck.json` | 1,544 | Log written by a pipeline stage | Regenerated | `f1d4a66c9c0bbc69…` |
| `logs/04b_external_crosscheck_corrected_g0.json` | 1,544 | Log written by a pipeline stage | Regenerated | `bc71a0792fa469b4…` |
| `logs/04b_external_crosscheck_corrected_g1.json` | 1,533 | Log written by a pipeline stage | Regenerated | `b0adbddb2647d2eb…` |
| `logs/04b_external_crosscheck_raw_g0.json` | 1,519 | Log written by a pipeline stage | Regenerated | `2fed978529e89f4d…` |
| `logs/04b_external_crosscheck_raw_g1.json` | 1,562 | Log written by a pipeline stage | Regenerated | `3898da5446a9cf31…` |
| `logs/06_leakage_audit.json` | 1,213 | Log written by a pipeline stage | Regenerated | `b323e1278595e4b7…` |
| `logs/07_descriptives.json` | 533 | Log written by a pipeline stage | Regenerated | `cb27af65744959c9…` |
| `logs/08_random_cv_coprimary_stdout.txt` | 787 | Log written by a pipeline stage | Regenerated | `7fa75b36e106354b…` |
| `logs/12_results.json` | 7,715 | Log written by a pipeline stage | Regenerated | `8610ef714abbad03…` |
| `logs/12_results_stdout.txt` | 16,110 | Log written by a pipeline stage | Regenerated | `14b2930d7e9103eb…` |
| `logs/13_robustness_stdout.txt` | 11,423 | Log written by a pipeline stage | Regenerated | `8cea9364813da651…` |
| `logs/13_within_project_diff.json` | 625 | Log written by a pipeline stage | Regenerated | `11c6a8c7c3976eea…` |
| `logs/14_coprimary.json` | 9,832 | Log written by a pipeline stage | Regenerated | `4ba513f2f3c3fb74…` |
| `logs/14_coprimary_stdout.txt` | 13,391 | Log written by a pipeline stage | Regenerated | `ce82cbfa34782cf0…` |
| `logs/16_reference_verification.json` | 51,138 | Reference verification log (OpenAlex) | Evidence | `bba33375a389b0ca…` |
| `logs/16b_doi_verification.json` | 14,246 | Reference verification log (OpenAlex) | Evidence | `7df5885a94b81d9f…` |
| `logs/18_external_snapshot_check.json` | 3,007 | Log written by a pipeline stage | Regenerated | `f0e35b380d38153a…` |
| `logs/19_planning_window.json` | 1,215 | Log written by a pipeline stage | Regenerated | `9a51dd4e35409579…` |
| `outputs/figures/Fig1_clock_offset.png` | 85,058 | Figure in the paper | Regenerated | `b7be4aca2a53b235…` |
| `outputs/figures/Fig2_outcome_distribution.png` | 142,002 | Figure in the paper | Regenerated | `2ae62897de5f0d0f…` |
| `outputs/figures/Fig3_prevalence_by_project.png` | 210,968 | Figure in the paper | Regenerated | `83f29cd4375f2a42…` |
| `outputs/figures/Fig4_auc_by_scheme.png` | 124,858 | Figure in the paper | Regenerated | `86030a75ea49509f…` |
| `outputs/figures/Fig5_reliability.png` | 188,508 | Figure in the paper | Regenerated | `468b027978a19334…` |
| `outputs/figures/Fig6_pooled_vs_within_project.png` | 127,798 | Figure in the paper | Regenerated | `e42ce6c57c80e715…` |
| `outputs/model_results/params_lopo.csv` | 7,609 | Tuned hyper-parameters per fold | Regenerated | `3f31ac038016d6af…` |
| `outputs/model_results/params_loro.csv` | 2,363 | Tuned hyper-parameters per fold | Regenerated | `fecc68122482cc5e…` |
| `outputs/model_results/params_random_cv.csv` | 1,764 | Tuned hyper-parameters per fold | Regenerated | `96d5355c4b212dcd…` |
| `outputs/model_results/params_random_cv_under_ratio_lt_0p5.csv` | 1,765 | Tuned hyper-parameters per fold | Regenerated | `c710c9d02c06dc02…` |
| `outputs/model_results/params_temporal.csv` | 1,860 | Tuned hyper-parameters per fold | Regenerated | `fa5e0e878d55dfd2…` |
| `outputs/model_results/pred_calibration.parquet` | 259,361 | Out-of-sample predictions | Regenerated | `c962f191457baf1e…` |
| `outputs/model_results/pred_lopo.parquet` | 236,384 | Out-of-sample predictions | Regenerated | `725593f750e99788…` |
| `outputs/model_results/pred_lopo_coprimary.parquet` | 163,728 | Out-of-sample predictions | Regenerated | `897f0124aff1732f…` |
| `outputs/model_results/pred_loro.parquet` | 159,728 | Out-of-sample predictions | Regenerated | `89cb79dfc5fc8d52…` |
| `outputs/model_results/pred_loro_coprimary.parquet` | 118,559 | Out-of-sample predictions | Regenerated | `fe4e1b9611455824…` |
| `outputs/model_results/pred_random_cv.parquet` | 240,473 | Out-of-sample predictions | Regenerated | `65bf471ea90e375b…` |
| `outputs/model_results/pred_random_cv_under_ratio_lt_0p5.parquet` | 240,474 | Out-of-sample predictions | Regenerated | `74be91c5e59d013c…` |
| `outputs/model_results/pred_robust_alt_issue_count.parquet` | 129,721 | Out-of-sample predictions | Regenerated | `5a450678faab03c8…` |
| `outputs/model_results/pred_robust_alt_positive_resolutions.parquet` | 129,054 | Out-of-sample predictions | Regenerated | `7c3dfb5e673ee6a4…` |
| `outputs/model_results/pred_robust_alt_ratio_lt_0p7.parquet` | 129,739 | Out-of-sample predictions | Regenerated | `945cc1b52361354b…` |
| `outputs/model_results/pred_robust_corrected_clock_grace1h.parquet` | 137,961 | Out-of-sample predictions | Regenerated | `352bcd0aea7fa090…` |
| `outputs/model_results/pred_robust_estimated_coverage_ge_50pct.parquet` | 116,776 | Out-of-sample predictions | Regenerated | `3af6ecea4fda3089…` |
| `outputs/model_results/pred_robust_measured_clock_only.parquet` | 93,719 | Out-of-sample predictions | Regenerated | `f8bb538045abdda5…` |
| `outputs/model_results/pred_robust_raw_clock_grace1h.parquet` | 136,311 | Out-of-sample predictions | Regenerated | `d5d60fb29ac39c2b…` |
| `outputs/model_results/pred_robust_secondary_ratio_lt_0p5.parquet` | 130,222 | Out-of-sample predictions | Regenerated | `fb5fde1112983921…` |
| `outputs/model_results/pred_temporal.parquet` | 177,254 | Out-of-sample predictions | Regenerated | `35b7893e24851fb2…` |
| `outputs/model_results/pred_temporal_coprimary.parquet` | 178,913 | Out-of-sample predictions | Regenerated | `651e476e371e4a61…` |
| `outputs/tables/T2_main_performance_compact.csv` | 2,792 | Result table | Regenerated | `fb486bfd47be7e05…` |
| `outputs/tables/T_by_project.csv` | 2,230 | Result table | Regenerated | `308eb662ca562904…` |
| `outputs/tables/T_calibration.csv` | 2,647 | Result table | Regenerated | `6786c5242ec8c569…` |
| `outputs/tables/T_coprimary_calibration.csv` | 531 | Result table | Regenerated | `fa8558beeb880ed3…` |
| `outputs/tables/T_coprimary_coefficients.csv` | 926 | Result table | Regenerated | `0bacfec79df0195f…` |
| `outputs/tables/T_coprimary_lopo_by_project.csv` | 16,625 | Result table | Regenerated | `f18a0409aebe092f…` |
| `outputs/tables/T_coprimary_performance.csv` | 9,897 | Result table | Regenerated | `2d9afe32c7d5c94c…` |
| `outputs/tables/T_coprimary_thresholds.csv` | 298 | Result table | Regenerated | `51724bd84ca91dc3…` |
| `outputs/tables/T_external_snapshot_check.csv` | 61,025 | Result table | Regenerated | `e2bacf9d1e433931…` |
| `outputs/tables/T_leakage_audit.csv` | 2,928 | Result table | Regenerated | `3f3aea9d7596aac3…` |
| `outputs/tables/T_logreg_coefficient_stability.csv` | 2,265 | Result table | Regenerated | `4b4cb6636f2b76bb…` |
| `outputs/tables/T_lopo_by_project.csv` | 32,636 | Result table | Regenerated | `55400a1eb547f8e0…` |
| `outputs/tables/T_main_performance.csv` | 11,504 | Result table | Regenerated | `0c462a3da7687814…` |
| `outputs/tables/T_permutation_importance_hgb_strict.csv` | 1,257 | Result table | Regenerated | `6526ca04c65fc32a…` |
| `outputs/tables/T_planning_window_sensitivity.csv` | 1,372 | Result table | Regenerated | `278a52dafbbec573…` |
| `outputs/tables/T_robustness.csv` | 10,755 | Result table | Regenerated | `f28533b5376890c8…` |
| `outputs/tables/T_temporal_by_year.csv` | 3,587 | Result table | Regenerated | `f36625382dbe27f4…` |
| `outputs/tables/T_temporal_within_project_auc.csv` | 1,145 | Result table | Regenerated | `9b5557a02fb76930…` |
| `outputs/tables/T_thresholds_strict_logreg_temporal.csv` | 450 | Result table | Regenerated | `a0fa9eaae4723518…` |
| `outputs/tables/T_within_project_temporal.csv` | 2,563 | Result table | Regenerated | `47256466f3aa4cf8…` |
| `outputs/validation/manual_validation_sheet.xlsx` | 41,628 | Validation sample drawn by script 15 | Regenerated | `d5f28752ce7ecf26…` |
| `outputs/validation/sample_issues.csv` | 16,747 | Validation sample drawn by script 15 | Regenerated | `f0afcfa2abacc02f…` |
| `outputs/validation/sample_manifest.csv` | 441 | Validation sample drawn by script 15 | Regenerated | `322e66d0d0594c8f…` |
| `requirements.txt` | 188 | Pinned Python dependencies | Required | `f9bf41a5efc265e5…` |
| `validation/access_records/issues.apache.org_robots.txt` | 711 | robots.txt snapshot (18 Dec 2026) | Validation evidence | `30d8dd7954e9d742…` |
| `validation/access_records/jira.atlassian.com_robots.txt` | 348 | robots.txt snapshot (18 Dec 2026) | Validation evidence | `f0a6e604c083facb…` |
| `validation/access_records/jira.mongodb.org_robots.txt` | 821 | robots.txt snapshot (18 Dec 2026) | Validation evidence | `0dd723523e873b75…` |
| `validation/access_records/jira_raw_manifest.csv` | 26,527 | Every request: URL, UTC time, HTTP status, bytes, SHA-256 of the original response | Validation evidence | `f37c2a50fb216dba…` |
| `validation/access_records/moodle.atlassian.net_robots.txt` | 423 | robots.txt snapshot (18 Dec 2026) | Validation evidence | `7ab036cc2b4e9ed6…` |
| `validation/access_records/robots_snapshots.csv` | 761 | robots.txt retrieval times and SHA-256 | Validation evidence | `0b08bdf76716b0c7…` |
| `validation/access_records/rubinobs.atlassian.net_robots.txt` | 423 | robots.txt snapshot (18 Dec 2026) | Validation evidence | `7ab036cc2b4e9ed6…` |
| `validation/jira_responses_minimised/manifest.csv` | 26,527 | Copy of the retrieval manifest so the scripts can read this folder | Validation evidence | `f37c2a50fb216dba…` |
| `validation/jira_responses_minimised/redacted_manifest.csv` | 17,564 | SHA-256 of each original and minimised response | Validation evidence | `9ba6f16766f93e2f…` |
| `validation/results/jira_targets.json` | 32,871 | Sampled issues and sprints with the reconstructed values (input to scripts 24-27) | Required input (validation) | `a5930f3711460c61…` |
| `validation/results/jira_validation_results.csv` | 27,700 | History-level validation result | Validation evidence | `8ce49dc9cc496aee…` |
| `validation/results/jira_validation_results_noshift.csv` | 27,668 | History-level validation result | Validation evidence | `0edff5a21f8e5346…` |
| `validation/results/tawos_clock_pairs.csv` | 28,535 | History-level validation result | Validation evidence | `35b413dc0caa1ee9…` |
| `validation/results/tawos_clock_summary.csv` | 541 | History-level validation result | Validation evidence | `86367e5fc42731b8…` |
| `validation/results/tawos_clock_unmatched.csv` | 6,031 | History-level validation result | Validation evidence | `d32a518c962d6123…` |
| `validation/scripts/24_fetch_jira_history.py` | 3,452 | Retrieve issue fields and full change history for the sampled issues. For each tracker, robots.txt is downloaded first (snapshot + SHA-256 s… | Validation | `8042117a0df21ff5…` |
| `validation/scripts/24b_redact_responses.py` | 3,596 | Make shareable, minimised copies of the raw tracker responses. Kept: issue key; created, resolution (name only), resolutiondate; the Sprint … | Validation | `5f74463cfeec1911…` |
| `validation/scripts/25_score_jira_history.py` | 10,484 | Rebuild each sampled issue's sprint-start state from the live tracker's change history (independently of TAWOS) and compare with the study's… | Validation | `07d7caddc98b8666…` |
| `validation/scripts/25b_score_no_clock_shift.py` | 10,568 | Sensitivity run: identical to 25 but never shifts sprint times. Rebuild each sampled issue's sprint-start state from the live tracker's chan… | Validation | `b7630aa8a2a0fdc0…` |
| `validation/scripts/26_tawos_clock_check.py` | 7,236 | Measure the clock of TAWOS change-log timestamps against the live tracker histories. Matching (one-to-one): an event in TAWOS and an event i… | Validation | `ccfef980f2b44d9d…` |
| `validation/scripts/27_fill_workbook.py` | 5,400 | Enter the live-tracker evidence into the validation workbook (v7 -> v8). Usage: python -I 27_fill_workbook.py <v7.xlsx> <jira_validation_res… | Validation | `21febc20a52657a7…` |
| `validation/validation_workbook.xlsx` | 67,760 | Issue-level validation workbook (ESM 1) | Validation evidence | `2a434c518e195014…` |
