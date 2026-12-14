#!/usr/bin/env python3
"""
P2-3.2  Walking travel time to the nearest health facility (baseline scenario)
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

What this script does
---------------------
1. Reads the 100 m DEM and ESA WorldCover grids (EPSG:32644).
2. Rasterises the OSM roads/trails snapshot of 1 Nov 2023 onto the same grid.
3. Builds a directed 8-neighbour graph in which the walking time of each move
   follows Tobler's hiking function (direction-aware: uphill is slower, gentle
   downhill is faster), reduced by x0.6 away from mapped roads/trails.
4. Runs a multi-source Dijkstra from the facility cells (on the reversed graph,
   so the result is the time to WALK FROM each cell TO the nearest facility).
5. Writes travel-time and nearest-facility rasters plus a QA summary.

Usage: python P2_03_walking_travel_time.py <data/raw> <data/processed> <out dir> [facility gpkg] [scenario name]

Method references
-----------------
Tobler, W. (1993) Three presentations on geographical analysis and modeling.
    NCGIA Technical Report 93-1.  W = 6 * exp(-3.5 * |S + 0.05|)  [km/h],
    S = dh/dx (gradient in the direction of travel); ~5 km/h on flat ground.
    Off-path travel: speed multiplied by 0.6 (Tobler's own correction).

Analyst assumptions (all documented in docs/methodology_log.md)
---------------------------------------------------------------
* Elevation differences are taken between adjacent 100 m DEM cells, which
  smooths real terrain and therefore can UNDER-estimate travel time on
  very steep ground.
* Permanent water (WorldCover class 80) is impassable except on cells crossed
  by a mapped road/trail (treated as a bridge/ford).
* Any cell crossed by an OSM highway line counts as "on path"; a move is on
  path only if BOTH its start and end cells are on path.
* Facilities are snapped to the 100 m cell that contains them.
"""
import json, sys, time
import numpy as np
import rasterio
from rasterio import features
import geopandas as gpd
from shapely.geometry import LineString
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

# ------------------------------------------------------------------ paths
RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
OUT = sys.argv[3] if len(sys.argv) > 3 else "data/processed"
FAC = sys.argv[4] if len(sys.argv) > 4 else "facilities_base_v2.gpkg"
SCEN = sys.argv[5] if len(sys.argv) > 5 else "baseline"

# ------------------------------------------------------------- parameters
OFF_PATH_FACTOR = 0.6      # Tobler (1993)
WATER_CLASS = 80           # ESA WorldCover permanent water
CELL = 100.0               # metres
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def tobler_kmh(gradient):
    """Tobler's hiking function. gradient = dh/dx (rise over run)."""
    return 6.0 * np.exp(-3.5 * np.abs(gradient + 0.05))


def self_test():
    """Sanity checks on the speed function and flat-ground crossing times."""
    flat = tobler_kmh(0.0)
    assert abs(flat - 5.04) < 0.01, flat
    t_path = CELL / (flat * 1000 / 60)                    # minutes per 100 m
    t_off = t_path / OFF_PATH_FACTOR
    print(f"[test] flat speed {flat:.2f} km/h | 100 m on path {t_path:.2f} min | off path {t_off:.2f} min")
    for deg in (-30, -10, -5, 0, 5, 10, 20, 30):
        print(f"[test]   slope {deg:>4d} deg -> {tobler_kmh(np.tan(np.radians(deg))):.2f} km/h")


def rasterise_paths(roads_json, shape, transform, crs):
    """Return a boolean grid: True where an OSM highway line touches the cell."""
    els = json.load(open(roads_json))["elements"]
    geoms = [LineString([(p["lon"], p["lat"]) for p in e["geometry"]])
             for e in els if len(e.get("geometry", [])) > 1]
    g = gpd.GeoSeries(geoms, crs=4326).to_crs(crs)
    m = features.rasterize(((geom, 1) for geom in g), out_shape=shape,
                           transform=transform, fill=0, all_touched=True, dtype="uint8")
    return m.astype(bool), len(geoms)


