from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

OUTPUT_PATH = Path(__file__).with_name("slide03_renewable_4var.png")
CSV_PATH = Path(__file__).with_name("irena_table_s1_2024.csv")

# Bubble colors and label positions are display settings, not data values.
style_data = [
    {
        "technology": "Onshore wind",
        "color": "#2b7a9b",
        "offset": (12, -3),
        "ha": "left",
    },
    {
        "technology": "Solar PV",
        "color": "#e59a3c",
        "offset": (12, 18),
        "ha": "left",
    },
    {
        "technology": "Offshore wind",
        "color": "#6ec1b0",
        "offset": (-19, -14),
        "ha": "right",
    },
    {
        "technology": "Hydropower",
        "color": "#4800ff9b",
        "offset": (0, 35),
        "ha": "center",
    },
]

df = pd.read_csv(CSV_PATH)
required_columns = {
    "technology",
    "installed_cost_2024_usd_kw",
    "capacity_factor_2024_pct",
    "lcoe_2024_usd_mwh",
}
missing_columns = required_columns.difference(df.columns)
if missing_columns:
    raise ValueError(
        f"{CSV_PATH} is missing required columns: {', '.join(sorted(missing_columns))}"
    )
if df.empty:
    raise ValueError(f"{CSV_PATH} contains no data rows")

STYLE_SETTINGS = {
    row["technology"]: (row["color"], row["offset"], row["ha"])
    for row in style_data
}
STYLE_SETTINGS.update(
    {
        "Bioenergy": ("#8c564b", (-30, 12), "right"),
        "Geothermal": ("#d62728", (-30, -15), "right"),
        "CSP": ("#9467bd", (-12, -42), "right"),
    }
)
DEFAULT_STYLE = ("#777777", (12, 0), "left")

# 2. Figure setup sized for a clean 65% slide panel
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=300)

# Scale factor converts USD/kW directly to marker area (points^2)
AREA_SCALE = 0.28

ax.scatter(
    df["lcoe_2024_usd_mwh"],
    df["capacity_factor_2024_pct"],
    s=df["installed_cost_2024_usd_kw"] * AREA_SCALE,
    c=[
        STYLE_SETTINGS.get(technology, DEFAULT_STYLE)[0]
        for technology in df["technology"]
    ],
    edgecolors="#222222",
    linewidths=1.1,
    alpha=0.92,
    zorder=3,
)

# 3. Direct data labels with controlled offsets
for _, row in df.iterrows():
    _, offset, ha = STYLE_SETTINGS.get(row["technology"], DEFAULT_STYLE)
    label_text = (
        f"{row['technology']}\n"
        f"${row['lcoe_2024_usd_mwh']:.0f}/MWh | "
        f"{row['capacity_factor_2024_pct']:.1f}% CF\n"
        f"(${row['installed_cost_2024_usd_kw']:,}/kW)"
    )
    ax.annotate(
        label_text,
        xy=(row["lcoe_2024_usd_mwh"], row["capacity_factor_2024_pct"]),
        xytext=offset,
        textcoords="offset points",
        ha=ha,
        va="center",
        fontsize=8.5,
        color="#1a1a1a",
        linespacing=1.25,
        zorder=4,
    )

# 4. Axes, padding, and clean framing
for values, set_limits in (
    (df["lcoe_2024_usd_mwh"], ax.set_xlim),
    (df["capacity_factor_2024_pct"], ax.set_ylim),
):
    padding = max((values.max() - values.min()) * 0.1, 1)
    set_limits(values.min() - padding, values.max() + padding)
ax.set_xlabel("Global weighted-average LCOE (2024 USD/MWh)", fontsize=10.5, labelpad=8)
ax.set_ylabel("Capacity factor (%)", fontsize=10.5, labelpad=8)
ax.set_title(
    "Renewable Cost, Capacity Factor, and Capital Intensity (2024)",
    fontsize=12.5,
    fontweight="bold",
    pad=12,
    loc="left",
)

ax.grid(True, linestyle="--", linewidth=0.6, color="#d9d9d9", zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# 5. Proportional bubble-area legend (matches exact scatter scale)
ref_costs = [1000, 2000, 3000, 4000]
legend_handles = [
    ax.scatter(
        [], [],
        s=cost * AREA_SCALE,
        c="#cccccc",
        edgecolors="#444444",
        linewidths=0.9,
        label=f"${cost:,}/kW",
    )
    for cost in ref_costs
]

ax.legend(
    handles=legend_handles,
    title="Installed cost (bubble area)",
    title_fontsize=9,
    fontsize=9.5,
    loc="upper left",
    bbox_to_anchor=(1.02, 1),
    frameon=True,
    facecolor="white",
    edgecolor="#dddddd",
    labelspacing=3,
    borderpad=2.5,
)

fig.tight_layout(rect=(0, 0, 0.8, 1))
fig.savefig(OUTPUT_PATH, dpi=300)
plt.show()