# Deliverable 2: Literature evidence table and novelty assessment

**Verification method.** Each bibliographic record below was checked on 16 December 2026, against Crossref metadata, the publisher's page or the authors' institutional repository. The checks covered authors, year, title, venue, volume, issue, pages or article number, and DOI. Claims about methods come from the pages consulted.

**What was not read in full.** For Szava et al. (2026), the MDPI full text was read only up to the first 100,000 of 188,765 characters, because the page was truncated beyond that. Their Limitations and Conclusions sections were therefore summarised from the Methods, Results and Introduction. The other papers were read at abstract, methods-summary or repository-page level. This is a **targeted narrative review, not a systematic review**.

## A. Evidence table

| Study (verified) | Design / data | Prediction timing and validation | Key findings relevant here | Limitations relevant here |
|---|---|---|---|---|
| Szava, Sik-Lanyi & Guzsvinecz (2026), *Algorithms* 19(11), 987, doi:10.3390/a19110987 | Choetkiertikul et al. 5-family public sprint data: 3,834 board–sprint rows, 1,536 project::sprint groups | Prediction at the 0% (sprint-start) snapshot. "Strict" set of 5 predictors versus "Extended" set of 27. Repeated StratifiedGroupKFold (not temporal) plus leave-one-project-out | Strict best cross-project ROC-AUC 0.722, Extended 0.784. A model using committed velocity alone reached 0.736. Rankings were unstable; there was no post hoc calibration | The authors state that no valid chronological split was possible, that Extended availability at start is unverified, and that committed velocity is coupled to the target |
| Choetkiertikul et al. (2018), *IEEE TSE* 44(6), 551–573, doi:10.1109/TSE.2017.2693989 | Apache, JBoss, JIRA, MongoDB and Spring Jira data. Iteration and issue features at 0/30/50/80% of the sprint | Prediction during an ongoing iteration | Delivery capability can be predicted from iteration and issue features | The public files carry no chronology; feature timing is defined by the snapshot |
| Choetkiertikul et al. (2025), *IEEE TSE* 51(1), 220–242, doi:10.1109/TSE.2024.3509016 | Sprint2Vec: sprint, issue and developer representations | Prediction of sprint productivity and quality outcomes | Deep sprint characterisation (detail not checked beyond the abstract) | Not assessed for temporal leakage here |
| Tawosi, Al-Subaihin, Moussa & Sarro (2022), MSR, 707–711, doi:10.1145/3524842.3528029; data doi:10.5522/04/21308124 | TAWOS: 39 projects, 458,232 issues, timestamped change log, Sprint table | Dataset paper | Supplies the change-log chronology the Choetkiertikul files lack | Does not document clock conventions between tables (this study's finding) |
| Tawosi, Moussa & Sarro (2023), *IEEE TSE* 49(4), 2677–2697, doi:10.1109/TSE.2022.3228739 | Replication of Deep-SE story-point estimation | Within- and cross-project estimation | Deep-SE was not clearly better than simple baselines | Issue-level, not sprint-level |
| Pasuksmit, Thongtanunam & Karunasekera (2022), *Empirical Software Engineering* 27(6), 156, doi:10.1007/s10664-022-10192-9 | Story-point changes after sprint planning | Empirical study plus prediction | Story points change after sprint assignment; such changes can affect the sprint plan | Shows why final story-point values can leak |
| Kula, Greuter, van Deursen & Gousios (2022), *IEEE TSE* 48(9), 3573–3592, doi:10.1109/TSE.2021.3101192 | Mixed-methods case study at ING | — | Factors behind schedule deviation in large-scale agile development | Single industrial organisation |
| Kula et al. (2023), ESEC/FSE '23, 1012–1023, doi:10.1145/3611643.3616328 | ING epics | Dynamic (iterative) prediction | Delay patterns combined with Bayesian modelling | Epic level, proprietary data |
| Pérez Castillo, Orantes Jiménez & Letelier Torres (2024), *Information* 15(11), 726, doi:10.3390/info15110726 | Burndown-based progress and velocity classification | In-sprint monitoring | Machine learning used to grade sprint progress | Private data; in-sprint rather than start-of-sprint prediction |
| Helwerda (2024), PhD thesis, Leiden University, hdl:1887/4092508 | Industrial Scrum data (Grip on Software) | Temporal train/test split of sprints | Sprint-completion prediction with time-aware splits | Proprietary data |
| Falessi et al. (2020), *Empirical Software Engineering* 25(6), 4805–4830, doi:10.1007/s10664-020-09868-x | Defect classifiers | Walk-forward compared with cross-validation and bootstrap | Techniques that ignore time order give unrealistic estimates; walk-forward is recommended | Defect prediction, not sprints |
| Bangash et al. (2020), *Empirical Software Engineering* 25(6), 5047–5083, doi:10.1007/s10664-020-09878-9 | Cross-project defect prediction | Time-aware evaluation | Conclusions change across time periods ("time-travel") | Defect prediction |
| Herbold, Trautsch & Grabowski (2018), *IEEE TSE* 44(9), 811–833, doi:10.1109/TSE.2017.2724538 | Benchmark of 24 cross-project defect prediction approaches | Cross-project | Cross-project prediction is not yet good enough for practical use | Defect prediction |
| Kaufman et al. (2012), *ACM TKDD* 6(4), 1–21, doi:10.1145/2382577.2382579 | Methodology | — | Formal definition of leakage and learn–predict separation | General |
| Kapoor & Narayanan (2023), *Patterns* 4(9), 100804, doi:10.1016/j.patter.2023.100804 | Survey and taxonomy | — | Leakage is widespread; once corrected, complex models often do no better than logistic regression | General |
| Van Calster et al. (2019), *BMC Medicine* 17, 230, doi:10.1186/s12916-019-1466-7 | Methodology | — | Calibration is often overlooked, and poor calibration can mislead decisions | Clinical framing |
| Collins et al. (2024), *BMJ* 385, e078378, doi:10.1136/bmj-2023-078378 | TRIPOD+AI reporting guideline | — | Reporting standards for regression and machine-learning prediction models | Clinical framing; used here as a reporting template |
| Niculescu-Mizil & Caruana (2005), ICML, 625–632, doi:10.1145/1102351.1102430 | Methodology | — | Platt scaling and isotonic recalibration | General |

## B. Novelty comparison

| Dimension | Previous studies | This study | Overlap or difference |
|---|---|---|---|
| Sprint-risk prediction | Choetkiertikul 2018; Szava 2026 | Independent evaluation on a different dataset (TAWOS) | Overlap: the task and the strict/retrospective framing were introduced by Szava 2026 |
| Predictor availability | Szava: availability of Extended predictors unverifiable | Every feature is rebuilt at t0 from timestamped change logs, and its timestamp basis is audited | **Differs:** availability is verified rather than assumed |
| Data leakage | Szava: conceptual Strict/Extended split | Measured: 13.3% of committed issues have final story points differing from start; scope added after start equals 74.7% of committed issue counts | **Differs:** quantified empirically |
| Validation | Szava: stated that no temporal split was possible | Rolling-origin 2016–2020, plus random cross-validation for contrast | **Differs:** temporal validation becomes feasible |
| Cross-project | Szava: leave-one-project-out over 5 families | Leave-one-project-out (23 projects) **and** leave-one-repository-out; pooled versus within-project decomposition | Extends |
| Calibration | Szava: diagnostics only, no recalibration | Intercept and slope under temporal drift; Platt, isotonic and intercept-only updates on a recent window | Extends |
| Measurement validity | Not examined | **New:** clock misalignment between TAWOS tables (34.5% of measured sprints aligned) and a cross-check against an independent extraction (ρ = 0.64 for issue counts) | **New** |
| Target–predictor coupling | Szava flagged committed velocity | Confirmed: strict features add nothing over commitment size *within projects* (ΔAUC −0.002) | Corroborates, with a sharper decomposition |

**Gap judgement.** The contribution does not rest on using a different algorithm. It rests on three things:
- making temporal validation possible for the first time on public sprint data, by rebuilding state from change logs;
- showing that this rebuild has measurable, previously undocumented validity limits;
- showing that headline pooled discrimination is mostly between-project and commitment-size signal.

The paper does not repeat Szava et al. (2026). It shares their framing and credits it.

**Grey literature disclosure.** A web search found several non-peer-reviewed GitHub course projects that rebuild TAWOS sprint state from the change log (for example, repositories describing "sprint state rebuilt from the Jira change log"). They are not scholarly sources and are not cited as evidence, but they show the reconstruction idea is not unique. The paper's novelty claim is limited accordingly: it is the first *peer-review-intended* study to document clock alignment, external agreement, and temporal versus within-project validity.

## C. Expansion after pre-submission review (16 December 2026)

The reference list was expanded from 18 to 56 entries. Each new entry was checked by exact DOI lookup in OpenAlex, which uses Crossref-derived metadata. Crossref's own API returned HTTP 429 rate limits during this session. Authors, title, venue, volume, issue and pages were compared against the intended work; the full audit trail is in `logs/16_reference_verification.json` and `logs/16b_doi_verification.json`. Where OpenAlex gave the online-first year, the APA entry uses the issue year.

Lu et al. (2019, *IEEE TKDE*) was dropped because its volume and pages could not be verified.

New references, by theme:

| Theme | Studies | Use in the paper |
|---|---|---|
| Agile context | Dingsøyr et al. 2012; Hoda et al. 2018; Moe et al. 2010; Heikkilä et al. 2017 | Framing |
| Effort / story points | Usman et al. 2014; Porru et al. 2016; Choetkiertikul et al. 2019; Fu & Tantithamthavorn 2023; Kocaguneli et al. 2012; Sarro et al. 2016 | Related work |
| Sprint / delay prediction | Choetkiertikul et al. 2017 | Related work |
| Data quality of mined repositories | Aranda & Venolia 2009; Bird et al. 2009; Herzig et al. 2013; Kalliamvakou et al. 2016; Herbold et al. 2020; Fan et al. 2021 | Interpreting RQ0 |
| Jira datasets | Ortu et al. 2015; Montgomery et al. 2022 | Context |
| Realistic / temporal evaluation | Tantithamthavorn et al. 2017; Shepperd et al. 2014; Menzies & Shepperd 2012; Jimenez et al. 2019; Tan et al. 2015; Cabral et al. 2019; McIntosh & Kamei 2018 | Validation design and discussion |
| Drift | Gama et al. 2014 | Calibration discussion |
| Cross-project transfer | Zimmermann et al. 2009; Hosseini et al. 2019 | RQ3 |
| Prediction-model evaluation | Brier 1950; Steyerberg et al. 2010; Steyerberg & Vergouwe 2014; Riley et al. 2019, 2024; Vickers & Elkin 2006; Saito & Rehmsmeier 2015 | Metrics and benchmarks |
| Interpretation / imbalance | Jiarpakdee et al. 2022; Tantithamthavorn et al. 2020 | Methods justification |

**Not done.** The full texts of the new references were not read. They are cited for their established, abstract-level findings, and the author should confirm each characterisation before submission.
