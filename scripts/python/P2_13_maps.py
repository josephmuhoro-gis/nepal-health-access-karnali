"""P2-13: print-quality maps for the Jajarkot / Rukum West / Salyan health-access project.
Inputs: data/processed/study_area_palikas.gpkg, travel_time_walk_min_baseline.tif,
        data/package/facilities_v2.csv, palika_priority_index.csv, palika_access_indicators.csv
Outputs: maps/*.png (300 dpi). Usage: python P2_13_maps.py <project_root>"""
import sys, pathlib
import numpy as np, pandas as pd, geopandas as gpd, rasterio
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm, LinearSegmentedColormap, Normalize
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(".")
out = root / "maps"; out.mkdir(exist_ok=True)
pal = gpd.read_file(root / "data/processed/study_area_palikas.gpkg")[["adm3_pcode", "adm3_name", "adm2_name", "geometry"]]
pri = pd.read_csv(root / "data/package/palika_priority_index.csv", skiprows=[1])
ind = pd.read_csv(root / "data/package/palika_access_indicators.csv", skiprows=[1])
fac = pd.read_csv(root / "data/package/facilities_v2.csv", skiprows=[1])
fac = gpd.GeoDataFrame(fac, geometry=gpd.points_from_xy(fac.lon, fac.lat), crs=4326).to_crs(pal.crs)
pal = pal.merge(pri[["adm3_pcode", "priority_score", "rank", "tier"]], on="adm3_pcode").merge(
    ind[["adm3_pcode", "fac_pct_beyond_120", "fac_n_beyond_120", "pop_total"]], on="adm3_pcode")
dist = pal.dissolve("adm2_name")
INK, MUTED, BG = "#222222", "#6b6b6b", "#ffffff"
SRC = ("Sources: OCHA COD-AB Nepal boundaries (Survey Department of Nepal); WHO Nepal health facility list; OpenStreetMap contributors (ODbL); "
       "WorldPop 2020; Copernicus DEM; ESA WorldCover 2021. Analysis: J. M. Mwangi.")
orange = LinearSegmentedColormap.from_list("o", ["#fdeadc", "#f4a96b", "#c9611f", "#7e3108"])

def base(title, sub, note):
    fig = plt.figure(figsize=(8.27, 10.5), facecolor=BG)
    ax = fig.add_axes([0.04, 0.20, 0.92, 0.64]); ax.set_axis_off(); ax.set_aspect(1.0)
    fig.text(0.05, 0.94, title, fontsize=18, fontweight="bold", color=INK, va="top")
    fig.text(0.05, 0.905, sub, fontsize=10.5, color=MUTED, va="top")
    fig.text(0.05, 0.075, note + "\n" + SRC, fontsize=7, color=MUTED, va="top", wrap=True)
    ax2 = fig.add_axes([0.84, 0.12, 0.10, 0.06]); ax2.set_axis_off(); ax2.set_xlim(0, 1); ax2.set_ylim(0, 1)
    ax2.annotate("N", (0.5, 0.95), ha="center", fontsize=10, fontweight="bold", color=INK)
    ax2.annotate("", (0.5, 0.9), (0.5, 0.4), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2))
    return fig, ax

def scalebar(fig, ax, km=20):
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    L = km * 1000; bx = x0 + 0.03 * (x1 - x0); by = y0 + 0.03 * (y1 - y0)
    ax.plot([bx, bx + L], [by, by], color=INK, lw=2.5, solid_capstyle="butt")
    ax.text(bx + L / 2, by + 0.012 * (y1 - y0), f"{km} km", ha="center", fontsize=8, color=INK)

def outlines(ax, labels=None):
    pal.boundary.plot(ax=ax, color="white", linewidth=0.5)
    dist.boundary.plot(ax=ax, color=INK, linewidth=0.9)
    for _, r in dist.iterrows():
        p = r.geometry.representative_point()
        ax.annotate(r.name.upper() if isinstance(r.name, str) else "", (p.x, p.y), ha="center", fontsize=7, color=INK, alpha=0.0)
    if labels is not None:
        for _, r in labels.iterrows():
            p = r.geometry.representative_point()
            ax.annotate(r["adm3_name"], (p.x, p.y), ha="center", va="center", fontsize=6.5, color=INK,
                        bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.8))

# ---- Map 1: walking time to nearest service site
with rasterio.open(root / "data/processed/travel_time_walk_min_baseline.tif") as r:
    a = r.read(1).astype("float64"); ext = [r.bounds.left, r.bounds.right, r.bounds.bottom, r.bounds.top]
    from rasterio.features import geometry_mask
    inside = ~geometry_mask(pal.geometry, out_shape=a.shape, transform=r.transform)
    a[~inside] = np.nan  # show the surface only inside the study area (the ring of outside facilities still shapes the times)
