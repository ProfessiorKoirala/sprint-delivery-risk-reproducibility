# Can Sprint Delivery Risk Be Predicted at Sprint Start?

**Change-Log Reconstruction, Leakage Audit and Temporal Evaluation on Open-Source Jira Data: reproducibility package**

Author: **Sandesh Koirala**, Independent Researcher, Nepal · sandeshkoirala009@gmail.com · sandeshkoirala009.com.np

Version 1.0.0 (19 December 2026). Licences: see [Licences](#licences). How to cite: see [Citation](#citation).

---

## What this repository is

This repository holds the code, derived data, outputs and validation evidence for the paper named above. Every table, figure and number in the paper can be traced to a file here, and every derived file can be regenerated from the TAWOS extracts with the scripts in `code/`.

The study asks whether a sprint's delivery shortfall can be predicted from information that genuinely existed when the sprint began. It rebuilds the sprint-start state of 2,582 sprints (34 projects, 10 repositories, 2012–2020) from the timestamped change logs of the public TAWOS Jira dataset. Each candidate predictor is classified by whether it was available at sprint start, and models are evaluated under random, rolling-origin temporal, leave-one-project-out and leave-one-repository-out validation.

Two co-primary outcomes are used. Outcome A is any story-point shortfall (the original protocol definition). Outcome B is a completion ratio below 0.5.

The main results, with the files they come from:

| Result | Value | File |
|---|---|---|
| Outcome A, strict logistic regression, temporal AUC | 0.880 | `outputs/tables/T_main_performance.csv` |
| Outcome A, commitment size only, temporal AUC | 0.848 | same |
| Outcome B, strict logistic regression, temporal AUC | 0.723 | `outputs/tables/T_coprimary_performance.csv` |
| Outcome B, history-persistence baseline, temporal AUC | 0.724 | same |
| Outcome B, strict, mean within-project AUC | 0.607 | `logs/14_coprimary.json` |
| Outcome B, history persistence, mean within-project AUC | 0.571 | same |

These six values were checked against the files on 19 December 2026 (`docs/headline_check.csv`).

## Repository structure

```
code/                 analysis pipeline, scripts 01-19, common.py and run_all.sh
data/
  processed/          TAWOS extracts (extract_*.parquet) and every derived dataset
  external/           parsed live-tracker export (no personal data) and its README
  raw/                record of the TAWOS download (DOI, URL, MD5, date)
  data_dictionary/    data dictionary and the official TAWOS README and schema
outputs/
  tables/             result tables used in the paper
  figures/            Figures 1-6 (PNG, 300 dpi)
  model_results/      out-of-sample predictions and tuned hyper-parameters
  validation/         the 185-issue validation sample drawn by script 15
validation/
  scripts/            history-level validation (24-27)
  results/            per-issue results, clock check, sensitivity runs
  jira_responses_minimised/   tracker responses with all personal data removed
  access_records/     retrieval manifest (SHA-256) and robots.txt snapshots
  validation_workbook.xlsx    issue-level validation workbook (supplementary ESM 1)
logs/                 JSON and text logs written by every stage
audit/                pre-submission checks: clean-rerun comparison, claim check, reference audit
docs/                 feasibility report (written before any modelling), its erratum, literature notes
```

`MANIFEST.md` lists every file with its purpose and whether it is needed for reproduction.

## Software

Python 3.13.18 with the packages pinned in `requirements.txt` (pandas 3.0.5, NumPy 2.5.3, scikit-learn 1.9.1, SciPy 1.18.1, statsmodels 0.15.0, Matplotlib 3.11.2, PyArrow 26.0.1, PyMySQL 2.2.8). Stages 01–02 also need MySQL or MariaDB; MariaDB 10.11.14 was used. Random seeds are fixed at 42. The models train on CPU; a full run from stage 03 takes about 50 minutes on two cores.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Reproducing the results

The TAWOS extracts in `data/processed/extract_*.parquet` are included, so the database is not needed to reproduce the paper.

**From the included extracts (recommended).** Delete or move the derived files if you want a clean run, then run every stage from 03:

```bash
cd code
grep -v -E "^python3 0[12]_" run_all.sh > run_from_03.sh
bash run_from_03.sh
```

**Optional inputs.** Two steps use material that this repository does not redistribute. If the input is missing, `run_all.sh` prints a SKIP line and continues.

- Script 04b, the external cross-check behind the paper's Table 1, needs the public dataset of Choetkiertikul et al. (2018). Clone it and point the pipeline at it:
  ```bash
  git clone https://github.com/morakotch/datasets.git /path/to/chk && git -C /path/to/chk checkout 133a5f5
  CHOETKIERTIKUL_DATASETS=/path/to/chk bash run_from_03.sh
  ```
- Script 17 parses the author's Jira Word exports, which are withheld because they show people's names (see `data/external/README.md`). Its output, `data/external/jira_export_issues.csv`, is included, so script 18 still runs.

**From the original dump.** `01_data_acquisition.py` downloads TAWOS v1.1 (DOI 10.5522/04/21308124) and checks its MD5 (`e9c5ecc7649d55f0cf2fb4efb5664494`). Load the dump into a MySQL or MariaDB database named `TAWOS`, then run `bash run_all.sh` from `code/`.

**Execution order** (as in `code/run_all.sh`):

| Stage | Script | What it does |
|---|---|---|
| 01 | `01_data_acquisition.py` | downloads TAWOS v1.1 and verifies the MD5 |
| 02 | `02_data_inspection.py` | exports the tables needed into `data/processed/extract_*.parquet` |
| 03 | `03_data_cleaning.py` | sprint de-duplication, eligibility filters, per-issue state timelines |
| 03b | `03b_clock_alignment.py` | measures the clock offset between the Sprint table and the change log |
| 04 | `04_outcome_construction.py` | commitment at sprint start and completion at close; run once per clock and grace variant |
| 04b | `04b_external_crosscheck.py` | agreement with the independent Choetkiertikul et al. extraction (optional input) |
| 05 | `05_feature_engineering.py` | strict, uncertain and retrospective features |
| 06 | `06_leakage_audit.py` | feature availability audit (`T_leakage_audit.csv`) |
| 07 | `07_exploratory_analysis.py` | descriptive statistics and Figures 1–3 |
| 08 | `08_model_training.py` | random stratified 5-fold cross-validation |
| 09 | `09_temporal_validation.py` | rolling-origin temporal validation, test years 2016–2020 |
| 10 | `10_cross_project_validation.py` | leave-one-project-out, leave-one-repository-out, within-project |
| 11 | `11_calibration_analysis.py` | calibration and recalibration under drift |
| 13 | `13_robustness.py` | sensitivity analyses |
| 14 | `14_coprimary_outcome.py` | full evaluation of Outcome B |
| 12 | `12_results_generation.py` | result tables and Figures 4–6 from saved predictions |
| 15 | `15_validation_sample.py` | draws the 185-issue validation sample |
| 17–18 | `17_parse_jira_exports.py`, `18_external_snapshot_check.py` | live-tracker field check (17 optional input) |
| 19 | `19_planning_window_sensitivity.py` | 24-hour planning-window sensitivity |

Scripts 16 and 16b verified the reference list against OpenAlex; they need internet access and are not part of the analysis.

## Validation procedures

The reconstruction was checked in four ways.

1. **Internal consistency** of the change-log timelines (logged in `logs/03_cleaning.json`).
2. **Agreement with an independent extraction** of the same sprints by Choetkiertikul et al. (2018) (script 04b; `logs/04b_external_crosscheck*.json`). Agreement is moderate: exact issue counts for 41.3% of 470 sprints, Spearman ρ 0.63.
3. **Live-tracker field check** of 1,026 MESOS issues (scripts 17–18).
4. **History-level check** of a pre-drawn sample of 185 issues in 24 sprints (`validation/`). Change histories were retrieved on 18 December 2026 from the four trackers whose robots.txt permits automated access (MongoDB, Atlassian, Moodle, Rubin Observatory/LSST). The retrieval script checks robots.txt before every request; Apache's Jira disallows automated access and was not queried. One Apache issue (MESOS-6905) was checked by hand. Five trackers in the sample are no longer online. Histories were obtained for 70 issues, and 68 could be scored. The reconstruction agreed on commitment class for 68 of 68, story points at sprint start for 44 of 44 and completion for 48 of 48 (47 of 48 without the LSST clock shift; see `validation/results/jira_validation_results_noshift.csv`). Matching 225 change-log events one-to-one showed that TAWOS change-log times are UK local time (223 of 225 within one minute).

To rerun the history-level scoring from the published responses:

```bash
cd validation/scripts
python3 -I 25_score_jira_history.py ../results/jira_targets.json ../jira_responses_minimised out.csv
python3 -I 26_tawos_clock_check.py ../.. ../jira_responses_minimised ../results/jira_targets.json pairs.csv summary.csv unmatched.csv
```

Both give results identical to the files in `validation/results/`.

## Reproducibility check

A clean rerun of the submitted supplementary package on 19 December 2026 (every derived file deleted, `code/run_all.sh` from stage 03) reproduced 99 of 100 derived files: 89 byte-for-byte and 10 with floating-point differences below 1 × 10⁻⁹ (`audit/rerun_diff.csv`). The one file it could not regenerate, `logs/02_inspection.json`, is written by stage 02, which needs the TAWOS database. This repository contains the same code and data; the only code change is in `code/run_all.sh`, which now skips steps 04b and 17 with a message when their optional inputs are missing. The history-level validation scripts were rerun inside this repository layout and gave results identical to `validation/results/`.

## Outputs

`outputs/tables/` holds every result table in the paper, named after its content (for example `T_main_performance.csv` for Outcome A and `T_coprimary_performance.csv` for Outcome B). `outputs/model_results/` holds the out-of-sample predictions for every validation scheme, from which all metrics can be recomputed, and the tuned hyper-parameters. `logs/` holds the summary statistics each stage reports. `MANIFEST.md` maps each file to its role.

## Data availability and restrictions

- **TAWOS** (Tawosi et al., 2022) is released under Apache-2.0 (DOI 10.5522/04/21308124). The extracts in `data/processed/` hold only the columns this study uses; people appear only as the dataset's own numeric pseudonymised IDs, and no free text is included. The original TAWOS README and schema are in `data/data_dictionary/`.
- **Live-tracker responses** in `validation/jira_responses_minimised/` keep only timestamps, sprint ids, names and dates, story points and resolution names. All names, account ids, e-mail addresses, comments and descriptions were removed (`validation/scripts/24b_redact_responses.py`). The SHA-256 of each original and minimised file is listed in `redacted_manifest.csv`.
- **Withheld** and retained by the author: the original tracker responses, the Jira Word exports and the History-tab screenshots, because they contain people's names. Also withheld: the per-sprint tables of the external cross-check, because they copy values from the Choetkiertikul et al. dataset, which carries no licence; they can be regenerated with script 04b. The manuscript itself is not included.

## Known limitations

- History-level validation covers 5 of the 10 repositories; 115 of the 185 sampled issues could not be checked.
- The live trackers are the systems TAWOS was mined from, so the checks show that the reconstruction recovers what those systems recorded, not how teams worked.
- Clock offsets for 45% of sprints are imputed.
- Later retrieval from the live trackers may return different histories if issues are edited; compare against the hashes in `validation/access_records/`.
- Scripts 16, 16b and 24 need internet access, and their results depend on what the remote services return on the day.
- `audit/22_claim_check.py` and `audit/21_reference_audit.py` read the manuscript text, which is not included.

## Licences

This repository mixes the author's own work with third-party material, so no single licence covers everything.

- **Code** (`code/`, `validation/scripts/`, `audit/*.py`): MIT licence, see `LICENSE`.
- **Author-generated data, outputs, figures, logs and documentation**: Creative Commons Attribution 4.0 International (CC BY 4.0).
- **TAWOS-derived data** (`data/processed/`) and the TAWOS README and schema: Apache-2.0, as released by the TAWOS authors.
- **Third-party records** (robots.txt snapshots, tracker metadata): reproduced as factual evidence of what was retrieved; their owners' terms apply.

Details are in `LICENSES.md`.

## Citation

If you use this repository, please cite it using `CITATION.cff` (GitHub shows a "Cite this repository" button), and cite the TAWOS dataset:

Tawosi, V., Al-Subaihin, A., Moussa, R., & Sarro, F. (2022). A versatile dataset of agile open source software projects. In *Proceedings of the 19th International Conference on Mining Software Repositories* (pp. 707–711). ACM. https://doi.org/10.1145/3524842.3528029
