#!/usr/bin/env python3
"""
P2-4.1  Facility-loss stress test (walking baseline)
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

Questions
  A. Which single facility's loss hurts most? Each of the 107 service sites inside the
     study area is removed in turn, travel times are recomputed on the same graph, and the
     damage is measured on the people who lived closest to it.
  B. What if 13 facilities stop working at once (WHO's count of non-functional facilities
     after the earthquake; which ones is unknown)? 100 random draws of 13 sites, plus the
     13 most critical sites from A removed together as a worst-case reference.

Metrics (study-area population, WorldPop 2020, 100 m)
  pop_nearest          people whose nearest facility was this one (baseline)
  median_extra_min     population-weighted median extra walking time for those people
  newly_beyond_120     people pushed from <=120 min to >120 min
  person_hours_added   total extra walking time summed over all people (hours)

Usage: python P2_07_facility_loss_stress_test.py <data/raw> <data/processed> <out dir> [n_random]
"""
import sys, time, warnings, importlib.util
warnings.filterwarnings('ignore', category=RuntimeWarning)
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio import features
from scipy.sparse.csgraph import dijkstra

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
OUT = sys.argv[3] if len(sys.argv) > 3 else "data/processed"
N_RANDOM = int(sys.argv[4]) if len(sys.argv) > 4 else 100
N_LOST = 13
SEED = 42

spec = importlib.util.spec_from_file_location("tt", __file__.replace("P2_07_facility_loss_stress_test", "P2_03_walking_travel_time"))
tt = importlib.util.module_from_spec(spec); spec.loader.exec_module(tt)   # reuse the cost model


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
        pop = np.nan_to_num(r.read(1)).astype("float64")
    valid = (wc > 0) & ~np.isnan(dem); dem = np.where(valid, dem, 0.0)
    path, _ = tt.rasterise_paths(f"{RAW}/osm_roads_20231101_raw.json", dem.shape, tr, crs)
    g = tt.build_graph(dem, valid, (wc != tt.WATER_CLASS) | path, path)
    H, W = dem.shape
    pal = gpd.read_file(f"{PROC}/study_area_palikas.gpkg").to_crs(crs)
    study = features.rasterize(((x, 1) for x in pal.geometry), out_shape=(H, W), transform=tr,
                               fill=0, dtype="uint8").astype(bool) & valid
    P = pop[study]; total = P.sum()

    fac = gpd.read_file(f"{PROC}/facilities_base_v2.gpkg").to_crs(crs)
    fac = fac[fac["is_service_site"]].copy()
    rc = [rasterio.transform.rowcol(tr, p.x, p.y) for p in fac.geometry]
    fac["row"] = [a for a, b in rc]; fac["col"] = [b for a, b in rc]
    fac = fac[fac.row.between(0, H - 1) & fac.col.between(0, W - 1)]
    fac = fac[valid[fac.row.values, fac.col.values]].copy()
    fac["node"] = (fac.row.values * W + fac.col.values).astype(np.int64)
    inside = fac[study[fac.row.values, fac.col.values]].copy()   # facilities inside the 23 palikas
    print(f"[setup] graph ready in {time.time()-t0:.0f}s | sources {len(fac)} | removable (inside study area) {len(inside)} | study pop {total:,.0f}")

    def solve(nodes):
        d = dijkstra(g, directed=True, indices=np.unique(nodes).astype(np.int32), min_only=True)
        d = d.reshape(H, W); d[~valid] = np.nan
        return d

    base = solve(fac["node"].values)
    b = base[study]
    near_node = None
    # nearest facility per cell (baseline) via predecessor-free trick: recompute with sources labelled
    d_all, _, srcs = dijkstra(g, directed=True, indices=np.unique(fac["node"].values).astype(np.int32),
                              min_only=True, return_predecessors=True)
    srcs = srcs.reshape(H, W)[study]
    print(f"[baseline] study area: median {wmedian(b[np.isfinite(b)], P[np.isfinite(b)]):.0f} min | "
          f">120 min: {P[b > 120].sum():,.0f} people | solve time {time.time()-t0:.0f}s")

    rows = []
    for k, (idx, f) in enumerate(inside.iterrows()):
        keep = fac[fac["node"] != f["node"]]["node"].values if (fac["node"] == f["node"]).sum() == 1 else fac["node"].values
        a = solve(keep)[study]
        aff = srcs == f["node"]
        delta = a - b
        ok = np.isfinite(delta)
        pn = P[aff].sum()
        rows.append(dict(
            fac_id=int(f["fac_id"]), level=f["level"], hf_type=f["hf_type"], position_tier=f["position_tier"],
            district=f.get("adm2_name"), palika=f.get("adm3_name"),
            pop_nearest=round(pn),
            median_extra_min=round(wmedian(delta[aff & ok], P[aff & ok])) if pn > 0 and (aff & ok).any() else 0,
            newly_beyond_120=round(P[(b <= 120) & (a > 120)].sum()),
            person_hours_added=round(float((delta[ok] * P[ok]).sum() / 60)),
            node_shared=int((fac["node"] == f["node"]).sum() > 1)))
        if (k + 1) % 10 == 0: print(f"[single] {k+1}/{len(inside)} done, {time.time()-t0:.0f}s", flush=True)
    crit = pd.DataFrame(rows).sort_values("person_hours_added", ascending=False)
    crit["rank"] = range(1, len(crit) + 1)
    crit.to_csv(f"{OUT}/facility_criticality.csv", index=False)
    print(crit.head(10).to_string(index=False))

    # B. random and worst-case multi-loss
    rng = np.random.default_rng(SEED)
    res = []
    ids = inside["fac_id"].values

    def summary(a, label):
        ok = np.isfinite(a)
        return dict(run=label, median_min=round(wmedian(a[ok], P[ok])), pop_beyond_120=round(P[a > 120].sum()),
                    pct_within_60=round(P[a <= 60].sum() / total * 100, 1), pct_within_120=round(P[a <= 120].sum() / total * 100, 1))

    res.append(summary(b, "baseline"))
    for i in range(N_RANDOM):
        lost = rng.choice(ids, N_LOST, replace=False)
        keep = fac[~fac["fac_id"].isin(lost)]["node"].values
        res.append(summary(solve(keep)[study], f"random_{i+1}"))
        if (i + 1) % 25 == 0: print(f"[random] {i+1}/{N_RANDOM}, {time.time()-t0:.0f}s", flush=True)
    worst = crit.head(N_LOST)["fac_id"].values
    res.append(summary(solve(fac[~fac["fac_id"].isin(worst)]["node"].values)[study], "worst13_by_single_loss"))
    rs = pd.DataFrame(res); rs.to_csv(f"{OUT}/stress_test_13_lost.csv", index=False)
    rr = rs[rs.run.str.startswith("random")]
    print("\n[13 lost] random draws: pop beyond 120 min median %.0f (5th-95th pct %.0f - %.0f) | median walk %.0f min (range %d-%d)" % (
          rr.pop_beyond_120.median(), rr.pop_beyond_120.quantile(.05), rr.pop_beyond_120.quantile(.95),
          rr.median_min.median(), rr.median_min.min(), rr.median_min.max()))
    print(rs[rs.run.isin(["baseline", "worst13_by_single_loss"])].to_string(index=False))
    print(f"[done] {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
