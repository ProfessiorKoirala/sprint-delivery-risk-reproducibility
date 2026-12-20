"""07_exploratory_analysis.py  Descriptive tables and figures (static PNG, 300 dpi)."""
import json, os
import numpy as np
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import P, load

BLUE, ORANGE, GREY, INK, INK2 = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": GREY, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "axes.axisbelow": True})
FIG = P("outputs", "figures"); TAB = P("outputs", "tables")
F = load()
proj = pd.read_parquet(P("data", "processed", "extract_project.parquet")).set_index("Project_ID")
F["project_key"] = F["modal_project"].map(proj["Project_Key"])
F["repository"] = F["modal_project"].map(proj["Repository"])

# ---- Table: descriptive characteristics
desc = {
    "sprints": len(F), "projects": F["modal_project"].nunique(), "repositories": F["repository"].nunique(),
    "committed_issue_sprint_pairs": int(np.expm1(F["s_log_n_committed"]).round().sum()),
    "first_start": str(F["t0"].min().date()), "last_start": str(F["t0"].max().date()),
    "median_committed_issues": float(np.expm1(F["s_log_n_committed"]).median()),
    "median_committed_sp": float(F["committed_sp"].median()),
    "median_duration_days": float(F["r_actual_duration_days"].median()),
    "median_completion_ratio": float(F["completion_ratio"].median()),
    "prevalence_underachieved": float(F["underachieved"].mean()),
    "prevalence_ratio_lt_0p5": float(F["under_ratio_lt_0p5"].mean()),
    "share_zero_completion": float((F["completion_ratio"] == 0).mean()),
    "share_full_completion": float((F["completion_ratio"] >= 1).mean()),
}
json.dump(desc, open(P("logs", "07_descriptives.json"), "w"), indent=2)
bp = F.groupby(["repository", "project_key"]).agg(sprints=("underachieved", "size"), prevalence=("underachieved", "mean"),
      prev_ratio_lt_0p5=("under_ratio_lt_0p5", "mean"), median_ratio=("completion_ratio", "median"),
      median_committed_sp=("committed_sp", "median"), first=("t0", "min"), last=("t0", "max")).reset_index()
bp["first"] = bp["first"].dt.date; bp["last"] = bp["last"].dt.date
bp.sort_values("sprints", ascending=False).round(3).to_csv(os.path.join(TAB, "T_by_project.csv"), index=False)

# ---- Figure 1: clock offsets (RQ0)
off = pd.read_parquet(P("data", "processed", "sprint_clock_offset.parquet"))
v = off["offset_h"].clip(-9, 9)
fig, ax = plt.subplots(figsize=(6.3, 2.8))
ax.hist(v, bins=np.arange(-9.25, 9.5, 0.5), color=BLUE, edgecolor="white", linewidth=0.8)
ax.set_xlabel("Change-log time minus Sprint.Complete_Date (hours; clipped at ±9)")
ax.set_ylabel("Sprints")
ax.set_title(f"Figure 1. Clock offset between Sprint table and change log (n = {len(off):,} sprints)", loc="left", fontsize=9.5)
for x, lab in ((-0.8, "0 h"), (1.9, "+1 h"), (-6.5, "−6/−7 h")):
    ax.annotate(lab, (x, ax.get_ylim()[1] * 0.9), ha="center", color=INK2, fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "Fig1_clock_offset.png"), dpi=300); plt.close(fig)

# ---- Figure 2: completion ratio distribution and prevalence by year (two panels, separate axes)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.8, 2.8))
a1.hist(F["completion_ratio"], bins=np.linspace(0, 1, 21), color=BLUE, edgecolor="white", linewidth=0.8)
a1.set_xlabel("Completed / committed story points"); a1.set_ylabel("Sprints")
a1.set_title("(a) Completion ratio", loc="left", fontsize=9)
yr = F.groupby("year").agg(p=("underachieved", "mean"), p5=("under_ratio_lt_0p5", "mean"), n=("underachieved", "size"))
a2.plot(yr.index, yr["p"], color=BLUE, lw=2, marker="o", ms=4, label="Outcome A: any shortfall")
a2.plot(yr.index, yr["p5"], color=ORANGE, lw=2, marker="o", ms=4, label="Outcome B: ratio < 0.5")
a2.set_ylim(0, 1); a2.set_ylabel("Share of sprints"); a2.set_xlabel("Sprint start year")
a2.set_title("(b) Outcome prevalence by year", loc="left", fontsize=9)
a2.legend(frameon=False, fontsize=7.5, loc="lower right")
fig.suptitle(f"Figure 2. Reconstructed sprint outcomes (n = {len(F):,} sprints)", x=0.01, ha="left", fontsize=9.5)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "Fig2_outcome_distribution.png"), dpi=300); plt.close(fig)

# ---- Figure 3: prevalence by project (projects with >= 30 sprints)
b = bp[bp["sprints"] >= 30].sort_values("prevalence")
fig, ax = plt.subplots(figsize=(6.3, 4.6))
y = np.arange(len(b))
ax.hlines(y, 0, b["prevalence"], color="#cce3fd", lw=2)
ax.plot(b["prevalence"], y, "o", color=BLUE, ms=5, label="Outcome A: any shortfall")
ax.plot(b["prev_ratio_lt_0p5"], y, "o", color=ORANGE, ms=4, label="Outcome B: ratio < 0.5")
ax.set_yticks(y); ax.set_yticklabels([f"{k} (n={n})" for k, n in zip(b["project_key"], b["sprints"])], fontsize=7.5)
ax.set_xlim(0, 1.02); ax.set_xlabel("Outcome prevalence")
ax.set_title("Figure 3. Outcome prevalence by project (projects with ≥ 30 sprints)", loc="left", fontsize=9.5)
ax.legend(frameon=False, fontsize=7.5, loc="lower right")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "Fig3_prevalence_by_project.png"), dpi=300); plt.close(fig)
print(json.dumps(desc, indent=2))
