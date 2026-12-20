"""26_tawos_clock_check.py  Measure the clock of TAWOS change-log timestamps against the live tracker histories.
Matching (one-to-one): an event in TAWOS and an event in the live history match only if they belong to the same
issue and field AND have the same transition values:
  - resolution:   same from/to resolution name;
  - Story Points: same from/to numeric value;
  - Sprint:       same from/to sprint-id sets (server trackers only: Atlassian, MongoDB; Jira Cloud renumbered sprint ids).
Candidates must lie within +-14 h of each other (documented tolerance, wider than any plausible clock offset).
Within each (issue, field, transition) group, pairs are formed greedily by smallest absolute time difference, each event
used at most once.  Unmatched events stay unmatched.  Each matched pair is compared with the UK clock
(Europe/London offset at the event's true UTC time).
Sensitivity: the same pairing done by global minimum-cost assignment (Hungarian method, scipy) within each
(issue, field, transition) group instead of greedy; results for both are written to the summary.
Usage: python -I 26_tawos_clock_check.py <project_dir> <raw_dir> <jira_targets.json> <out_pairs.csv> <out_summary.csv> <out_unmatched.csv>"""
import json, os, sys, re, datetime as dt
from zoneinfo import ZoneInfo
import pandas as pd
P, RAW, TG, OUT, OUTS, OUTU = sys.argv[1:7]
import numpy as np
from scipy.optimize import linear_sum_assignment
UK = ZoneInfo('Europe/London'); TOL_H = 14
def ts(s):
    s = re.sub(r'([+-]\d\d)(\d\d)$', r'\1:\2', s.replace('Z', '+00:00'))
    return dt.datetime.fromisoformat(s).astimezone(dt.timezone.utc).replace(tzinfo=None)
def num(v):
    try: return None if v in (None, '') else round(float(v), 6)
    except ValueError: return v
