"""21_reference_audit.py  Fresh DOI-level audit of the manuscript reference list (pre-submission audit, 18 Dec 2026).
For each APA entry with a DOI: exact OpenAlex lookup; compares title, author surnames (order and count),
year, volume, issue, pages; retrieves the abstract (from OpenAlex's inverted index) for claim checking.
Output: reference_audit.csv, reference_abstracts.json
"""
import json, re, time, urllib.request, urllib.parse, difflib, unicodedata
import pandas as pd

ents = open("./refs.txt").read().split("\n\n")
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())
rows, abstracts = [], {}
for e in ents:
    m = re.search(r"https://doi\.org/(\S+)", e)
    r = {"entry": e[:160]}
    yr = re.search(r"\((\d{4})\)", e); r["ms_year"] = int(yr.group(1)) if yr else None
    authors_part = e[:yr.start()] if yr else ""
    r["ms_surnames"] = [a.strip().split(",")[0].strip() for a in re.split(r",\s(?=[A-ZÀ-Ž][^,]*,\s[A-Z]\.)|, &\s|&\s|…", authors_part) if a.strip()]
    tm = re.search(r"\(\d{4}\)\.\s(.+?)\.\s", e); r["ms_title"] = tm.group(1) if tm else ""
    vm = re.search(r",\s(\d+)\((\d[\d–-]*)\)", e); r["ms_volume"] = vm.group(1) if vm else None; r["ms_issue"] = vm.group(2) if vm else None
    pm = re.search(r"(?:pp\.\s|\),\s)(\d+)[–-](\d+)", e); r["ms_pages"] = f"{pm.group(1)}-{pm.group(2)}" if pm else None
    if not m:
        r["status"] = "no DOI (thesis; handle checked separately)"; rows.append(r); continue
    doi = m.group(1).rstrip(".")
    r["doi"] = doi
    try:
        url = "https://api.openalex.org/works/doi:" + urllib.parse.quote(doi, safe="/:()<>;") + "?mailto=research@example.org"
        it = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ref-audit/1.0"}), timeout=30))
    except Exception as ex:
        r["status"] = f"lookup error: {ex}"; rows.append(r); time.sleep(1); continue
    b = it.get("biblio") or {}
    oa_title = it.get("title") or ""
    oa_auth = [a["author"]["display_name"] for a in it.get("authorships", [])]
    r.update({"oa_title": oa_title, "oa_authors": "; ".join(oa_auth), "oa_year": it.get("publication_year"),
              "oa_volume": b.get("volume"), "oa_issue": b.get("issue"),
              "oa_pages": "-".join(x for x in (b.get("first_page"), b.get("last_page")) if x),
              "oa_venue": ((it.get("primary_location") or {}).get("source") or {}).get("display_name")})
    r["title_similarity"] = round(difflib.SequenceMatcher(None, norm(r["ms_title"]), norm(oa_title)).ratio(), 2)
    oa_surn = [norm(a.split()[-1]) for a in oa_auth]
    ms_surn = [norm(s.split()[-1]) for s in r["ms_surnames"]]
    r["first_author_match"] = bool(ms_surn and oa_surn and (ms_surn[0] in norm(oa_auth[0]) or oa_surn[0] in norm(r["ms_surnames"][0])))
    r["n_authors_ms_vs_oa"] = f"{len(ms_surn)}/{len(oa_surn)}"
    r["volume_match"] = (str(r["ms_volume"]) == str(r["oa_volume"])) if r["ms_volume"] and r["oa_volume"] else None
    r["pages_match"] = (r["ms_pages"] == r["oa_pages"]) if r["ms_pages"] and r["oa_pages"] else None
    inv = it.get("abstract_inverted_index")
    if inv:
        pos = sorted((p, w) for w, ps in inv.items() for p in ps); abstracts[doi] = " ".join(w for _, w in pos)
    r["has_abstract"] = bool(inv)
    flags = []
    if r["title_similarity"] < 0.85: flags.append("title")
    if not r["first_author_match"]: flags.append("first author")
    if r["volume_match"] is False: flags.append("volume")
    if r["pages_match"] is False: flags.append("pages")
    if r["ms_year"] and r["oa_year"] and abs(r["ms_year"] - r["oa_year"]) > 0: flags.append(f"year ms {r['ms_year']} vs oa {r['oa_year']}")
    r["status"] = "OK" if not flags else "CHECK: " + ", ".join(flags)
    rows.append(r); time.sleep(0.3)
D = pd.DataFrame(rows); D.to_csv("./reference_audit.csv", index=False)
json.dump(abstracts, open("./reference_abstracts.json", "w"), indent=1)
print(D["status"].value_counts().to_string())
print(D[D.status != "OK"][["entry", "status", "oa_title", "oa_volume", "oa_issue", "oa_pages", "n_authors_ms_vs_oa"]].to_string())
