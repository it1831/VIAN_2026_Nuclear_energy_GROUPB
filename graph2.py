from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

OUTPUT_PATH = Path(__file__).with_name("second graph.png")
CSV_PATH = Path(__file__).with_name("oecd_table_5_2_nuclear_2024_v2.csv")

import matplotlib.lines as mlines

# 1. Load verified OECD Table 5.2 data
df = pd.read_csv(CSV_PATH)
df = df[df["included_in_slide4"]].copy()

# 2. Compute Variable 6: Cost overrun multiplier (actual construction cost / initial budget)
df["cost_multiplier"] = df["actual_cost_usd_kwe"] / df["initial_budget_usd_kwe"]

# Slight horizontal dodge (+/- 0.06 yrs) only for coincident (5.0, 9.0) points
x_dodge = {
    "Sanmen 1, 2": -0.06,
    "Shin Kori 3, 4": 0.06,
}
df["x_plot"] = df["planned_years"] + df["project"].map(x_dodge).fillna(0.0)

# 3. Visual encodings for Variables 4, 5, and 6
design_colors = {
    "EPR": "#e59a3c",
    "AP 1000": "#2b7a9b",
    "APR 1400": "#6ec1b0",
    "VVER 1200": "#8d6cab",
}

country_markers = {
    "China": "o",
    "United States": "s",
    "Korea": "^",
    "Finland": "D",
    "France": "P",
    "Russia": "v",
}

def overrun_style(mult):
    if pd.isna(mult):
        return "#666666", 1.1
    elif mult >= 2.0:
        return "#c1121f", 3.0   # Severe overrun (>= 2.0x initial budget)
    else:
        return "#222222", 1.1   # Moderate overrun (< 2.0x initial budget)

# Non-overlapping label placements inside the axes
label_layout = {
    "Olkiluoto 3":    {"offset": (16, 2),   "ha": "left",   "va": "center", "arrow": False},
    "Flamanville 3":  {"offset": (16, -2),  "ha": "left",   "va": "center", "arrow": False},
    "Vogtle 3, 4":    {"offset": (0, -18),  "ha": "center", "va": "top",    "arrow": False},
    "Taishan 1, 2":   {"offset": (0, 20),   "ha": "center", "va": "bottom", "arrow": False},
    "Sanmen 1, 2":    {"offset": (16, 20),  "ha": "left",   "va": "bottom", "arrow": True},
    "Shin Kori 3, 4": {"offset": (16, -20), "ha": "left",   "va": "top",    "arrow": True},
}

plt.rcParams["font.sans-serif"] = "DejaVu Sans"
fig, ax = plt.subplots(figsize=(9.6, 6.2), dpi=300)

AREA_SCALE = 0.09

# 4. Plot all 6 statistical variables
for _, row in df.iterrows():
    edge_col, edge_w = overrun_style(row["cost_multiplier"])
    ax.scatter(
        row["x_plot"],
        row["ex_post_years"],
        s=row["total_capacity_mwe"] * AREA_SCALE,
        c=design_colors[row["reactor_design"]],
        marker=country_markers[row["country"]],
        edgecolors=edge_col,
        linewidths=edge_w,
        alpha=0.92,
        zorder=4,
    )

# On-schedule reference baseline (y = x)
diag_vals = [3.2, 6.4]
ax.plot(diag_vals, diag_vals, linestyle="--", linewidth=1.1, color="#777777", zorder=2)
ax.text(
    6.25,
    6.05,
    "On-schedule baseline (y = x)",
    fontsize=8.5,
    color="#555555",
    rotation=13,
    ha="right",
    va="top",
)

# 5. Project ID & metric annotations
for _, row in df.iterrows():
    proj = row["project"]
    cfg = label_layout.get(proj, {"offset": (12, 0), "ha": "left", "va": "center", "arrow": False})
    arrow_props = (
        dict(arrowstyle="-", color="#666666", lw=0.8, shrinkA=0, shrinkB=6)
        if cfg["arrow"]
        else None
    )
    prefix = ">" if str(row["actual_cost_raw"]).startswith(">") else ""
    mult_str = f"{prefix}{row['cost_multiplier']:.2f}× cost" if pd.notna(row["cost_multiplier"]) else "cost n/a"
    label_str = (
        f"{proj}\n"
        f"{row['planned_years']:.1f}y → {row['ex_post_raw']}y | {row['total_capacity_mwe']:,} MWe | {mult_str}"
    )
    ax.annotate(
        label_str,
        xy=(row["x_plot"], row["ex_post_years"]),
        xytext=cfg["offset"],
        textcoords="offset points",
        ha=cfg["ha"],
        va=cfg["va"],
        fontsize=8.5,
        color="#1a1a1a",
        linespacing=1.2,
        arrowprops=arrow_props,
        zorder=5,
    )

