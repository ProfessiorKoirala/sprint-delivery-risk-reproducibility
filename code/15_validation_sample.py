"""15_validation_sample.py
Draws a documented random sample for MANUAL validation of the sprint-start reconstruction against the
public Jira trackers, and writes outputs/validation/manual_validation_sheet.xlsx.

Sampling (seed 42): analysis sprints are stratified by repository; each repository with analysis sprints
gets max(1, round(24 * share)) sprints, total trimmed/padded to 24 by largest share. Within each sprint,
up to 10 issues are sampled: up to 7 committed issues and up to 3 issues added after start (fewer when the
sprint has fewer), so that both sides of the commitment boundary are checked.
The checker records raw facts from Jira (times as displayed, one consistent timezone); formulas derive
the observed classification and agreement with the reconstruction. Automated checking was not attempted:
Apache Jira disallows automated access (robots), and the study does not circumvent such restrictions.
"""
import os
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from common import P

rng = np.random.default_rng(42)
F = pd.read_parquet(P("data", "processed", "features.parquet"))
pairs = pd.read_parquet(P("data", "processed", "pairs.parquet"))
iss = pd.read_parquet(P("data", "processed", "extract_issue.parquet")).set_index("Issue_ID")
proj = pd.read_parquet(P("data", "processed", "extract_project.parquet")).set_index("Project_ID")
spr = pd.read_parquet(P("data", "processed", "sprints_clean.parquet")).set_index("ID")
off = pd.read_parquet(P("data", "processed", "sprint_clock_offset.parquet")).set_index("ID")["offset_h"]
URL = {"Spring": "https://jira.spring.io/", "Sonatype": "https://issues.sonatype.org/", "Apache": "https://issues.apache.org/jira/",
       "Appcelerator": "https://jira.appcelerator.org/", "Atlassian": "https://jira.atlassian.com/", "Hyperledger": "https://jira.hyperledger.org/",
       "Lsstcorp": "https://jira.lsstcorp.org/", "Lyrasis": "https://jira.lyrasis.org/", "MongoDB": "https://jira.mongodb.org/",
       "Moodle": "https://tracker.moodle.org/", "Mulesoft": "https://www.mulesoft.org/jira/", "DNNTracker": "https://dnntracker.atlassian.net/"}
F["repo"] = F["modal_project"].map(proj["Repository"])

N = 24
share = F["repo"].value_counts(normalize=True)
alloc = (share * N).round().clip(lower=1).astype(int)
while alloc.sum() > N: alloc[alloc.idxmax()] -= 1
while alloc.sum() < N: alloc[share.idxmax()] += 1
S = pd.concat([F[F.repo == r].sample(n=int(k), random_state=int(rng.integers(1e9))) for r, k in alloc.items()])
S = S.sort_values(["repo", "t0"]).reset_index(drop=True)
S["sample_no"] = np.arange(1, len(S) + 1)

rows = []
for _, s in S.iterrows():
    p = pairs[pairs.sprint_dbid == s.sprint_dbid]
    com, add = p[p.committed], p[p.added]
    k_add = min(3, len(add)); k_com = min(10 - k_add, len(com))
    pick = pd.concat([com.sample(n=k_com, random_state=int(rng.integers(1e9))), add.sample(n=k_add, random_state=int(rng.integers(1e9)))])
    for _, r in pick.iterrows():
        key = iss.loc[r.Issue_ID, "Issue_Key"]
        rows.append({"sample_no": s.sample_no, "sprint": spr.loc[s.sprint_dbid, "Name"], "issue_key": key,
                     "url": URL[s.repo] + "browse/" + key, "recon_class": "committed" if r.committed else "added",
                     "recon_sp": (None if pd.isna(r.sp_t0) else float(r.sp_t0)) if r.committed or True else None,
                     "recon_completed": ("Y" if r.completed else "N") if r.committed else "n/a"})
I = pd.DataFrame(rows)
os.makedirs(P("outputs", "validation"), exist_ok=True)
S[["sample_no", "repo", "sprint_dbid"]].to_csv(P("outputs", "validation", "sample_manifest.csv"), index=False)
I.to_csv(P("outputs", "validation", "sample_issues.csv"), index=False)

# ---------------- workbook ----------------
A = "Arial"; HF = Font(name=A, bold=True, color="FFFFFF"); BF = Font(name=A); IT = Font(name=A, italic=True, color="555555")
HFILL = PatternFill("solid", fgColor="1F3864"); INP = PatternFill("solid", fgColor="FFFF00"); CALC = PatternFill("solid", fgColor="E7E6E6")
wb = Workbook()

