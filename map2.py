import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.lines as mlines
from shapely.geometry import Polygon, LineString

# 1. NAČTENÍ DAT (zdroje ze Slidu 11)
OWID_URL = "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv"
NE_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
    "master/geojson/ne_50m_admin_0_countries.geojson"
)

print("Downloading OWID Energy dataset and Natural Earth boundaries...")
owid = pd.read_csv(OWID_URL)
world = gpd.read_file(NE_URL)

# 2. VÝPOČET 10LETÉ ZMĚNY (2014–2024)
YEAR_START, YEAR_END = 2014, 2024

# Filtrování pouze na státy (3písmenné ISO kódy)
df = owid[
    owid["iso_code"].notna()
    & (owid["iso_code"].str.len() == 3)
    & (owid["year"].isin([YEAR_START, YEAR_END]))
].copy()

# Součet podílu větru a soláru na výrobě elektřiny (%)
has_re = df["wind_share_elec"].notna() | df["solar_share_elec"].notna()
df["re_share"] = np.where(
    has_re,
    df["wind_share_elec"].fillna(0) + df["solar_share_elec"].fillna(0),
    np.nan,
)

piv = df.pivot(
    index="iso_code",
    columns="year",
    values=["re_share", "nuclear_electricity"],
)

summary = pd.DataFrame(index=piv.index)
summary["re_share_change_pp"] = (
    piv[("re_share", YEAR_END)] - piv[("re_share", YEAR_START)]
)
summary["nuc_twh_start"] = piv[("nuclear_electricity", YEAR_START)]
summary["nuc_twh_end"] = piv[("nuclear_electricity", YEAR_END)]
summary["nuc_twh_change"] = summary["nuc_twh_end"] - summary["nuc_twh_start"]
summary = summary.reset_index()

# 3. PROPOJENÍ S GEOMETRIÍ V ROBINSONOVĚ PROJEKCI
ROBINSON_CRS = "+proj=robin +lon_0=0 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"

# Odstranění Antarktidy pro lepší využití plochy a oprava ISO kódů (ADM0_A3 řeší FRA i NOR)
world = world[world["ADM0_A3"] != "ATA"].copy()
world_merged = world.merge(summary, left_on="ADM0_A3", right_on="iso_code", how="left")
world_robin = world_merged.to_crs(ROBINSON_CRS)

# Body pro státy s jadernou energetikou (reprezentativní bod uvnitř pevniny)
nuc_countries = world_robin[
    (world_robin["nuc_twh_start"].fillna(0) > 0.5)
    | (world_robin["nuc_twh_end"].fillna(0) > 0.5)
].copy()
nuc_countries["geometry"] = nuc_countries.geometry.representative_point()
# Seřazení od největších změn po nejmenší, aby se malé symboly nezakryly
nuc_countries["abs_change"] = nuc_countries["nuc_twh_change"].abs()
nuc_countries = nuc_countries.sort_values("abs_change", ascending=False)

# 4. OBÁLKA GLÓBU A ZEMĚPISNÁ SÍŤ (GRATICULE)
lons = np.linspace(-180, 180, 360)
lats = np.linspace(-90, 90, 180)
globe_coords = (
    [(lon, -90) for lon in lons]
    + [(180, lat) for lat in lats]
    + [(lon, 90) for lon in lons[::-1]]
    + [(-180, lat) for lat in lats[::-1]]
)
globe_poly = gpd.GeoSeries([Polygon(globe_coords)], crs="EPSG:4326").to_crs(ROBINSON_CRS)

graticule_lines = []
for lon in range(-150, 180, 30):
    graticule_lines.append(LineString([(lon, lat) for lat in np.linspace(-90, 90, 180)]))
for lat in range(-60, 90, 30):
    graticule_lines.append(LineString([(lon, lat) for lon in np.linspace(-180, 180, 360)]))
graticules = gpd.GeoSeries(graticule_lines, crs="EPSG:4326").to_crs(ROBINSON_CRS)