bins = [0, 30, 60, 120, 240, 2000]
cols = ["#fff3e6", "#fbc990", "#f08a3c", "#c04a14", "#6e2307"]
labs = ["under 30 min", "30 to 60 min", "1 to 2 hours", "2 to 4 hours", "over 4 hours"]
fig, ax = base("How far is the nearest health facility?",
               "Walking time over terrain to the nearest service site, Jajarkot, Rukum West and Salyan, Karnali Province",
               "Terrain-aware walking model (Tobler hiking function on a 100 m grid; slower off mapped paths; water impassable). "
               "Times are model estimates, not surveyed travel times.")
ax.imshow(np.ma.masked_invalid(a), cmap=ListedColormap(cols), norm=BoundaryNorm(bins, 5), extent=ext, origin="upper", interpolation="nearest")
ax.set_xlim(pal.total_bounds[0], pal.total_bounds[2]); ax.set_ylim(pal.total_bounds[1], pal.total_bounds[3])
outlines(ax)
sites = fac[(fac.is_service_site == 1)]
sites_in = sites[sites.within(pal.union_all())]
hosp = sites_in[sites_in.level.isin(["district_hospital", "referral_hospital"])]
ax.scatter(sites_in.geometry.x, sites_in.geometry.y, s=6, c="#1d3b5c", alpha=0.8, linewidths=0, zorder=5)
ax.scatter(hosp.geometry.x, hosp.geometry.y, s=70, marker="*", c="#1d3b5c", edgecolors="white", linewidths=0.6, zorder=6)
scalebar(fig, ax)
h = [Patch(fc=c, label=l) for c, l in zip(cols, labs)]
h += [Line2D([], [], marker="o", ls="", color="#1d3b5c", ms=4, label="Service site"),
      Line2D([], [], marker="*", ls="", color="#1d3b5c", ms=10, label="District or referral hospital"),
      Line2D([], [], color=INK, lw=1, label="District boundary")]
fig.legend(handles=h, loc="lower left", bbox_to_anchor=(0.05, 0.095), ncol=3, frameon=False, fontsize=8, title="Walking time to nearest service site", title_fontsize=9, alignment="left")
fig.savefig(out / "P2_map1_walking_time_to_facility.png", dpi=300, facecolor=BG); plt.close(fig); print("map1")

# ---- Map 2: priority tiers
tcol = {"1 - highest priority": "#7e3108", "2 - high": "#e08a45", "3 - moderate": "#fbe1cb"}
fig, ax = base("Where to prioritise: municipality priority tiers",
               "Composite of access deficit, hospital access, vulnerable people, facility fragility and road dependence",
               "Ranking is robust to weights and to leaving out ring facilities (see DATA_QUALITY.md). Suitable for prioritising assessment visits, outreach and stock pre-positioning.")
pal.plot(ax=ax, color=pal.tier.map(tcol), edgecolor="white", linewidth=0.6)
dist.boundary.plot(ax=ax, color=INK, linewidth=0.9)
for _, r in pal[pal.tier == "1 - highest priority"].iterrows():
    p = r.geometry.representative_point()
    ax.annotate(f"{int(r['rank'])}. {r.adm3_name}", (p.x, p.y), ha="center", va="center", fontsize=7, color=INK,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
scalebar(fig, ax)
fig.legend(handles=[Patch(fc=v, label=k) for k, v in tcol.items()], loc="lower left", bbox_to_anchor=(0.05, 0.12), ncol=3,
           frameon=False, fontsize=8.5, title="Priority tier (numbers show rank of tier 1)", title_fontsize=9, alignment="left")
fig.savefig(out / "P2_map2_priority_tiers.png", dpi=300, facecolor=BG); plt.close(fig); print("map2")

# ---- Map 3: share beyond 120 min
fig, ax = base("Who lives more than two hours from care?",
               "Share of residents more than 120 minutes' walk from the nearest service site, by municipality (baseline)",
               "Population: WorldPop 2020 constrained estimate, which predates earthquake displacement. Municipalities with the highest shares are labelled.")
norm = Normalize(0, 100)
pal.plot(ax=ax, column="fac_pct_beyond_120", cmap=orange, norm=norm, edgecolor="white", linewidth=0.6)
dist.boundary.plot(ax=ax, color=INK, linewidth=0.9)
outlines_labels = pal.nlargest(7, "fac_pct_beyond_120")
for _, r in outlines_labels.iterrows():
    p = r.geometry.representative_point()
    ax.annotate(f"{r.adm3_name} {r.fac_pct_beyond_120:.0f}%", (p.x, p.y), ha="center", va="center", fontsize=6.5, color=INK,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))
scalebar(fig, ax)
cax = fig.add_axes([0.06, 0.135, 0.36, 0.014])
cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=orange), cax=cax, orientation="horizontal"); cb.outline.set_visible(False)
cb.ax.tick_params(labelsize=8, colors=MUTED, length=0)
fig.text(0.06, 0.165, "Residents beyond 120 min walk (%)", fontsize=9, color=INK)
fig.savefig(out / "P2_map3_share_beyond_120min.png", dpi=300, facecolor=BG); plt.close(fig); print("map3")
