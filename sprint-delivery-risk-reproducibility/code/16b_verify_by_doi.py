"""16b_verify_by_doi.py  Exact DOI lookups (OpenAlex) for candidate references; appends to logs/16b_doi_verification.json."""
import json, sys, time, urllib.request, os
DOIS = sys.argv[1:]
out = {}
for d in DOIS:
    try:
        req = urllib.request.Request("https://api.openalex.org/works/doi:" + d + "?mailto=research@example.org", headers={"User-Agent": "ref-check/1.0"})
        it = json.load(urllib.request.urlopen(req, timeout=30))
        b = it.get("biblio") or {}; src = ((it.get("primary_location") or {}).get("source") or {})
        out[d] = {"title": it.get("title"), "authors": [a["author"]["display_name"] for a in it.get("authorships", [])],
                  "venue": src.get("display_name"), "volume": b.get("volume"), "issue": b.get("issue"),
                  "pages": "-".join(x for x in (b.get("first_page"), b.get("last_page")) if x), "year": it.get("publication_year")}
    except Exception as e:
        out[d] = {"error": str(e)}
    time.sleep(0.4)
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "16b_doi_verification.json")
old = json.load(open(p)) if os.path.exists(p) else {}
old.update(out); json.dump(old, open(p, "w"), indent=1)
for d, v in out.items():
    print(d, "|", "; ".join(v.get("authors", [])[:8]) if "authors" in v else v, "|", v.get("title"), "|", v.get("venue"), v.get("volume"), v.get("issue"), v.get("pages"), v.get("year"))
