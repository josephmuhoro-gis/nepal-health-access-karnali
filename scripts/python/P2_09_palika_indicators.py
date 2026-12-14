#!/usr/bin/env python3
"""
P2-5.1  Palika-level indicators for the priority index
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

One row per palika (23). Indicators
  fac_pct_beyond_120      % of residents more than 120 min (walking, terrain-aware) from the nearest service site
  fac_n_beyond_120        people more than 120 min from the nearest service site
  vuln_n_beyond_120       women 15-49 plus children under 5 among them
  fac_pct_beyond_120_map  same share using the Malaria Atlas Project walking surface (robustness check)
  hosp_pct_beyond_120     % of residents more than 120 min (walking + vehicle) from a district/referral hospital
  hosp_median_min         population-weighted median minutes to a hospital
  loss13_extra_min        expected extra walking minutes per resident to the nearest service site if 13 random
                          facilities inside the study area fail (mean of 100 draws, seed 42)
  loss13_increase_pp      expected rise in fac_pct_beyond_120 (percentage points), same draws
  road_ph_per_1000        mean extra person-hours to a hospital per 1,000 residents when one of the 40 most
                          used road links is closed (mean over the 40 closures)

Usage: python P2_09_palika_indicators.py <data/raw> <data/processed> <out dir>
"""
import sys, json, time, warnings, importlib.util
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio import features
from shapely.geometry import LineString
from scipy.sparse.csgraph import dijkstra
warnings.filterwarnings("ignore", category=RuntimeWarning)

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
OUT = sys.argv[3] if len(sys.argv) > 3 else "data/processed"
HERE = __file__.rsplit("/", 1)[0] if "/" in __file__ else "."
N_RANDOM, N_LOST, SEED, CAP = 100, 13, 42, 1440.0


