# Deliverable 1 — Data Feasibility Audit (decision gate)

Written after Stages 1–3 and before any model was trained. Every number below comes from the logs
named in brackets. They were produced by the scripts in `code/`, run on 16 December 2026.

## 1. Dataset actually obtained
- **Dataset:** TAWOS v1.1, from DOI 10.5522/04/21308124 (`TAWOS.sql.zip`, 637,550,449 bytes).
- **Checksum:** MD5 `e9c5ecc7649d55f0cf2fb4efb5664494`, identical to the checksum the repository publishes [data/raw/acquisition_record.json].
- **Licence:** Apache-2.0.
- **Loading:** the dump was loaded into MariaDB 10.11. The only edit was renaming a MySQL-8-only collation; no data values changed.
- **Table sizes** [logs/02_inspection.json]:

| Table | Rows |
|---|---|
| Repository | 12 |
| Project | 39 |
| Sprint | 4,594 |
| Issue | 458,232 |
| Change_Log | 9,253,419 |
| Comment | 1,518,327 |

- **Data dictionary:** the official schema and README are in `tawos_repo/`. The fields used here are documented in `data/data_dictionary/`.

## 2. What CAN be reconstructed

| Item | Evidence | Verdict |
|---|---|---|
| Unique sprints | The 4,594 rows reduce to 4,178 unique (repository, Jira sprint id) pairs. 273 sprints are listed under several projects; where those rows conflict, they differ by exactly 1 h. | Reliable after de-duplication |
| Sprint start date | `Start_Date` is missing for only 51 sprints. Where `Activated_Date` exists (316 eligible sprints, 2 repositories), it equals `Start_Date` within 5 min in 99.1% of cases. | Reliable, but see the clock issue (§3) |
| Sprint membership over time | Rebuilt from 174,915 change-log rows on the Sprint field. Only 0.87% of transitions break the chain. For 99.15% of issues with a final sprint, that sprint appears in the last logged state [logs/03_cleaning.json]. | Internally consistent |
| Story points at sprint start | The last logged value equals the final value for 99.67% of 40,027 issues. | Internally consistent |
| Resolution at sprint start and close | The last logged value equals the final value for 99.05% of 355,742 issues. | Internally consistent |
| Committed versus added work | 39,053 issues were committed at start; 37,570 were added after start [logs/04_outcome.json]. | Distinguishable |
| Type, priority and status at start | Rebuilt from their change logs. | Available |

## 3. What is UNCERTAIN (new findings)
1. **Clock misalignment between the Sprint and Change_Log tables** [logs/03b_clock_alignment.json]. Completing a sprint writes a burst of carry-over entries at the moment of completion. Measuring that burst against `Complete_Date` in 2,146 sprints gave these offsets:

   | Offset | Sprints |
   |---|---|
   | 0 h | 758 |
   | +1 h | 1,051 |
   | −6 or −7 h | 234 (mostly LSST DM) |

   Only 34.5% of measured sprints are aligned within 6 minutes. A reconstruction using raw timestamps would misplace the start of the sprint by up to 7 hours. **Mitigation:** each sprint's own measured offset is applied. For the 1,772 sprints without a measurable burst, the median for the same repository and daylight-saving season is used instead. A sensitivity analysis restricts to sprints with a measured offset.
2. **Only moderate agreement with an independent extraction** [logs/04b_external_crosscheck.json]. The comparison set was the 470 sprints that could be matched by Jira id and identical name in the public dataset of Choetkiertikul et al. (2018).

   | Measure at sprint start | Exact match | Within ±1 | Spearman ρ |
   |---|---|---|---|
   | Issue count | 44.3% | 58.7% | 0.64 |
   | Story points | 24.9% | 31.5% within 10% | 0.54 |

   The clock correction improves agreement a little (raw, 0 h grace: exact 39.6%, ρ 0.54). In 50% of sprints where both sources have issues, TAWOS gives the larger count. Neither source is ground truth. The likely causes are:
   - different snapshot dates (about 2016 versus about 2020);
   - sprints that include issues from Jira projects TAWOS did not mine;
   - undocumented filtering in the earlier dataset.
3. **Scope truncation.** A sprint can contain issues from projects outside TAWOS. Those issues are invisible here, and the effect can only be bounded indirectly. In 5.5% of matched sprints, TAWOS shows no issue where the other dataset shows some.
4. **Planned end date (`End_Date`) and `Start_Date` can be edited** in Jira, and only final values are stored. Planned length is therefore classed as *uncertain*, not strict.
5. **Assignee identities in the change log are pseudonymised.** The team composition at sprint start cannot be rebuilt.

## 4. Exclusions [logs/03_cleaning.json, logs/04_outcome.json]

| Step | Removed | Remaining |
|---|---|---|
| Raw sprint rows | — | 4,594 |
| Duplicate (repository, Jira id) rows | 416 (9.1%) | 4,178 |
| Sprint not CLOSED | 84 | 4,094 |
| Duration outside 1–60 days | 176 | 3,918 |
| No unresolved issue at start | 680 | 3,238 |
| Committed story points = 0 (all committed issues unestimated) | 656 | **2,582** |

Overall, 43.8% of raw sprint rows (2,012 of 4,594) are excluded, or 38.2% of unique sprints. The analysis sample is 2,582 sprints, attributed to 34 modal projects (25 projects have ≥30 sprints, covering 2,458 sprints), with start dates from February 2012 to October 2020.

## 5. Outcome defensibility
The primary definition from the protocol is used: underachieved = story points completed (from the committed scope, valued at sprint start) < story points committed. "Completed" requires the issue to be still in the sprint and resolved at the corrected `Complete_Date`.

- **Prevalence:** 86.6%. In the median sprint, 38.5% of committed points are completed; 23.4% of sprints complete none.
- **Zero-completion sprints are mostly real, not a boundary artefact.** Committed issues in those sprints were resolved a median 58.9 days after sprint close; only 1.9% were resolved within one day of close, and 20.2% were never resolved.
- **Pre-declared secondary outcome:** completion ratio < 0.5 (prevalence 59.6%). It is declared here, before modelling, to address how little room the primary outcome leaves.
- **Robustness definitions:**

  | Definition | Prevalence |
  |---|---|
  | Ratio < 0.9 | 84.5% |
  | Ratio < 0.7 | 75.4% |
  | Positive resolutions only | 88.6% |
  | Issue-count basis | 89.6% |
  | Raw clock or other grace windows | rerun with `04_outcome_construction.py --clock/--grace-hours` |

## 6. Decision
**PROCEED, with modified research questions.** Sprint-start scope *can* be rebuilt in an internally consistent way, so a strictly time-valid design is feasible. It is not equivalent to Jira's own sprint report: external agreement is moderate. The paper must therefore:
- add a measurement-validity research question (RQ0) and report the clock finding and the cross-check as results, not hide them;
- describe the outcome as "reconstructed from TAWOS change logs" and avoid calling it ground-truth sprint success;
- run sensitivity analyses on clock-measured sprints only, on alternative outcomes and on grace windows;
- validate across projects by project and also by repository, since projects inside one Jira instance share sprints.

**Revised research questions**
- **RQ0:** To what extent can sprint-start commitment and sprint outcome be reconstructed from a public Jira dump, and how consistent is the reconstruction internally and against an independent extraction?
- **RQ1–RQ4:** as in the protocol. RQ1 concerns predictability from strictly time-valid features; RQ2 compares strict with retrospective features; RQ3 covers temporal and cross-project generalisation; RQ4 covers calibration.
