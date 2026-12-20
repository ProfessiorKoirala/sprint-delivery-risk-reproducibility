"""25b_score_no_clock_shift.py  Sensitivity run: identical to 25 but never shifts sprint times.
  Rebuild each sampled issue's sprint-start state from the live tracker's change history
(independently of TAWOS) and compare with the study's reconstruction.  All times UTC.
Rules (same as the study): t0 = sprint start + 5 min; committed = member at t0 and unresolved at t0;
added = first entered the sprint after t0 and no later than close; completed = member at close-60 s and resolved at close.
Usage: python -I 25_score_jira_history.py <jira_targets.json> <jira_api_dir> <out.csv>"""
import json, sys, os, re, datetime as dt
import pandas as pd
T, D, OUT = sys.argv[1:4]
UTC = dt.timezone.utc
def ts(s):
    if s is None: return None
    s = s.replace('Z', '+00:00')
    s = re.sub(r'([+-]\d\d)(\d\d)$', r'\1:\2', s)
    return dt.datetime.fromisoformat(s).astimezone(UTC).replace(tzinfo=None)
def ids(s): return set(int(x) for x in re.findall(r'\d+', s or ''))
def parse_sprints(v):
    out = []
    for e in (v or []):
        if isinstance(e, dict):
            out.append(dict(id=e.get('id'), name=e.get('name'), start=ts(e.get('startDate')), activated=ts(e.get('activatedDate')), complete=ts(e.get('completeDate'))))
        else:
            g = lambda k: (re.search(k + r'=([^,\]]*)', e) or [None, None])[1]
            nz = lambda x: None if x in (None, '<null>') else x
            out.append(dict(id=int(g('id')), name=g('name'), start=ts(nz(g('startDate'))), activated=ts(nz(g('activatedDate'))), complete=ts(nz(g('completeDate')))))
    return out
tg = json.load(open(T)); SP = tg['sprints']
MAN = pd.read_csv(os.path.join(D, 'manifest.csv'))
MAN = MAN[MAN.http_status.astype(str) == '200']
REPO = {x['key']: x['repo'] for x in tg['issues']}
def load(key):
    m = MAN[MAN.issue_key == key]
    if m.empty: return None
    issue = json.load(open(os.path.join(D, m[m.part == 'issue'].file.iloc[0])))
    hist = issue.get('changelog', {}).get('histories', []) if 'changelog' in issue else []
    for fn in m[m.part.str.startswith('changelog')].file: hist += json.load(open(os.path.join(D, fn))).get('values', [])
    base = m.url.iloc[0].split('/rest/')[0]
    return {'key': key, 'repo': REPO[key], 'base': base, 'retrieved_utc': m[m.part == 'issue'].retrieved_utc.iloc[0], 'issue': issue, 'histories': hist}
LOADED = {k: load(k) for k in MAN.issue_key.unique()}
GLOBAL = {}
for jj in LOADED.values():
    nm = jj['issue'].get('names', {}); fid_ = {v: k for k, v in nm.items()}
    for c in parse_sprints(jj['issue']['fields'].get(fid_.get('Sprint'))): GLOBAL[(jj['repo'], c['id'])] = c
# carry-over offset: Sprint-field events that add another sprint while keeping this one, within 12 h of the recorded close
CARRY = {}
for jj in LOADED.values():
    for h in jj['histories']:
        for it in h['items']:
            if it['field'] != 'Sprint': continue
            a, b = ids(it.get('from')), ids(it.get('to'))
            for sid_ in a & b:
                if b - a: CARRY.setdefault((jj['repo'], sid_), []).append((ts(h['created']), jj['key']))