def header(ws, cols, widths):
    for j, (c, w) in enumerate(zip(cols, widths), 1):
        x = ws.cell(row=1, column=j, value=c); x.font = HF; x.fill = HFILL; x.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[x.column_letter].width = w
    ws.row_dimensions[1].height = 45; ws.freeze_panes = "A2"

# Legend
L = wb.active; L.title = "Legend"
txt = [
    ("Manual validation of the sprint-start reconstruction", True),
    ("Purpose: check, for a random sample of sprints, whether each issue was really in the sprint at its start (committed) or added later, its story points at start, and whether it was completed by sprint close.", False),
    ("Sample: 24 sprints stratified by repository (seed 42; script code/15_validation_sample.py), up to 7 committed + 3 added issues per sprint.", False),
    ("Yellow cells = enter what Jira shows. Grey cells = formulas, do not edit. White cells = this study's reconstruction.", False),
    ("Use ONE timezone throughout (Jira shows times in your profile timezone). Record it in Sprints!Q.", False),
    ("Sprints tab: open the board's sprint report if public (or infer from issue histories); enter sprint start and complete as shown, or 'unreachable'.", False),
    ("Issues tab, per issue (open the URL, History tab):", False),
    ("  Added to sprint at = time of the History entry that added THIS sprint to the Sprint field; if no such entry (issue created inside the sprint), enter the issue's Created time.", False),
    ("  SP at sprint start = Story Points value in effect at sprint start (from History); leave blank if none.", False),
    ("  Resolved at = first time Resolution was set (blank if never). Still in sprint at close = Y/N (N if History shows this sprint removed before close).", False),
    ("  Record Unverifiable in Notes if the issue or tracker cannot be opened; leave its other yellow cells blank (it is then excluded from agreement).", False),
    ("Agreement figures appear on the Summary tab. Report all disagreements and unverifiable cases in the paper.", False),
    ("", False), ("Example of a filled issue row (NOT part of the sample):", True)]
for i, (t, b) in enumerate(txt, 1):
    c = L.cell(row=i, column=1, value=t); c.font = Font(name=A, bold=b, size=12 if i == 1 else 10); c.alignment = Alignment(wrap_text=True)
L.column_dimensions["A"].width = 120
ex_cols = ["Issue key", "Recon class", "Recon SP", "Recon completed", "Added to sprint at", "SP at sprint start", "Resolved at", "Still in sprint at close", "Notes"]
ex_vals = ["MESOS-1234", "committed", 3, "Y", "2016-03-07 09:12", 3, "2016-03-15 16:40", "Y", "History: Sprint set 07/Mar/16 9:12 AM (sprint started 9:30 AM)"]
for j, (h, v) in enumerate(zip(ex_cols, ex_vals), 1):
    L.cell(row=16, column=j + 1 if False else j, value=h).font = Font(name=A, bold=True)
    L.cell(row=17, column=j, value=v).font = IT
L.cell(row=15, column=1).font = Font(name=A, bold=True)

# Sprints
W = wb.create_sheet("Sprints")
cols = ["Sample #", "Repository", "Project", "Sprint name", "Jira sprint id", "Tracker", "TAWOS Start_Date (raw)", "TAWOS Complete_Date (raw)",
        "Clock offset applied (h)", "Recon committed issues", "Recon committed SP", "Recon completed SP", "Recon underachieved",
        "Tracker reachable? (Y/N)", "Jira sprint start (as shown)", "Jira sprint complete (as shown)", "Timezone used", "Issues checked", "Issues verifiable"]
header(W, cols, [8, 13, 12, 24, 10, 30, 19, 19, 10, 10, 10, 10, 11, 11, 19, 19, 12, 10, 10])
for i, s in S.iterrows():
    r = i + 2
    o = off.get(s.sprint_dbid, np.nan)
    vals = [int(s.sample_no), s.repo, proj.loc[s.modal_project, "Project_Key"], spr.loc[s.sprint_dbid, "Name"], int(spr.loc[s.sprint_dbid, "JiraID"]),
            URL[s.repo], spr.loc[s.sprint_dbid, "Start_Date"].to_pydatetime(), spr.loc[s.sprint_dbid, "Complete_Date"].to_pydatetime(),
            (round(float(o), 2) if not pd.isna(o) else "imputed"), int(round(np.expm1(s.s_log_n_committed))), float(s.committed_sp),
            float(s.completed_sp), "Y" if s.underachieved else "N"]
    for j, v in enumerate(vals, 1):
        c = W.cell(row=r, column=j, value=v); c.font = BF
        if j in (7, 8): c.number_format = "yyyy-mm-dd hh:mm"
    for j in (14, 15, 16, 17):
        c = W.cell(row=r, column=j); c.fill = INP; c.font = BF
        if j in (15, 16): c.number_format = "yyyy-mm-dd hh:mm"
    W.cell(row=r, column=18, value=f'=COUNTIF(Issues!$A:$A,A{r})').fill = CALC
    W.cell(row=r, column=19, value=f'=COUNTIFS(Issues!$A:$A,A{r},Issues!$H:$H,"<>")').fill = CALC
