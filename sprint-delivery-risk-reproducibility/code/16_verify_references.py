"""16_verify_references.py
Verifies candidate references against OpenAlex metadata (api.openalex.org, Crossref-derived; Crossref's API returned HTTP 429 rate limits). For each entry, a
bibliographic query is issued and the top 3 matches are recorded with DOI, authors, title, venue,
volume, issue, pages and year. Output: logs/16_reference_verification.json (audit trail).
A reference is used in the manuscript only if a match's title and first author agree with the intended work.
"""
import json, sys, time, urllib.parse, urllib.request, os

CANDIDATES = [
    "Herzig Just Zeller It's not a bug it's a feature how misclassification impacts bug prediction",
    "Kalliamvakou promises and perils of mining GitHub extended in-depth study",
    "Tantithamthavorn McIntosh Hassan Matsumoto empirical comparison of model validation techniques for defect prediction models",
    "McIntosh Kamei Are fix-inducing changes a moving target longitudinal case study just-in-time defect prediction",
    "Gama Zliobaite Bifet Pechenizkiy Bouchachia survey on concept drift adaptation",
    "Lu Liu Dong Gu Gama Zhang Learning under concept drift a review",
    "Hosseini Turhan Gunarathna systematic literature review and meta-analysis on cross project defect prediction",
    "Zimmermann Nagappan Gall Giger Murphy Cross-project defect prediction a large scale experiment on data vs domain vs process",
    "Dingsoyr Nerur Balijepally Moe A decade of agile methodologies towards explaining agile software development",
    "Hoda Salleh Grundy The rise and evolution of agile software development",
    "Usman Mendes Weidt Britto Effort estimation in agile software development a systematic literature review",
    "Porru Murgia Demeyer Marchesi Tonelli Estimating story points from issue reports",
    "Fu Tantithamthavorn GPT2SP a transformer-based agile story point estimation approach",
    "Choetkiertikul Dam Tran Pham Ghose Menzies A deep learning model for estimating story points",
    "Choetkiertikul Dam Tran Ghose Grundy Predicting the delay of issues with due dates in software projects",
    "Ortu Destefanis Adams Murgia Marchesi Tonelli The JIRA repository dataset understanding social aspects of software development",
    "Montgomery Luders Maalej An alternative issue tracking dataset of public Jira repositories",
    "Jiarpakdee Tantithamthavorn Dam Grundy An empirical study of model-agnostic techniques for defect prediction models",
    "Steyerberg Vickers Cook Gerds Gonen Obuchowski Pencina Kattan Assessing the performance of prediction models a framework for traditional and novel measures",
    "Brier Verification of forecasts expressed in terms of probability",
    "Saito Rehmsmeier The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets",
    "Pedregosa Scikit-learn machine learning in Python",
    "Lundberg Lee A unified approach to interpreting model predictions",
    "Aranda Venolia The secret life of bugs going past the errors and omissions in software repositories",
    "Bird Rigby Barr Hamilton German Devanbu The promises and perils of mining git",
    "Tan Tan Dara Mayeux Online defect prediction for imbalanced data",
    "Jimenez Rwemalika Papadakis Sarro Le Traon Harman The importance of accounting for real-world labelling when predicting software vulnerabilities",
    "Moe Dingsoyr Dyba A teamwork model for understanding an agile team a case study of a Scrum project",
    "Heikkila Paasivaara Lassenius Damian Engblom Managing the requirements flow from strategy to release in large-scale agile development",
    "Riley Snell Ensor Burke Harrell Moons Collins Minimum sample size for developing a multivariable prediction model",
    "Vickers Elkin Decision curve analysis a novel method for evaluating prediction models",
    "Steyerberg Vergouwe Towards better clinical prediction models seven steps for development and an ABCD for validation",
    "Shepperd Bowes Hall Researcher bias the use of machine learning in software defect prediction",
    "Menzies Shepperd Special issue on repeatable results in software engineering prediction",
    "Sarro Petrozziello Harman Multi-objective software effort estimation",
    "Kocaguneli Menzies Keung On the value of ensemble effort estimation",
]
UA = "sprint-risk-reference-check/1.0 (mailto:research@example.org)"


def q(text):
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"search": text, "per-page": 3, "mailto": "research@example.org"})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        items = json.load(r)["results"]
    out = []
    for it in items:
        b = it.get("biblio") or {}; src = ((it.get("primary_location") or {}).get("source") or {})
        pg = "-".join([x for x in (b.get("first_page"), b.get("last_page")) if x])
        out.append({"doi": (it.get("doi") or "").replace("https://doi.org/", ""), "title": it.get("title") or "",
                    "authors": [a["author"]["display_name"] for a in it.get("authorships", [])],
                    "venue": src.get("display_name", ""), "volume": b.get("volume"), "issue": b.get("issue"), "page": pg,
                    "year": it.get("publication_year"), "type": it.get("type")})
    return out


def q_crossref(text):
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode({"query.bibliographic": text, "rows": 3,
          "select": "DOI,title,author,container-title,volume,issue,page,published,type"})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        items = json.load(r)["message"]["items"]
    out = []
    for it in items:
        au = it.get("author", [])
        out.append({"doi": it.get("DOI"), "title": (it.get("title") or [""])[0],
                    "authors": [f"{a.get('family','')}, {a.get('given','')}".strip(", ") for a in au],
                    "venue": (it.get("container-title") or [""])[0], "volume": it.get("volume"), "issue": it.get("issue"),
                    "page": it.get("page"), "year": (it.get("published", {}).get("date-parts") or [[None]])[0][0], "type": it.get("type")})
    return out


res = {}
for c in CANDIDATES:
    for attempt in range(3):
        try:
            res[c] = q(c); break
        except Exception as e:
            res[c] = [{"error": str(e)}]; time.sleep(3)
    time.sleep(0.5)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "16_reference_verification.json")
json.dump({"checked": "2026-12-16", "source": "api.openalex.org (Crossref-derived metadata)", "results": res}, open(out, "w"), indent=1)
for c, r in res.items():
    t = r[0]
    print("Q:", c[:70]); print("  ->", t.get("doi"), "|", (t.get("authors") or ["?"])[:1], "|", t.get("title", "")[:90], "|", t.get("venue", "")[:50], t.get("volume"), t.get("issue"), t.get("page"), t.get("year"))