def load(name):
    spec = importlib.util.spec_from_file_location(name, f"{HERE}/{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


tt = load("P2_03_walking_travel_time"); rd = load("P2_08_road_closure_stress_test")


def wmedian(x, w):
    o = np.argsort(x); c = np.cumsum(w[o]) / w.sum()
    return float(x[o][np.searchsorted(c, 0.5)])


def main():
    t0 = time.time()
    with rasterio.open(f"{RAW}/dem_glo30_100m.tif") as r:
        dem = r.read(1).astype("float64"); tr = r.transform; crs = r.crs
    with rasterio.open(f"{RAW}/worldcover_2021_100m.tif") as r:
        wc = r.read(1)
    with rasterio.open(f"{RAW}/worldpop_2020_age_sex_100m_v2.tif") as r:
        bands = {n: np.nan_to_num(r.read(i)).astype("float64") for i, n in enumerate(r.descriptions, 1)}
    pop = bands["pop_total"]; vul = bands["women_15_49"] + bands["children_u5"]
    valid = (wc > 0) & ~np.isnan(dem); dem = np.where(valid, dem, 0.0); H, W = dem.shape
    path, _ = tt.rasterise_paths(f"{RAW}/osm_roads_20231101_raw.json", dem.shape, tr, crs)
    passable = (wc != tt.WATER_CLASS) | path

    pal = gpd.read_file(f"{PROC}/study_area_palikas.gpkg").to_crs(crs).reset_index(drop=True)
    pid = features.rasterize(((g, i + 1) for i, g in enumerate(pal.geometry)), out_shape=(H, W), transform=tr,
                             fill=0, dtype="int32")
    pid[~valid] = 0; study = pid > 0
    ids = pid[study]; P = pop[study]; V = vul[study]; n = len(pal)

    def per_palika(x):          # sum of x by palika (x aligned with study cells)
        return np.bincount(ids - 1, weights=x, minlength=n)

    popsum = per_palika(P)
    out = pd.DataFrame(dict(adm3_pcode=pal["adm3_pcode"], palika=pal["adm3_name"], district=pal["adm2_name"],
                            pop_total=popsum.round(), women_15_49=per_palika(bands["women_15_49"][study]).round(),
                            children_u5=per_palika(bands["children_u5"][study]).round()))

    # ---------------- facilities (walking)
    fac = gpd.read_file(f"{PROC}/facilities_base_v2.gpkg").to_crs(crs)
    fac = fac[fac["is_service_site"]].copy()
    rc = [rasterio.transform.rowcol(tr, p.x, p.y) for p in fac.geometry]
    fac["row"] = [a for a, b in rc]; fac["col"] = [b for a, b in rc]
    fac = fac[fac.row.between(0, H - 1) & fac.col.between(0, W - 1)]
    fac = fac[valid[fac.row.values, fac.col.values]].copy()
    fac["node"] = (fac.row.values * W + fac.col.values).astype(np.int64)
    inside = fac[study[fac.row.values, fac.col.values]]
    g_walk = tt.build_graph(dem, valid, passable, path)

    def walk_times(nodes):
        d = dijkstra(g_walk, directed=True, indices=np.unique(nodes).astype(np.int32), min_only=True)
        return np.minimum(np.nan_to_num(d.reshape(H, W)[study], posinf=CAP), CAP)

    b = walk_times(fac["node"].values)
    out["fac_n_beyond_120"] = per_palika(P * (b > 120)).round()
    out["fac_pct_beyond_120"] = (per_palika(P * (b > 120)) / popsum * 100).round(1)
    out["vuln_n_beyond_120"] = per_palika(V * (b > 120)).round()
    base_share = per_palika(P * (b > 120)) / popsum * 100
    mp = pd.read_csv(f"{PROC}/access_map_crosscheck_by_palika.csv")[["adm3_pcode", "MAP_pct_within_120"]]
    out = out.merge(mp, on="adm3_pcode", how="left")
    out["fac_pct_beyond_120_map"] = (100 - out.pop("MAP_pct_within_120")).round(1)
    print(f"[walk baseline] {time.time()-t0:.0f}s")

    rng = np.random.default_rng(SEED); inc = np.zeros((N_RANDOM, n)); ext = np.zeros((N_RANDOM, n))
    for k in range(N_RANDOM):
        lost = rng.choice(inside["fac_id"].values, N_LOST, replace=False)
        a = walk_times(fac[~fac["fac_id"].isin(lost)]["node"].values)
        inc[k] = per_palika(P * (a > 120)) / popsum * 100 - base_share
        ext[k] = per_palika(P * (a - b)) / popsum
    out["loss13_increase_pp"] = inc.mean(axis=0).round(2)
    out["loss13_extra_min"] = ext.mean(axis=0).round(1)
    print(f"[13 lost x{N_RANDOM}] {time.time()-t0:.0f}s")

    # ---------------- hospitals (walking + vehicle) and road closures; road raster as in P2_08
    els = json.load(open(f"{RAW}/osm_roads_20231101_raw.json"))["elements"]
    ways = []
    for e in els:
        hw = e["tags"].get("highway", "").replace("_link", "")
        if hw in rd.VEH_KMH and len(e.get("geometry", [])) > 1:
            v = rd.VEH_KMH[hw] * (0.7 if e["tags"].get("surface") in rd.UNPAVED else 1.0)
            ways.append(dict(osm_id=e["id"], kmh=v, geometry=LineString([(p["lon"], p["lat"]) for p in e["geometry"]])))
    wg = gpd.GeoDataFrame(ways, crs=4326).to_crs(crs).sort_values(["kmh", "osm_id"]).reset_index(drop=True)
    idx = features.rasterize(((g, i + 1) for i, g in enumerate(wg.geometry)), out_shape=(H, W), transform=tr,
                             fill=0, all_touched=True, dtype="int32")
    vk = np.zeros((H, W)); m = idx > 0; vk[m] = wg["kmh"].values[idx[m] - 1]
    hosp = fac_all = gpd.read_file(f"{PROC}/facilities_base_v2.gpkg").to_crs(crs)
    hosp = hosp[hosp["level"].isin(["district_hospital", "referral_hospital"])]
    rc = [rasterio.transform.rowcol(tr, p.x, p.y) for p in hosp.geometry]
    src = np.unique(np.array([a * W + c for a, c in rc if 0 <= a < H and 0 <= c < W and valid[a, c]], dtype=np.int32))

    def hosp_times(vkmh):
        g = rd.build_graph(dem, valid, passable, path, vkmh)
        d = dijkstra(g, directed=True, indices=src, min_only=True)
        return np.minimum(np.nan_to_num(d.reshape(H, W)[study], posinf=CAP), CAP)

    hb = hosp_times(vk)
    out["hosp_pct_beyond_120"] = (per_palika(P * (hb > 120)) / popsum * 100).round(1)
    out["hosp_median_min"] = [round(wmedian(hb[ids == i + 1], P[ids == i + 1])) for i in range(n)]
    print(f"[hospital baseline] {time.time()-t0:.0f}s")
    cand = pd.read_csv(f"{PROC}/road_link_criticality.csv")["osm_way_id"].tolist()
    ph = np.zeros((len(cand), n))
    for k, wid in enumerate(cand):
        wi = wg.index[wg["osm_id"] == wid]
        if len(wi) == 0: continue
        v2 = vk.copy(); v2[idx == wi[0] + 1] = 0.0
        a = hosp_times(v2)
        ph[k] = per_palika(P * (a - hb)) / 60
    out["road_ph_per_1000"] = (ph.mean(axis=0) / popsum * 1000).round(2)
    out["road_ph_max_closure_per_1000"] = (ph.max(axis=0) / popsum * 1000).round(2)
    print(f"[road closures x{len(cand)}] {time.time()-t0:.0f}s")

    out.to_csv(f"{OUT}/palika_indicators.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(out.drop(columns=["adm3_pcode", "women_15_49", "children_u5"]).to_string(index=False))


if __name__ == "__main__":
    main()
