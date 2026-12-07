import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from shapely.geometry import Polygon, LineString

# 1. PŘÍMÉ NAČTENÍ DAT Z OTEVŘENÝCH REPOZITÁŘŮ (zdroje ze Slidu 11)
WRI_URL = (
    "https://raw.githubusercontent.com/wri/global-power-plant-database/"
    "master/output_database/global_power_plant_database.csv"
)
NE_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
    "master/geojson/ne_50m_admin_0_countries.geojson"
)

print("Stahuji databázi elektráren WRI a podkladovou mapu Natural Earth...")
df = pd.read_csv(WRI_URL, low_memory=False)
world = gpd.read_file(NE_URL)

# Převod elektráren na GeoDataFrame (WGS84 -> Robinsonova projekce)
ROBINSON_CRS = "+proj=robin +lon_0=0 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"

gdf_plants = gpd.GeoDataFrame(
    df,
    geometry=gpd.points_from_xy(df["longitude"], df["latitude"]),
    crs="EPSG:4326",
).to_crs(ROBINSON_CRS)

world_robin = world.to_crs(ROBINSON_CRS)

# 2. VYTVOŘENÍ OBÁLKY GLÓBU A ZEMĚPISNÉ SÍTĚ (GRATICULE) V ROBINSONOVĚ PROJEKCI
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

# 3. GENEROVÁNÍ HEXAGONÁLNÍ SÍTĚ (poloměr buňky 260 km)
def create_hex_grid(bounds, radius_m=270_000, crs=ROBINSON_CRS):
    xmin, ymin, xmax, ymax = bounds
    dx = np.sqrt(3) * radius_m
    dy = 1.5 * radius_m
    angles = np.deg2rad([30, 90, 150, 210, 270, 330])

    hexagons = []
    cols = int(np.ceil((xmax - xmin) / dx)) + 2
    rows = int(np.ceil((ymax - ymin) / dy)) + 2

    for row in range(rows):
        y = ymin + row * dy
        x_offset = (dx / 2) if (row % 2 == 1) else 0
        for col in range(cols):
            x = xmin + col * dx + x_offset
            verts = [(x + radius_m * np.cos(a), y + radius_m * np.sin(a)) for a in angles]
            hexagons.append(Polygon(verts))

    grid = gpd.GeoDataFrame({"hex_id": range(len(hexagons))}, geometry=hexagons, crs=crs)
    return gpd.clip(grid, globe_poly)

hex_grid = create_hex_grid(globe_poly.total_bounds, radius_m=260_000)

# 4. AGREGACE INSTALOVANÉ KAPACITY VĚTRU A SOLÁRU DO HEXAGONŮ
renewables = gdf_plants[gdf_plants["primary_fuel"].isin(["Solar", "Wind"])].copy()
joined = gpd.sjoin(renewables, hex_grid, how="inner", predicate="within")

hex_agg = (
    joined.groupby("hex_id", as_index=False)["capacity_mw"]
    .sum()
    .rename(columns={"capacity_mw": "re_capacity_mw"})
)
hex_active = hex_grid.merge(hex_agg, on="hex_id", how="inner")

# 5. VYKRESLENÍ MAPY
fig, ax = plt.subplots(figsize=(14, 7.5), dpi=300)
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

# Oceán, pevnina a zeměpisná síť
globe_poly.plot(ax=ax, color="#dfeef5", edgecolor="none", zorder=1)
world_robin.plot(ax=ax, color="#f2f2eb", edgecolor="#b8b8ae", linewidth=0.4, zorder=2)
graticules.plot(ax=ax, color="#8fa8b5", linewidth=0.35, alpha=0.45, zorder=3)

# Vrstva: Instalovaná kapacita větru a soláru podle hexagonů (logaritmická škála)
norm = mcolors.LogNorm(vmin=10, vmax=hex_active["re_capacity_mw"].max())
hex_active.plot(
    column="re_capacity_mw",
    ax=ax,
    cmap="GnBu",
    norm=norm,
    edgecolor="#5a8f99",
    linewidth=0.25,
    alpha=0.88,
    zorder=4,
    legend=True,
    legend_kwds={
        "label": "Aggregated installed capacity of renewables – wind and solar",
        "format": "%g MW",
        "orientation": "horizontal",
        "shrink": 0.42,
        "pad": 0.02,
        "aspect": 28,
    },
)

# Obrys glóbu navrch pro čisté oříznutí hran
globe_poly.plot(ax=ax, color="none", edgecolor="#4a5568", linewidth=0.8, zorder=6)

# Nadpis a zdrojová poznámka
ax.set_title(
    "Spatial Concentration of Installed Wind and Solar Capacity",
    fontsize=13,
    fontweight="bold",
    loc="center",
    pad=12,
    color="#111111",
)

fig.text(
    0.125,
    0.04,
    "Source: WRI Global Power Plant Database v1.3.0 (solar and wind installed capacity); Natural Earth 1:50m. Existing capacity shows deployment, not site suitability. Projection: Robinson.",
    fontsize=8,
    color="#4a5568",
)

ax.set_axis_off()
plt.tight_layout()
plt.savefig("map1.png", dpi=300, bbox_inches="tight")
plt.show()