# 5. VYKRESLENÍ MAPY
fig, ax = plt.subplots(figsize=(14, 7.6), dpi=300)
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

# Oceán a zeměpisná síť
globe_poly.plot(ax=ax, color="#dfeef5", edgecolor="none", zorder=1)
graticules.plot(ax=ax, color="#8fa8b5", linewidth=0.35, alpha=0.45, zorder=2)

# Vrstva 1: Kartogram nárůstu podílu větru a soláru (procentní body)
norm = mcolors.Normalize(vmin=0, vmax=35)
world_robin.plot(
    column="re_share_change_pp",
    ax=ax,
    cmap="YlGnBu",
    norm=norm,
    edgecolor="#9e9e94",
    linewidth=0.35,
    missing_kwds={"color": "#eaeae4", "edgecolor": "#b8b8ae", "label": "No data"},
    zorder=3,
    legend=True,
    legend_kwds={
        "label": "Wind + Solar share of electricity generation: 10-year change (percentage points, 2014–2024)",
        "orientation": "horizontal",
        "shrink": 0.48,
        "pad": 0.02,
        "aspect": 30,
        "extend": "max",
    },
)

# Vrstva 2: Divergující symboly čisté změny jaderné výroby (TWh)
AREA_SCALE = 0.5  # měřítko plochy kružnice

def get_nuc_color(val):
    if pd.isna(val):
        return "#AEBD3A"
    if val > 2:
        return "#e80909"   # čistý nárůst jaderné výroby
    elif val < -2:
        return "#00e20b"   # čistý pokles / odstavování
    return "#AEBD3A"       # stagnace (±2 TWh)

nuc_colors = [get_nuc_color(v) for v in nuc_countries["nuc_twh_change"]]
# Minimální viditelná velikost i pro stagnující státy
nuc_sizes = np.maximum(nuc_countries["abs_change"] * AREA_SCALE, 28)

nuc_countries.plot(
    ax=ax,
    markersize=nuc_sizes,
    color=nuc_colors,
    edgecolor="white",
    linewidth=0.8,
    alpha=0.92,
    zorder=4,
)

# Obrys glóbu navrch
globe_poly.plot(ax=ax, color="none", edgecolor="#4a5568", linewidth=0.8, zorder=5)

# Legenda pro změnu jaderné výroby
legend_items = [
    ("#00e20b", 100, "Net decline (−100 TWh)"),
    ("#42bc48", 25, "Net decline (−25 TWh)"),
    ("#AEBD3A", 18, "Stagnant (±2 TWh)"),
    ("#be2b2b", 25, "Net gain (+25 TWh)"),
    ("#e80909", 250, "Net gain (+250 TWh)"),
]

handles = [
    mlines.Line2D(
        [],
        [],
        color=col,
        marker="o",
        linestyle="None",
        markersize=np.sqrt(max(val * AREA_SCALE, 28)),
        markeredgecolor="white",
        markeredgewidth=0.8,
        label=lbl,
    )
    for col, val, lbl in legend_items
]

leg = ax.legend(
    handles=handles,
    title="Net nuclear generation (%) in \nchange (2014–2024)",
    loc="lower left",
    bbox_to_anchor=(0.015, 0.05),
    frameon=True,
    facecolor="white",
    edgecolor="#cbd5e0",
    fontsize=8.2,
    title_fontsize=8.8,
    labelspacing=0.85,
)
leg.set_zorder(6)

# Nadpis a citace zdroje
ax.set_title(
    "10-Year Low-Carbon Shift: Wind & Solar Growth vs. Net Nuclear Change (2014–2024)",
    fontsize=12.5,
    fontweight="bold",
    loc="center",
    pad=12,
    color="#111111",
)

fig.text(
    0.125,
    0.035,
    "Source: Our World in Data Energy Dataset (Ember & Energy Institute, 2014–2024); Natural Earth 1:50m. Projection: Robinson.",
    fontsize=8,
    color="#4a5568",
)

ax.set_axis_off()
plt.tight_layout()
plt.savefig("map2.png", dpi=300, bbox_inches="tight")
plt.show()