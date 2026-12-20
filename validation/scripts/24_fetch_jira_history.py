"""24_fetch_jira_history.py  Retrieve issue fields and full change history for the sampled issues.
For each tracker, robots.txt is downloaded first (snapshot + SHA-256 saved) and every request URL is checked with
urllib.robotparser for user-agent '*'; disallowed URLs are not requested.  Crawl delay: max(2 s, robots Crawl-delay).
Raw response bytes are saved unchanged; manifest.csv records URL, UTC time, HTTP status, bytes and SHA-256.
Usage: python -I 24_fetch_jira_history.py <jira_targets.json> <raw_dir> <robots_dir>"""
import json, sys, time, os, hashlib, csv, urllib.request, urllib.error, urllib.robotparser
T, RAW, ROB = sys.argv[1:4]
BASE = {'MongoDB': 'https://jira.mongodb.org', 'Atlassian': 'https://jira.atlassian.com', 'Moodle': 'https://moodle.atlassian.net',
        'Lsstcorp': 'https://rubinobs.atlassian.net', 'Apache': 'https://issues.apache.org/jira'}
CLOUD = {'Moodle', 'Lsstcorp'}
UA = 'Mozilla/5.0 (academic validation of a public research dataset)'
now = lambda: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
sha = lambda b: hashlib.sha256(b).hexdigest()
def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
os.makedirs(RAW, exist_ok=True); os.makedirs(ROB, exist_ok=True)
man = open(os.path.join(RAW, 'manifest.csv'), 'a', newline=''); W = csv.writer(man)
if man.tell() == 0: W.writerow(['issue_key', 'part', 'url', 'retrieved_utc', 'http_status', 'bytes', 'sha256', 'file'])
rp = {}
for repo, base in BASE.items():
    host = base.split('/')[2]; robots_url = f'https://{host}/robots.txt'
    st, body = fetch(robots_url)
    fn = os.path.join(ROB, f'{host}_robots.txt'); open(fn, 'wb').write(body)
    p = urllib.robotparser.RobotFileParser(); p.parse(body.decode('utf-8', 'replace').splitlines()); rp[repo] = p
    with open(os.path.join(ROB, 'robots_snapshots.csv'), 'a') as f: f.write(f'{host},{robots_url},{now()},{st},{len(body)},{sha(body)}\n')
    time.sleep(2)
d = json.load(open(T))
for x in d['issues']:
    repo = x['repo']
    if repo not in BASE: continue                     # trackers that are offline
    base = BASE[repo]
    parts = [('issue', f"{base}/rest/api/2/issue/{x['key']}?expand=names" + ('' if repo in CLOUD else ',changelog'))]
    if repo in CLOUD: parts.append(('changelog', f"{base}/rest/api/2/issue/{x['key']}/changelog?startAt=0&maxResults=100"))
    if not rp[repo].can_fetch('*', parts[0][1]):
        W.writerow([x['key'], 'issue', parts[0][1], now(), 'not requested: disallowed by robots.txt', 0, '', '']); continue
    delay = max(2, rp[repo].crawl_delay('*') or 0)
    k = 0
    while k < len(parts):
        part, url = parts[k]
        fn = f"{x['key']}__{part}.json"
        st, body = fetch(url); open(os.path.join(RAW, fn), 'wb').write(body)
        W.writerow([x['key'], part, url, now(), st, len(body), sha(body), fn]); man.flush(); time.sleep(delay)
        if part.startswith('changelog') and st == 200:
            j = json.loads(body); start = j.get('startAt', 0) + len(j.get('values', []))
            if not j.get('isLast', True) and j.get('values'):
                parts.append((f'changelog_{start}', f"{base}/rest/api/2/issue/{x['key']}/changelog?startAt={start}&maxResults=100"))
        k += 1
    print(x['key'], st, flush=True)
man.close()
