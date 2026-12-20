"""27_fill_workbook.py  Enter the live-tracker evidence into the validation workbook (v7 -> v8).
Usage: python -I 27_fill_workbook.py <v7.xlsx> <jira_validation_results.csv> <out.xlsx>"""
import sys, datetime as dt
import openpyxl, pandas as pd
from openpyxl.styles import Font
SRC, RES, OUT = sys.argv[1:4]
wb = openpyxl.load_workbook(SRC); T, S, I, L = wb['Trackers'], wb['Sprints'], wb['Issues'], wb['Legend']
R = pd.read_csv(RES, parse_dates=['api_start', 'api_close', 'added_at', 'created', 'first_resolved'])
F = Font(name='Arial'); DAY = '2026-12-18'
AUTO = {'MongoDB': 'jira.mongodb.org', 'Atlassian': 'jira.atlassian.com', 'Moodle': 'moodle.atlassian.net (tracker.moodle.org)', 'Lsstcorp': 'rubinobs.atlassian.net (jira.lsstcorp.org)'}
OFF = {'Appcelerator': 'jira.appcelerator.org', 'Hyperledger': 'jira.hyperledger.org', 'Mulesoft': 'www.mulesoft.org/jira', 'Sonatype': 'issues.sonatype.org', 'Spring': 'jira.spring.io'}
for r in range(2, 12):
    rep = T[f'A{r}'].value
    if rep in AUTO:
        vals = ('Y', 'Y', 'N', 'UTC (REST API, ISO offsets)', DAY,
                f'Public REST API at {AUTO[rep]} (robots.txt permits /rest/; checked {DAY}). Sprint report needs login, but each issue\'s Sprint field gives the sprint start/complete times.')
    elif rep in OFF:
        vals = ('N', 'N', 'N', '', DAY, f'{OFF[rep]} no longer online ({DAY}); history cannot be checked.')
    else:  # Apache
        vals = ('Y', 'Y', 'N', 'UTC', '2026-12-16', 'Checked by hand (MESOS-6905 screenshot). robots.txt disallows automated access, so no other Apache issue was checked automatically. Sprint report needs login.')
    for c, v in zip('DEFGHI', vals): T[f'{c}{r}'] = v; T[f'{c}{r}'].font = F
# Sprints: independent dates from the live tracker (UTC), with the clock correction shown by carry-over moves
sp = R.drop_duplicates('sample').set_index('sample')
for r in range(2, 26):
    n = S[f'A{r}'].value
    if n in sp.index and pd.notna(sp.loc[n, 'api_start']):
        sh = int(sp.loc[n, 'clock_shift_applied_h'])
        S[f'O{r}'] = (sp.loc[n, 'api_start'] + pd.Timedelta(hours=sh)).to_pydatetime().replace(microsecond=0)
        S[f'P{r}'] = (sp.loc[n, 'api_close'] + pd.Timedelta(hours=sh)).to_pydatetime().replace(microsecond=0)
        S[f'Q{r}'] = ('UTC. Live tracker sprint dates (retrieved ' + DAY + ')' + (f'; shifted {sh:+d} h because {int(sp.loc[n, "n_carry_moves"])} carry-over moves from '
                      f'{int(sp.loc[n, "n_carry_issues"])} issues all occur {sp.loc[n, "carry_offset_h"]:+.3f} h from the recorded close' if sh else '; no shift') + '.')
        for c in 'OPQ': S[f'{c}{r}'].font = F
        S[f'O{r}'].number_format = S[f'P{r}'].number_format = 'yyyy-mm-dd hh:mm'
# Issues
res = R.set_index('row')
for r in range(2, 187):
    key = I[f'C{r}'].value; n = I[f'A{r}'].value
    rep = S[f'B{n + 1}'].value
    if r in res.index:
        x = res.loc[r]
        if str(x.obs_class).startswith('unverifiable'):
            I[f'L{r}'] = (f'Unverifiable: live history gap. The issue is in this sprint, but the tracker logs no addition (history lost in the '
                          f'Jira Cloud migration; TAWOS has the event). Source {x.source}, retrieved {x.retrieved_utc}.')
        else:
            I[f'H{r}'] = x.added_at.to_pydatetime().replace(microsecond=0)
            committed = x.obs_class == 'committed' or x.recon_class == 'committed'
            if committed:
                I[f'I{r}'] = ('none' if pd.isna(x.obs_sp_t0) else float(x.obs_sp_t0)) if x.sp_field_available else 'n/a'
                I[f'J{r}'] = 'never' if pd.isna(x.first_resolved) else x.first_resolved.to_pydatetime().replace(microsecond=0)
                I[f'K{r}'] = 'Y' if x.member_close_60 else 'N'
            note = (f'Live tracker change history via public REST API ({x.source}, retrieved {x.retrieved_utc}; raw response and SHA-256 in jira_raw_manifest.csv); all times UTC. '
                    f'Sprint added {"at creation" if x.added_at == x.created else "by a logged Sprint-field change"}; '
                    f'{int(x.n_sprint_events)} Sprint, {int(x.n_sp_events)} Story Points and {int(x.n_res_events)} resolution events.')
            if committed and not x.sp_field_available: note += ' Story points: n/a (this tracker does not expose the Story Points field and the history has no change), so not checkable.'
            if x.reopened: note += ' Issue was reopened at some point; resolution state at close checked from the full history.'
            I[f'L{r}'] = note
        for c in 'HIJKL': I[f'{c}{r}'].font = F
        I[f'H{r}'].number_format = I[f'J{r}'].number_format = 'yyyy-mm-dd hh:mm'
    elif key == 'MESOS-6905':
        pass
    elif rep == 'Apache':
        I[f'L{r}'] = I[f'L{r}'].value or 'Unverifiable: issues.apache.org disallows automated access in robots.txt (request blocked by the script, 18 Dec 2026); not checked by hand.'
        I[f'L{r}'].font = F
    else:
        I[f'L{r}'] = f'Unverifiable: tracker no longer online ({DAY}).'; I[f'L{r}'].font = F
L['A1'] = ('VERSION 8 (18 Dec 2026). Version 7 plus evidence: 69 issues on the 4 trackers that permit automated access were checked against the '
           'live change history (scripts 24-27; robots.txt checked in code; raw responses hashed); MESOS-6905 by hand. Same 24 sprints and 185 issues.')
L['A1'].font = Font(name='Arial', bold=True)
wb.save(OUT); print('saved', OUT)
