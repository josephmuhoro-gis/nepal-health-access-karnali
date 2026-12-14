#!/usr/bin/env python3
"""
P2-4.2  Road-link closure stress test: motorised access to referral hospitals
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

Question: which road links, if blocked (landslide, damaged bridge), add the most travel
time to the nearest hospital for people in the three districts?

Model
  * Destinations: 3 district hospitals (Jajarkot, Salyan, Rukum West) and the 8 referral
    hospitals just outside the study area (facilities_base_v2, levels district_hospital and
    referral_hospital).
  * Each 100 m move takes the faster of (a) walking, Tobler's hiking function as in P2_03,
    and (b) vehicle travel when both cells lie on a mapped road.
  * Vehicle speeds by OSM road class are ANALYST ASSUMPTIONS for Nepal's hill roads (no
    source cited); unpaved surface tags reduce them further. Sensitivity: speeds x0.7 and x1.3.
  * Candidate links = OSM road ways carrying the most people on their way to a hospital in the
    baseline (flow accumulation on the shortest-path tree, study-area population).
  * A closed way loses its vehicle speed (people can still walk across it).

Usage: python P2_08_road_closure_stress_test.py <data/raw> <data/processed> <out dir> [n_candidates]
"""
import sys, json, time, warnings, importlib.util
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio import features
from shapely.geometry import LineString
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
warnings.filterwarnings("ignore", category=RuntimeWarning)

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
OUT = sys.argv[3] if len(sys.argv) > 3 else "data/processed"
N_CAND = int(sys.argv[4]) if len(sys.argv) > 4 else 40
CAP = 1440.0                       # minutes; longer times (and unreachable) are capped at 24 h

spec = importlib.util.spec_from_file_location("tt", __file__.replace("P2_08_road_closure_stress_test", "P2_03_walking_travel_time"))
tt = importlib.util.module_from_spec(spec); spec.loader.exec_module(tt)

VEH_KMH = {"trunk": 35, "primary": 35, "secondary": 25, "tertiary": 20, "unclassified": 12,
           "residential": 12, "living_street": 8, "service": 10, "track": 8}
UNPAVED = {"ground", "unpaved", "dirt", "gravel", "earth", "mud", "sand", "compacted"}
DIRS = tt.DIRS; CELL = tt.CELL


def wmedian(x, w):
    o = np.argsort(x); c = np.cumsum(w[o]) / w.sum()
    return float(x[o][np.searchsorted(c, 0.5)])


def build_graph(dem, valid, passable, path, vkmh):
    """Reversed directed graph, entry [b, a] = minutes to go a -> b by the faster of walking or vehicle."""
    H, W = dem.shape
    ids = np.arange(H * W, dtype=np.int64).reshape(H, W)
    rows, cols, wts = [], [], []
    for dy, dx in DIRS:
        oy0, oy1 = max(0, -dy), H - max(0, dy); ox0, ox1 = max(0, -dx), W - max(0, dx)
        o = (slice(oy0, oy1), slice(ox0, ox1)); d = (slice(oy0 + dy, oy1 + dy), slice(ox0 + dx, ox1 + dx))
        ok = valid[o] & valid[d] & passable[o] & passable[d]
        horiz = CELL * (np.sqrt(2.0) if dy and dx else 1.0)
        dh = dem[d] - dem[o]
        speed = tt.tobler_kmh(dh / horiz)
        speed = np.where(path[o] & path[d], speed, speed * tt.OFF_PATH_FACTOR)
        walk = np.sqrt(horiz ** 2 + dh ** 2) / (speed * 1000.0 / 60.0)
        v = np.minimum(vkmh[o], vkmh[d])
        drive = np.where(v > 0, horiz / (np.maximum(v, 1e-9) * 1000.0 / 60.0), np.inf)
        rows.append(ids[d][ok]); cols.append(ids[o][ok]); wts.append(np.minimum(walk, drive)[ok])
    r = np.concatenate(rows); c = np.concatenate(cols); w = np.concatenate(wts)
    return coo_matrix((w, (r, c)), shape=(H * W, H * W)).tocsr()