dv = DataValidation(type="list", formula1='"Y,N"', allow_blank=True); W.add_data_validation(dv); dv.add(f"N2:N{len(S)+1}")

# Issues
X = wb.create_sheet("Issues")
cols = ["Sample #", "Sprint name", "Issue key", "Open in Jira", "Recon class", "Recon SP at start", "Recon completed",
        "Added to sprint at", "SP at sprint start", "Resolved at", "Still in sprint at close (Y/N)", "Notes",
        "Observed class", "Observed completed", "Class agrees", "SP agrees", "Completed agrees"]
header(X, cols, [8, 22, 14, 12, 11, 10, 10, 18, 10, 18, 11, 40, 11, 11, 9, 9, 10])
for i, r_ in I.iterrows():
    r = i + 2
    vals = [int(r_.sample_no), r_.sprint, r_.issue_key, f'=HYPERLINK("{r_.url}","open")', r_.recon_class, r_.recon_sp, r_.recon_completed]
    for j, v in enumerate(vals, 1):
        X.cell(row=r, column=j, value=v).font = BF
    for j in (8, 9, 10, 11, 12):
        c = X.cell(row=r, column=j); c.fill = INP; c.font = BF
        if j in (8, 10): c.number_format = "yyyy-mm-dd hh:mm"
    st = f'INDEX(Sprints!$O:$O,MATCH(A{r},Sprints!$A:$A,0))'; ct = f'INDEX(Sprints!$P:$P,MATCH(A{r},Sprints!$A:$A,0))'
    f = {13: f'=IF(OR(H{r}="",{st}=""),"",IF(H{r}<={st},"committed","added"))',
         14: f'=IF(OR(M{r}<>"committed",{ct}=""),IF(M{r}="added","n/a",""),IF(AND(J{r}<>"",J{r}<={ct},K{r}="Y"),"Y","N"))',
         15: f'=IF(M{r}="","",IF(M{r}=E{r},1,0))',
         16: f'=IF(OR(M{r}<>"committed",E{r}<>"committed"),"",IF(AND(I{r}="",F{r}=""),1,IF(OR(I{r}="",F{r}=""),0,IF(ABS(I{r}-F{r})<0.001,1,0))))',
         17: f'=IF(OR(N{r}="",N{r}="n/a",G{r}="n/a"),"",IF(N{r}=G{r},1,0))'}
    for j, v in f.items():
        c = X.cell(row=r, column=j, value=v); c.fill = CALC; c.font = BF
dv2 = DataValidation(type="list", formula1='"Y,N"', allow_blank=True); X.add_data_validation(dv2); dv2.add(f"K2:K{len(I)+1}")

# Summary
Y = wb.create_sheet("Summary")
summ = [("Sampled sprints", f"=COUNTA(Sprints!A2:A{len(S)+1})", "0"),
        ("Sprints with reachable tracker", '=COUNTIF(Sprints!N:N,"Y")', "0"),
        ("Sampled issues", f"=COUNTA(Issues!C2:C{len(I)+1})", "0"),
        ("Issues classified from Jira", '=COUNT(Issues!O:O)', "0"),
        ("Commitment classification agreement", '=IFERROR(AVERAGE(Issues!O:O),"")', "0.0%"),
        ("Story points at start agreement (committed issues)", '=IFERROR(AVERAGE(Issues!P:P),"")', "0.0%"),
        ("Completion agreement (committed issues)", '=IFERROR(AVERAGE(Issues!Q:Q),"")', "0.0%"),
        ("Recon committed, Jira says added", '=COUNTIFS(Issues!E:E,"committed",Issues!M:M,"added")', "0"),
        ("Recon added, Jira says committed", '=COUNTIFS(Issues!E:E,"added",Issues!M:M,"committed")', "0")]
Y.column_dimensions["A"].width = 48; Y.column_dimensions["B"].width = 14
Y.cell(row=1, column=1, value="Summary (updates as the Issues tab is filled)").font = Font(name=A, bold=True, size=12)
for i, (lab, fml, nf) in enumerate(summ, 3):
    Y.cell(row=i, column=1, value=lab).font = BF
    c = Y.cell(row=i, column=2, value=fml); c.font = BF; c.fill = CALC; c.number_format = nf
wb.move_sheet("Summary", offset=-2)
out = P("outputs", "validation", "manual_validation_sheet.xlsx")
wb.save(out)
print(len(S), "sprints;", len(I), "issues;", I.recon_class.value_counts().to_dict()); print(S.repo.value_counts().to_dict())