def idset(v): return tuple(sorted(int(x) for x in re.findall(r'\d+', str(v or ''))))
def nm(v): return None if v is None or (isinstance(v, float) and pd.isna(v)) or v == '' else str(v).strip()
SERVER = {'Atlassian', 'MongoDB'}
tg = json.load(open(TG)); REPO = {x['key']: x['repo'] for x in tg['issues']}
MAN = pd.read_csv(os.path.join(RAW, 'manifest.csv')); MAN = MAN[MAN.http_status.astype(str) == '200']
I = pd.read_parquet(os.path.join(P, 'data/processed/extract_issue.parquet'))[['Issue_ID', 'Issue_Key']]
CH = {t: pd.read_parquet(os.path.join(P, f'data/processed/extract_chg_{t}.parquet')) for t in ('sprint', 'sp', 'res')}
pairs, unmatched, hpairs = [], [], []
for key in MAN.issue_key.unique():
    repo = REPO[key]; m = MAN[MAN.issue_key == key]
    issue = json.load(open(os.path.join(RAW, m[m.part == 'issue'].file.iloc[0])))
    hist = issue.get('changelog', {}).get('histories', [])
    for fn in m[m.part.str.startswith('changelog')].file: hist += json.load(open(os.path.join(RAW, fn))).get('values', [])
    live = []
    for h in hist:
        for it in h['items']:
            f = it['field']
            if f == 'resolution': live.append(('res', (nm(it.get('fromString')), nm(it.get('toString'))), ts(h['created'])))
            elif f == 'Story Points': live.append(('sp', (num(it.get('fromString')), num(it.get('toString'))), ts(h['created'])))
            elif f == 'Sprint' and repo in SERVER: live.append(('sprint', (idset(it.get('from')), idset(it.get('to'))), ts(h['created'])))
    iid = I[I.Issue_Key == key].Issue_ID
    if iid.empty: continue
    taw = []
    for t, C in CH.items():
        if t == 'sprint' and repo not in SERVER: continue
        for _, r in C[C.Issue_ID == iid.iloc[0]].iterrows():
            k = ((idset(r.From_Value), idset(r.To_Value)) if t == 'sprint' else
                 (num(r.From_String), num(r.To_String)) if t == 'sp' else (nm(r.From_String), nm(r.To_String)))
            taw.append((t, k, pd.Timestamp(r.Creation_Date).to_pydatetime()))
    cand = sorted(((abs((tt - lt).total_seconds()), i, j) for i, (tf, tk, tt) in enumerate(taw) for j, (lf, lk, lt) in enumerate(live)
                   if tf == lf and tk == lk and abs((tt - lt).total_seconds()) <= TOL_H * 3600))
    # sensitivity: global minimum-cost assignment within each (field, transition) group
    groups = {}
    for i, (tf, tk, tt) in enumerate(taw): groups.setdefault((tf, tk), [[], []])[0].append(i)
    for j, (lf, lk, lt) in enumerate(live):
        if (lf, lk) in groups: groups[(lf, lk)][1].append(j)
    for (gf, gk), (ti, lj) in groups.items():
        if not ti or not lj: continue
        BIG = 1e12
        Cm = np.array([[abs((taw[i][2] - live[j][2]).total_seconds()) if abs((taw[i][2] - live[j][2]).total_seconds()) <= TOL_H * 3600 else BIG for j in lj] for i in ti])
        rr, cc = linear_sum_assignment(Cm)
        for a, b in zip(rr, cc):
            if Cm[a, b] >= BIG: continue
            tt, lt = taw[ti[a]][2], live[lj[b]][2]
            uk = lt.replace(tzinfo=dt.timezone.utc).astimezone(UK).utcoffset().total_seconds() / 3600
            d = (tt - lt).total_seconds() / 3600
            hpairs.append(dict(matches_uk_clock=abs(d - uk) <= 1 / 60, uk_offset_h=uk))
    ui, uj = set(), set()
    for _, i, j in cand:
        if i in ui or j in uj: continue
        ui.add(i); uj.add(j)
        tf, tk, tt = taw[i]; lt = live[j][2]
        uk = lt.replace(tzinfo=dt.timezone.utc).astimezone(UK).utcoffset().total_seconds() / 3600
        d = (tt - lt).total_seconds() / 3600
        pairs.append(dict(issue=key, repo=repo, field=tf, transition=str(tk), live_utc=lt, tawos_time=tt, diff_h=round(d, 4),
                          uk_offset_h=uk, matches_uk_clock=abs(d - uk) <= 1 / 60, matches_utc=abs(d) <= 1 / 60))
    for i, e in enumerate(taw):
        if i not in ui: unmatched.append(dict(issue=key, repo=repo, side='TAWOS', field=e[0], transition=str(e[1]), time=e[2], clock='TAWOS as stored'))
    for j, e in enumerate(live):
        if j not in uj: unmatched.append(dict(issue=key, repo=repo, side='live', field=e[0], transition=str(e[1]), time=e[2], clock='UTC'))
Pp = pd.DataFrame(pairs); U = pd.DataFrame(unmatched); Pp.to_csv(OUT, index=False)
Pp['uk_season'] = Pp.uk_offset_h.map({1.0: 'BST (UTC+1)', 0.0: 'GMT (UTC+0)'})
S = Pp.groupby(['repo', 'uk_season']).agg(pairs=('issue', 'size'), matches_uk_clock=('matches_uk_clock', 'mean'), matches_utc=('matches_utc', 'mean')).round(3)
tot = Pp.groupby('uk_season').agg(pairs=('issue', 'size'), matches_uk_clock=('matches_uk_clock', 'mean'), matches_utc=('matches_utc', 'mean')).round(3)
H = pd.DataFrame(hpairs)
S = S.reset_index(); S['method'] = 'greedy (primary)'
hs = pd.DataFrame([dict(repo='ALL', uk_season='ALL', pairs=len(H), matches_uk_clock=round(H.matches_uk_clock.mean(), 4), matches_utc=None, method='minimum-cost assignment (sensitivity)'),
                   dict(repo='ALL', uk_season='ALL', pairs=len(Pp), matches_uk_clock=round(Pp.matches_uk_clock.mean(), 4), matches_utc=None, method='greedy (primary)')])
pd.concat([S, hs]).to_csv(OUTS, index=False); U.to_csv(OUTU, index=False)
print(S); print(tot); print('minimum-cost assignment:', len(H), 'pairs, matching UK clock', int(H.matches_uk_clock.sum()))
print('matched pairs', len(Pp), '| all matching UK clock:', round(Pp.matches_uk_clock.mean(), 4), '| unmatched:', U.groupby(['side']).size().to_dict())
print(Pp[~Pp.matches_uk_clock][['issue', 'field', 'diff_h', 'uk_offset_h']].head(20).to_string())