ax.set_xlim(3.2, 6.4)
ax.set_ylim(3.0, 17.8)
ax.set_xlabel("Initial announced construction time (years)", fontsize=10.5, labelpad=8)
ax.set_ylabel("Ex-post construction time (years)", fontsize=10.5, labelpad=8)
ax.set_title(
    "Selected Nuclear New-Build Projects: Schedule Delays & Cost Overruns",
    fontsize=12.5,
    fontweight="bold",
    loc="left",
    pad=22,
)
ax.text(
    0.0,
    1.015,
    "Note: Sanmen 1, 2 and Shin Kori 3, 4 are slightly offset horizontally around (5.0y, 9.0y) for visibility.",
    transform=ax.transAxes,
    fontsize=8.2,
    color="#555555",
)
ax.grid(True, linestyle="--", linewidth=0.6, color="#dcdcdc", zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# 6. Legends for all encoded variables
design_handles = [
    mlines.Line2D(
        [], [], color=color, marker="o", linestyle="None",
        markersize=7.5, markeredgecolor="#222222", label=design
    )
    for design, color in design_colors.items()
    if design in df["reactor_design"].values
]
leg1 = ax.legend(
    handles=design_handles,
    title="1. Reactor design (fill)",
    title_fontsize=8.4,
    fontsize=8.0,
    loc="upper left",
    bbox_to_anchor=(1.02, 1.0),
    frameon=True,
    edgecolor="#dddddd",
)
ax.add_artist(leg1)

country_handles = [
    mlines.Line2D(
        [], [], color="#999999", marker=marker, linestyle="None",
        markersize=7.5, markeredgecolor="#222222", label=country
    )
    for country, marker in country_markers.items()
    if country in df["country"].values
]
leg2 = ax.legend(
    handles=country_handles,
    title="2. Country (shape)",
    title_fontsize=8.4,
    fontsize=8.0,
    loc="upper left",
    bbox_to_anchor=(1.02, 0.77),
    frameon=True,
    edgecolor="#dddddd",
)
ax.add_artist(leg2)

overrun_handles = [
    mlines.Line2D(
        [], [], color="#e0e0e0", marker="o", linestyle="None",
        markersize=8.5, markeredgecolor="#222222", markeredgewidth=1.1,
        label="< 2.0× budget"
    ),
    mlines.Line2D(
        [], [], color="#e0e0e0", marker="o", linestyle="None",
        markersize=8.5, markeredgecolor="#c1121f", markeredgewidth=3.0,
        label="≥ 2.0× budget"
    ),
]
leg3 = ax.legend(
    handles=overrun_handles,
    title="3. Cost overrun (edge)",
    title_fontsize=8.4,
    fontsize=8.0,
    loc="upper left",
    bbox_to_anchor=(1.02, 0.47),
    frameon=True,
    edgecolor="#dddddd",
)
ax.add_artist(leg3)

cap_refs = [1600, 2500, 3300]
cap_handles = [
    ax.scatter(
        [], [], s=c * AREA_SCALE, c="#cccccc",
        edgecolors="#333333", linewidths=0.9, label=f"{c:,} MWe"
    )
    for c in cap_refs
]
leg4 = ax.legend(
    handles=cap_handles,
    title="4. Capacity (area)",
    title_fontsize=8.4,
    fontsize=8.0,
    loc="upper left",
    bbox_to_anchor=(1.02, 0.27),
    frameon=True,
    edgecolor="#dddddd",
    labelspacing=1.15,
    borderpad=0.7,
)

plt.tight_layout()
plt.savefig(OUTPUT_PATH, dpi=300, bbox_inches="tight", bbox_extra_artists=(leg1, leg2, leg3, leg4))
plt.show()