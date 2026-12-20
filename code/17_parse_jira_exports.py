"""17_parse_jira_exports.py
Parses Jira 'Export -> Word' HTML files saved by the author from the public ASF Jira on 2026-12-16
(data/external/jira_exports_2026-12-16/*.doc) into one row per issue: key, Sprint field (all sprints listed),
Story Points, Type, Priority, Status, Resolution, Created day, Resolved day. These exports do NOT contain
change history; timestamps are day-level. Output: data/external/jira_export_issues.csv
"""
import glob, os, re, sys
import pandas as pd
from bs4 import BeautifulSoup

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "external", "jira_exports_2026-12-16")
FIELDS = ["Status", "Type", "Priority", "Resolution", "Sprint", "Story Points"]
rows = {}
for f in sorted(glob.glob(os.path.join(SRC, "*.doc"))):
    soup = BeautifulSoup(open(f, encoding="utf-8", errors="replace").read(), "html.parser")
    # each issue is rendered as a block starting with a header containing [KEY]; split on the text
    txt = soup.get_text("\n", strip=True)
    parts = re.split(r"\n\[([A-Z][A-Z0-9]+-\d+)\]\n", "\n" + txt)
    for i in range(1, len(parts), 2):
        key, body = parts[i], parts[i + 1]
        r = {"issue_key": key, "source_file": os.path.basename(f)}
        m = re.search(r"Created:\s*(\d{2}/\w{3}/\d{2})", body); r["created_day"] = m.group(1) if m else None
        m = re.search(r"Resolved:\s*(\d{2}/\w{3}/\d{2})", body); r["resolved_day"] = m.group(1) if m else None
        for fld in FIELDS:
            m = re.search(r"\n" + re.escape(fld) + r":\n(.*?)\n(?:[A-Z][A-Za-z /]+:\n|Description\n|Comments\n|Generated at)", body + "\nGenerated at", re.S)
            r[fld.lower().replace(" ", "_")] = re.sub(r"\s*\n\s*", " ", m.group(1)).strip() if m else None
        rows.setdefault(key, r)
D = pd.DataFrame(rows.values())
for c in ("created_day", "resolved_day"):
    D[c] = pd.to_datetime(D[c], format="%d/%b/%y", errors="coerce")
D["sprint_list"] = D["sprint"].fillna("").map(lambda s: [x.strip() for x in s.split(",") if x.strip()])
D["story_points"] = pd.to_numeric(D["story_points"], errors="coerce")
out = os.path.join(ROOT, "data", "external", "jira_export_issues.csv")
D.drop(columns=["sprint_list"]).to_csv(out, index=False)
print(len(D), "issues;", D["source_file"].value_counts().to_dict())
print(D.head(3).T)
print("with sprint:", D["sprint"].notna().sum(), " with SP:", D["story_points"].notna().sum(), " with resolved day:", D["resolved_day"].notna().sum())