rows = []
for x in tg['issues']:
    j = LOADED.get(x['key'])
    if j is None: continue
    iss = j['issue']; F = iss['fields']; names = iss.get('names', {})
    s = SP[str(x['sample'])] if str(x['sample']) in SP else SP[x['sample']]
    fid = {v: k for k, v in names.items()}
    cur = parse_sprints(F.get(fid.get('Sprint')))
    H = sorted(j['histories'], key=lambda h: ts(h['created']))
    ev = lambda field: [(ts(h['created']), it) for h in H for it in h['items'] if it['field'] == field]
    sev, spev, rev = ev('Sprint'), ev('Story Points'), ev('resolution')
    # sprint id by name (current field, else history strings)
    name2id = {c['name']: c['id'] for c in cur}
    for _, it in sev:
        for a, b in ((it.get('from'), it.get('fromString')), (it.get('to'), it.get('toString'))):
            ia = [int(v) for v in re.findall(r'\d+', a or '')]; nb = [n.strip() for n in (b or '').split(',')] if b else []
            if len(ia) == len(nb): name2id.update({n: i for n, i in zip(nb, ia) if n})
    sid = name2id.get(s['name'])
    sobj = next((c for c in cur if c['id'] == sid), None) or GLOBAL.get((x['repo'], sid))
    tawos_start = dt.datetime.fromisoformat(s['start']); tawos_close = dt.datetime.fromisoformat(s['complete'])
    api_start = sobj['start'] if sobj else None; api_close = sobj['complete'] if sobj else None
    start = api_start or tawos_start; close = api_close or tawos_close
    ev = [((w - close).total_seconds() / 3600, k) for w, k in CARRY.get((x['repo'], sid), []) if abs((w - close).total_seconds()) <= 12 * 3600]
    carry_h = float(pd.Series([e for e, _ in ev]).median()) if ev else None
    n_carry = len(ev); n_carry_issues = len(set(k for _, k in ev))
    tight = ev and (max(e for e, _ in ev) - min(e for e, _ in ev)) <= 1 / 60
    # Shift only with direct evidence: >=3 carry-over moves from >=3 issues, within 1 minute of each other,
    # at a whole-hour offset (within 1 minute) of at least 1 h from the recorded close.
    shift_h = 0 if True else round(carry_h) if (n_carry_issues >= 3 and tight and abs(carry_h - round(carry_h)) <= 1 / 60 and abs(round(carry_h)) >= 1) else 0
    start = start + dt.timedelta(hours=shift_h); close = close + dt.timedelta(hours=shift_h)   # recorded sprint clock -> UTC
    t0 = start + dt.timedelta(minutes=5)
    created = ts(F['created'])
    # membership timeline
    init = ids(sev[0][1].get('from')) if sev else set(c['id'] for c in cur)
    def member(t):
        m = init
        for when, it in sev:
            if when <= t: m = ids(it.get('to'))
        return sid in m if t >= created else False
    added_at = None
    if sid is not None:
        if sid in init: added_at = created
        else:
            for when, it in sev:
                if sid in ids(it.get('to')) and sid not in ids(it.get('from')): added_at = when; break
    # resolution timeline
    r_init = (rev[0][1].get('to') is None and False) or (rev[0][1].get('from') not in (None, '')) if rev else (F.get('resolution') is not None)
    def resolved(t):
        r = r_init
        for when, it in rev:
            if when <= t: r = it.get('to') not in (None, '')
        return r
    first_res = next((w for w, it in rev if it.get('to') not in (None, '')), None) if rev else (ts(F.get('resolutiondate')) if F.get('resolution') else None)
    # story points at t0
    sp_cur = F.get(fid.get('Story Points')) if fid.get('Story Points') else None
    def sp_at(t):
        before = [it for w, it in spev if w <= t]; after = [it for w, it in spev if w > t]
        v = before[-1].get('toString') if before else (after[0].get('fromString') if after else (None if sp_cur is None else str(sp_cur)))
        return None if v in (None, '') else float(v)
    sp_known = bool(spev) or fid.get('Story Points') is not None
    gap = False
    if sid is not None and sid not in init:
        seen = False
        for when, it in sev:
            if sid in ids(it.get('from')) and not seen: gap = True; break
            if sid in ids(it.get('to')): seen = True
        if not seen and sid in set(c['id'] for c in cur): gap = True   # in the sprint now, but its addition was never logged
    if sid is None: oclass = 'sprint not found'
    elif gap: oclass = 'unverifiable: history gap'
    elif member(t0): oclass = 'resolved before start' if resolved(t0) else 'committed'
    elif added_at is not None and t0 < added_at <= close: oclass = 'added'
    else:
        later = [w for w, it in sev if sid in ids(it.get('to')) and sid not in ids(it.get('from')) and t0 < w <= close]
        oclass = 'added' if later else 'not in sprint during window'
    ocomp = (member(close - dt.timedelta(seconds=60)) and resolved(close)) if oclass == 'committed' else None
    osp = sp_at(t0) if (oclass == 'committed' and sp_known) else None
    reopened = sum(1 for w, it in rev if it.get('to') in (None, '')) > 0
    rows.append(dict(carry_offset_h=carry_h, n_carry_moves=n_carry, n_carry_issues=n_carry_issues, clock_shift_applied_h=shift_h, history_gap=gap, row=x['row'], key=x['key'], repo=x['repo'], sample=x['sample'], sprint=s['name'], sprint_id_live=sid,
        tawos_start=tawos_start, api_start=api_start, api_activated=sobj['activated'] if sobj else None, tawos_close=tawos_close, api_close=api_close,
        start_diff_min=None if api_start is None else round((tawos_start - api_start).total_seconds() / 60, 2),
        close_diff_min=None if api_close is None else round((tawos_close - api_close).total_seconds() / 60, 2),
        created=created, added_at=added_at, first_resolved=first_res, resolved_at_t0=resolved(t0) if sid else None,
        member_close_60=member(close - dt.timedelta(seconds=60)) if sid else None, resolved_at_close=resolved(close) if sid else None, reopened=reopened,
        sp_field_available=sp_known, recon_class=x['rclass'], obs_class=oclass, recon_sp=x['rsp'], obs_sp_t0=osp, recon_completed=x['rcomp'],
        obs_completed=None if ocomp is None else ('Y' if ocomp else 'N'), n_sprint_events=len(sev), n_sp_events=len(spev), n_res_events=len(rev),
        retrieved_utc=j['retrieved_utc'], source=j['base'] + '/browse/' + x['key']))