def main():
    t0 = time.time()
    with rasterio.open(f"{RAW}/dem_glo30_100m.tif") as r:
        dem = r.read(1).astype("float64"); tr = r.transform; crs = r.crs
    with rasterio.open(f"{RAW}/worldcover_2021_100m.tif") as r:
        wc = r.read(1)
    with rasterio.open(f"{RAW}/worldpop_2020_age_sex_100m_v2.tif") as r:
        pop = np.nan_to_num(r.read(1)).astype("float64")
    valid = (wc > 0) & ~np.isnan(dem); dem = np.where(valid, dem, 0.0); H, W = dem.shape
    path, _ = tt.rasterise_paths(f"{RAW}/osm_roads_20231101_raw.json", dem.shape, tr, crs)
    passable = (wc != tt.WATER_CLASS) | path

    # ---- road raster: vehicle speed and way index (faster classes drawn last)
    els = json.load(open(f"{RAW}/osm_roads_20231101_raw.json"))["elements"]
    ways = []
    for e in els:
        hw = e["tags"].get("highway", "").replace("_link", "")
        if hw in VEH_KMH and len(e.get("geometry", [])) > 1:
            v = VEH_KMH[hw] * (0.7 if e["tags"].get("surface") in UNPAVED else 1.0)
            ln = LineString([(p["lon"], p["lat"]) for p in e["geometry"]])
            ways.append(dict(osm_id=e["id"], hw=hw, name=e["tags"].get("name"), ref=e["tags"].get("ref"),
                             surface=e["tags"].get("surface"), kmh=v, geometry=ln))
    wg = gpd.GeoDataFrame(ways, crs=4326).to_crs(crs).sort_values("kmh").reset_index(drop=True)
    wg["km"] = wg.length / 1000
    idx = features.rasterize(((g, i + 1) for i, g in enumerate(wg.geometry)), out_shape=(H, W), transform=tr,
                            fill=0, all_touched=True, dtype="int32")
    vk = np.zeros((H, W)); m = idx > 0; vk[m] = wg["kmh"].values[idx[m] - 1]
    print(f"[roads] vehicle ways {len(wg):,} | road cells {m.sum():,} | graph prep {time.time()-t0:.0f}s")

    pal = gpd.read_file(f"{PROC}/study_area_palikas.gpkg").to_crs(crs)
    study = features.rasterize(((x, 1) for x in pal.geometry), out_shape=(H, W), transform=tr, fill=0, dtype="uint8").astype(bool) & valid
    P = pop[study]; total = P.sum()
    fac = gpd.read_file(f"{PROC}/facilities_base_v2.gpkg").to_crs(crs)
    hosp = fac[fac["level"].isin(["district_hospital", "referral_hospital"])]
    rc = [rasterio.transform.rowcol(tr, p.x, p.y) for p in hosp.geometry]
    src = np.unique(np.array([a * W + b for a, b in rc if 0 <= a < H and 0 <= b < W and valid[a, b]], dtype=np.int32))
    print(f"[hospitals] {len(src)} destination cells (district + referral hospitals)")

    def run(vkmh, pred=False):
        g = build_graph(dem, valid, passable, path, vkmh)
        if pred:
            d, p, s = dijkstra(g, directed=True, indices=src, min_only=True, return_predecessors=True)
            return d, p
        return dijkstra(g, directed=True, indices=src, min_only=True)

    def stats(d):
        a = np.minimum(np.nan_to_num(d.reshape(H, W)[study], posinf=CAP), CAP)
        return dict(median_min=round(wmedian(a, P)), within_60=round(P[a <= 60].sum() / total * 100, 1),
                    within_120=round(P[a <= 120].sum() / total * 100, 1), within_240=round(P[a <= 240].sum() / total * 100, 1),
                    beyond_240=round(P[a > 240].sum()))

    # ---- baselines: walking only vs walking+vehicle, and speed sensitivity
    d_walk = run(np.zeros((H, W))); d_base, pred = run(vk, pred=True)
    print("[walk only]      ", stats(d_walk)); print("[walk + vehicle] ", stats(d_base))
    for f in (0.7, 1.3):
        print(f"[vehicle speeds x{f}] ", stats(run(vk * f)))
    for nm, d in (("hospital_walk_min", d_walk), ("hospital_motor_min", d_base)):
        p = rasterio.open(f"{RAW}/dem_glo30_100m.tif").profile; p.update(dtype="float32", count=1, nodata=np.nan, compress="deflate")
        arr = d.reshape(H, W).astype("float32"); arr[~valid] = np.nan
        with rasterio.open(f"{OUT}/travel_time_{nm}_baseline.tif", "w", **p) as dst: dst.write(arr, 1)

    # ---- flow accumulation on the shortest-path tree (study-area people)
    dist = d_base.copy(); flow = np.where(study, pop, 0.0).ravel()
    order = np.argsort(-np.where(np.isfinite(dist), dist, -1))
    order = order[np.isfinite(dist[order]) & (pred[order] >= 0)]
    fl = flow.tolist(); pr = pred.tolist()
    for n in order.tolist():
        fl[pr[n]] += fl[n]
    flow = np.array(fl).reshape(H, W)
    wflow = np.zeros(len(wg) + 1); mm = idx > 0
    np.maximum.at(wflow, idx[mm], flow[mm])
    wg["max_flow_people"] = wflow[1:]
    cand = wg[wg["kmh"] > 0].sort_values("max_flow_people", ascending=False).head(N_CAND)
    print(f"[flow] top candidate carries {cand.max_flow_people.max():,.0f} people | candidates {len(cand)} | {time.time()-t0:.0f}s")

    # ---- closures
    b = np.minimum(np.nan_to_num(d_base.reshape(H, W)[study], posinf=CAP), CAP)
    rows = []
    for k, (i, w) in enumerate(cand.iterrows()):
        v2 = vk.copy(); v2[idx == i + 1] = 0.0
        a = np.minimum(np.nan_to_num(run(v2).reshape(H, W)[study], posinf=CAP), CAP)
        dl = a - b
        rows.append(dict(osm_way_id=int(w.osm_id), highway=w.hw, ref=w.ref, name=w["name"], surface=w.surface,
                         length_km=round(w.km, 1), max_flow_people=round(w.max_flow_people),
                         person_hours_added=round(float((dl * P).sum() / 60)),
                         people_delayed_over_30min=round(P[dl > 30].sum()),
                         newly_beyond_120=round(P[(b <= 120) & (a > 120)].sum()),
                         newly_beyond_240=round(P[(b <= 240) & (a > 240)].sum()),
                         median_extra_min_delayed=round(wmedian(dl[dl > 0], P[dl > 0])) if (dl > 0).any() else 0))
        if (k + 1) % 10 == 0: print(f"[closures] {k+1}/{len(cand)}, {time.time()-t0:.0f}s", flush=True)
    res = pd.DataFrame(rows).sort_values("person_hours_added", ascending=False)
    res["rank"] = range(1, len(res) + 1); res.to_csv(f"{OUT}/road_link_criticality.csv", index=False)
    pd.set_option("display.width", 250)
    print(res.head(12).to_string(index=False)); print(f"[done] {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