def build_graph(dem, valid, passable, path):
    """Reversed directed graph: entry [b, a] = minutes to walk a -> b.
    A Dijkstra search from the facilities along these entries therefore gives
    the time to walk from each cell to the facility."""
    H, W = dem.shape
    ids = np.arange(H * W, dtype=np.int64).reshape(H, W)
    rows, cols, wts = [], [], []
    for dy, dx in DIRS:
        oy0, oy1 = max(0, -dy), H - max(0, dy)
        ox0, ox1 = max(0, -dx), W - max(0, dx)
        o = (slice(oy0, oy1), slice(ox0, ox1))
        d = (slice(oy0 + dy, oy1 + dy), slice(ox0 + dx, ox1 + dx))
        ok = valid[o] & valid[d] & passable[o] & passable[d]
        horiz = CELL * (np.sqrt(2.0) if dy and dx else 1.0)
        dh = dem[d] - dem[o]                               # walking o -> d
        speed = tobler_kmh(dh / horiz)                     # km/h
        on_path = path[o] & path[d]
        speed = np.where(on_path, speed, speed * OFF_PATH_FACTOR)
        length = np.sqrt(horiz ** 2 + dh ** 2)             # along-slope metres
        minutes = length / (speed * 1000.0 / 60.0)
        a = ids[o][ok]; b = ids[d][ok]
        rows.append(b); cols.append(a); wts.append(minutes[ok])
    r = np.concatenate(rows); c = np.concatenate(cols); w = np.concatenate(wts)
    g = coo_matrix((w, (r, c)), shape=(H * W, H * W)).tocsr()
    return g


def main():
    t0 = time.time()
    self_test()
    with rasterio.open(f"{RAW}/dem_glo30_100m.tif") as r:
        dem = r.read(1).astype("float64"); prof = r.profile; transform = r.transform; crs = r.crs
    with rasterio.open(f"{RAW}/worldcover_2021_100m.tif") as r:
        wc = r.read(1)
    valid = (wc > 0) & ~np.isnan(dem)
    dem = np.where(valid, dem, 0.0)
    path, n_lines = rasterise_paths(f"{RAW}/osm_roads_20231101_raw.json", dem.shape, transform, crs)
    print(f"[data] grid {dem.shape} | valid cells {valid.sum():,} | OSM lines {n_lines:,} | path cells {path.sum():,}")
    passable = (wc != WATER_CLASS) | path
    print(f"[data] water cells {(wc == WATER_CLASS).sum():,} (impassable off-path)")

    g = build_graph(dem, valid, passable, path)
    print(f"[graph] nodes {g.shape[0]:,} | edges {g.nnz:,} | built in {time.time() - t0:.0f}s")

    fac = gpd.read_file(f"{PROC}/{FAC}").to_crs(crs)
    fac = fac[fac["is_service_site"]].copy()
    cr = [rasterio.transform.rowcol(transform, p.x, p.y) for p in fac.geometry]
    fac["row"] = [c[0] for c in cr]; fac["col"] = [c[1] for c in cr]
    H, W = dem.shape
    inside = (fac.row.between(0, H - 1)) & (fac.col.between(0, W - 1))
    fac = fac[inside]
    fac = fac[valid[fac.row.values, fac.col.values]]
    src = (fac.row.values * W + fac.col.values).astype(np.int32)
    print(f"[facilities] service sites used as sources: {len(fac)}")

    dist, pred, srcs = dijkstra(g, directed=True, indices=src, min_only=True, return_predecessors=True)
    print(f"[dijkstra] done in {time.time() - t0:.0f}s")
    tt = dist.reshape(H, W).astype("float32")
    tt[~valid | ~np.isfinite(tt)] = np.nan
    near = np.full(H * W, -1, dtype="int32")
    ok = srcs >= 0
    lut = dict(zip(src.tolist(), fac["fac_id"].tolist()))
    near[ok] = np.vectorize(lut.get)(srcs[ok])
    near = near.reshape(H, W); near[~valid] = -1

    p = prof.copy(); p.update(dtype="float32", count=1, nodata=np.nan, compress="deflate")
    with rasterio.open(f"{OUT}/travel_time_walk_min_{SCEN}.tif", "w", **p) as dst:
        dst.write(tt, 1)
    p.update(dtype="int32", nodata=-1)
    with rasterio.open(f"{OUT}/nearest_facility_id_{SCEN}.tif", "w", **p) as dst:
        dst.write(near, 1)

    v = tt[valid]
    print("[QA] valid cells:", valid.sum(), "| unreachable (inf):", int(np.isinf(dist.reshape(H, W)[valid]).sum()))
    pc = np.nanpercentile(v, [10, 25, 50, 75, 90, 99]); print("[QA] minutes, percentiles 10/25/50/75/90/99:", np.round(pc, 1))
    print("[QA] max minutes:", round(float(np.nanmax(v)), 1), "| share of area within 30/60/120 min:",
          [round(float((v <= m).mean()) * 100, 1) for m in (30, 60, 120)])


if __name__ == "__main__":
    main()
