"""24b_redact_responses.py  Make shareable, minimised copies of the raw tracker responses.
Kept: issue key; created, resolution (name only), resolutiondate; the Sprint field (sprint id, name, state and dates only;
sprint goals removed); the Story Points field; the field-name map for these fields; and, from the change history, only the
Sprint, Story Points and resolution items with their timestamps (history authors removed).
Removed: every person-related field (reporter, assignee, creator, history authors, watchers, comments, descriptions, avatars,
account ids, e-mail addresses) and every other field.  File names and JSON structure are unchanged, so scripts 25, 25b and 26
run on the redacted copies.  Writes redacted_manifest.csv with the SHA-256 of each original and redacted file.
Usage: python -I 24b_redact_responses.py <raw_dir> <redacted_dir>"""
import json, os, sys, re, hashlib, csv
RAW, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
KEEP_HIST = {'Sprint', 'Story Points', 'resolution'}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def sprint_min(v):
    out = []
    for e in v or []:
        if isinstance(e, dict):
            out.append({k: e.get(k) for k in ('id', 'name', 'state', 'startDate', 'endDate', 'completeDate', 'activatedDate') if k in e})
        else:
            g = lambda k: (re.search(k + r'=([^,\]]*)', e) or [None, None])[1]
            out.append('com.atlassian.greenhopper.service.sprint.Sprint@redacted[' + ','.join(
                f'{k}={g(k)}' for k in ('id', 'state', 'name', 'startDate', 'endDate', 'completeDate', 'activatedDate') if g(k) is not None) + ']')
    return out
def items(h): return [{k: it.get(k) for k in ('field', 'fieldtype', 'fieldId', 'from', 'fromString', 'to', 'toString')} for it in h.get('items', []) if it.get('field') in KEEP_HIST]
man = csv.writer(open(os.path.join(OUT, 'redacted_manifest.csv'), 'w', newline=''))
man.writerow(['file', 'sha256_original', 'sha256_redacted', 'bytes_redacted'])
for fn in sorted(f for f in os.listdir(RAW) if f.endswith('.json')):
    d = json.load(open(os.path.join(RAW, fn)))
    if fn.endswith('__issue.json'):
        names = d.get('names', {}); fid = {v: k for k, v in names.items()}
        keep = {k: fid[k] for k in ('Sprint', 'Story Points') if k in fid}
        F = d.get('fields', {})
        res = F.get('resolution')
        f2 = {'created': F.get('created'), 'resolution': None if res is None else {'name': res.get('name')}, 'resolutiondate': F.get('resolutiondate')}
        if 'Sprint' in keep: f2[keep['Sprint']] = sprint_min(F.get(keep['Sprint']))
        if 'Story Points' in keep: f2[keep['Story Points']] = F.get(keep['Story Points'])
        r = {'key': d.get('key'), 'names': {v: k for k, v in keep.items()}, 'fields': f2}
        if 'changelog' in d:
            r['changelog'] = {'histories': [{'created': h['created'], 'items': items(h)} for h in d['changelog'].get('histories', []) if items(h)]}
    else:  # Jira Cloud changelog page
        r = {k: d.get(k) for k in ('startAt', 'maxResults', 'total', 'isLast')}
        r['values'] = [{'created': h['created'], 'items': items(h)} for h in d.get('values', []) if items(h)]
    p = os.path.join(OUT, fn); json.dump(r, open(p, 'w'), indent=1, ensure_ascii=False)
    man.writerow([fn, sha(os.path.join(RAW, fn)), sha(p), os.path.getsize(p)])
# copy the retrieval manifest so the scripts can find the files
import shutil; shutil.copy(os.path.join(RAW, 'manifest.csv'), os.path.join(OUT, 'manifest.csv'))
print('redacted files:', len([f for f in os.listdir(OUT) if f.endswith('.json')]))