R = pd.DataFrame(rows)
R['class_agree'] = [None if str(o).startswith('unverifiable') or o == 'sprint not found' else int(r == o) for r, o in zip(R.recon_class, R.obs_class)]
both = (R.recon_class == 'committed') & (R.obs_class == 'committed')
def spa(r):
    if not r.sp_field_available: return None
    a, b = r.recon_sp, r.obs_sp_t0
    a = None if pd.isna(a) else float(a); b = None if b is None or pd.isna(b) else float(b)
    return int((a is None and b is None) or (a is not None and b is not None and abs(a - b) < 1e-6))
R['sp_agree'] = [spa(r) if c else None for c, (_, r) in zip(both, R.iterrows())]
R['completed_agree'] = [int(r.recon_completed == r.obs_completed) if c else None for c, (_, r) in zip(both, R.iterrows())]
R.to_csv(OUT, index=False)
print(R.groupby('repo').agg(n=('key', 'size'), scored=('class_agree', 'count'), class_agree=('class_agree', 'mean')).round(3))
print(R.drop_duplicates('sample')[['repo','sample','sprint','carry_offset_h','clock_shift_applied_h']].to_string())
print(pd.crosstab(R.recon_class, R.obs_class))
print('sp scored', R.sp_agree.notna().sum(), 'agree', R.sp_agree.mean(), '| completion scored', R.completed_agree.notna().sum(), 'agree', R.completed_agree.mean())
print('sprint start diff (TAWOS - live, min) by sprint:'); print(R.drop_duplicates('sample')[['repo', 'sample', 'sprint', 'start_diff_min', 'close_diff_min']].to_string())
