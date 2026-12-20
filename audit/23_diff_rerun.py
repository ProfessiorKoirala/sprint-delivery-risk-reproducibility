import os, sys, json, glob, numpy as np, pandas as pd
A, B = sys.argv[1], sys.argv[2]   # original package, rerun
rows = []
def cmp_df(a, b):
    if list(a.columns) != list(b.columns) or len(a) != len(b): return "SHAPE", np.nan
    md = 0.0
    for c in a.columns:
        x, y = a[c], b[c]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            d = (x.astype(float) - y.astype(float)).abs()
            both_nan = x.isna() & y.isna()
            if ((x.isna() != y.isna())).any(): return "NAN_DIFF", np.nan
            md = max(md, float(d[~both_nan].max()) if (~both_nan).any() else 0.0)
        else:
            if not x.astype(str).equals(y.astype(str)): return "TEXT_DIFF", np.nan
    return ("IDENTICAL" if md == 0 else ("NUMERIC<1e-9" if md < 1e-9 else "NUMERIC_DIFF")), md
def flat(d, p=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items(): out.update(flat(v, f"{p}/{k}"))
    elif isinstance(d, list):
        for i, v in enumerate(d): out.update(flat(v, f"{p}[{i}]"))
    else: out[p] = d
    return out
for rel in sorted(glob.glob("outputs/tables/*.csv", root_dir=A) + glob.glob("data/processed/*.parquet", root_dir=A) + glob.glob("outputs/model_results/*", root_dir=A) + glob.glob("logs/*.json", root_dir=A)):
    pa, pb = os.path.join(A, rel), os.path.join(B, rel)
    if not os.path.exists(pb): rows.append((rel, "MISSING_IN_RERUN", np.nan)); continue
    try:
        if rel.endswith(".json"):
            fa, fb = flat(json.load(open(pa))), flat(json.load(open(pb)))
            keys = set(fa) | set(fb); md = 0.0; st = "IDENTICAL"
            for k in keys:
                va, vb = fa.get(k), fb.get(k)
                if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool):
                    if not (np.isnan(va) and np.isnan(vb)): md = max(md, abs(va - vb))
                elif va != vb and not any(s in k.lower() for s in ("time", "date_run", "generated", "python", "path", "elapsed")): st = "VALUE_DIFF:" + k
            if st == "IDENTICAL" and md > 0: st = "NUMERIC<1e-9" if md < 1e-9 else "NUMERIC_DIFF"
            rows.append((rel, st, md))
        elif rel.endswith(".csv"): rows.append((rel, *cmp_df(pd.read_csv(pa), pd.read_csv(pb))))
        elif rel.endswith(".parquet"): rows.append((rel, *cmp_df(pd.read_parquet(pa), pd.read_parquet(pb))))
    except Exception as e: rows.append((rel, "ERR " + str(e)[:80], np.nan))
D = pd.DataFrame(rows, columns=["file", "status", "max_abs_diff"]); D.to_csv(sys.argv[3], index=False)
print(D.status.str.split(":").str[0].value_counts()); print(D[~D.status.isin(["IDENTICAL", "NUMERIC<1e-9"])].to_string())
