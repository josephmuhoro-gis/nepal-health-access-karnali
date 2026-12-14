#!/usr/bin/env python3
"""
P2-3.5  Cross-check of the walking-time model against the Malaria Atlas Project (MAP)
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

Compares my terrain-aware walking-time model (Tobler + OSM paths, 100 m) with the
MAP 2019 v5.1 walking-only friction surface (Weiss et al. 2020, Nature Medicine,
~1 km), both measured to the same 335 service sites (facilities_base_v2).

Inputs : data/raw/map_walk_min_to_facilities.tif   (from scripts/gee/P2_06_map_crosscheck.js)
         data/processed/travel_time_walk_min_baseline.tif
         data/raw/worldpop_2020_age_sex_100m_v2.tif, data/raw/slope_100m.tif,
         data/raw/osm_roads_20231101_raw.json, data/processed/study_area_palikas.gpkg
Outputs: data/processed/access_map_crosscheck_by_palika.csv + printed summary

Usage: python P2_06_map_crosscheck_compare.py <data/raw> <data/processed> <out dir>
"""
import sys, json
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio import features
from rasterio.warp import reproject, Resampling
from scipy.stats import spearmanr
from shapely.geometry import LineString

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
OUT = sys.argv[3] if len(sys.argv) > 3 else "data/processed"


def wmed(x, w):
    o = np.argsort(x); c = np.cumsum(w[o]) / w.sum()
    return float(x[o][np.searchsorted(c, 0.5)])


def main():
    mp = rasterio.open(f"{RAW}/map_walk_min_to_facilities.tif"); M = mp.read(1).astype("float64")
    mine = rasterio.open(f"{PROC}/travel_time_walk_min_baseline.tif"); T = mine.read(1).astype("float64")
    pr = rasterio.open(f"{RAW}/worldpop_2020_age_sex_100m_v2.tif"); pop = np.nan_to_num(pr.read(1)).astype("float64")
    slope = rasterio.open(f"{RAW}/slope_100m.tif").read(1).astype("float64")
    els = json.load(open(f"{RAW}/osm_roads_20231101_raw.json"))["elements"]
    g = gpd.GeoSeries([LineString([(p["lon"], p["lat"]) for p in e["geometry"]])
                       for e in els if len(e.get("geometry", [])) > 1], crs=4326).to_crs(mine.crs)
    path = features.rasterize(((x, 1) for x in g), out_shape=T.shape, transform=mine.transform,
                              fill=0, all_touched=True, dtype="uint8").astype("float64")

    def to_map(src, how):
        dst = np.full(M.shape, np.nan)
        reproject(src, dst, src_transform=mine.transform, src_crs=mine.crs, dst_transform=mp.transform,
                  dst_crs=mp.crs, resampling=how, src_nodata=np.nan, dst_nodata=np.nan)
        return dst

    Tmed = to_map(T, Resampling.med)                     # my model, median of 100 m cells per MAP cell
    POP = np.nan_to_num(to_map(pop, Resampling.sum))
    SL = to_map(slope, Resampling.average); PS = to_map(path, Resampling.average)
    pal = gpd.read_file(f"{PROC}/study_area_palikas.gpkg").to_crs(4326).reset_index(drop=True)
    pid = features.rasterize(((x, i + 1) for i, x in enumerate(pal.geometry)), out_shape=M.shape,
                             transform=mp.transform, fill=0, dtype="int32")
    ok = (pid > 0) & np.isfinite(Tmed) & np.isfinite(M) & (M > 0)
    r = Tmed[ok] / M[ok]
    print(f"[cells] MAP cells in study area: {ok.sum()} | people in them: {POP[ok].sum():.0f}")
    print(f"[cells] Spearman {spearmanr(Tmed[ok], M[ok])[0]:.3f} | median ratio mine/MAP {np.median(r):.2f} (IQR {np.percentile(r,25):.2f}-{np.percentile(r,75):.2f})")
    w = POP[ok]
    print(f"[pop-weighted] median MAP {wmed(M[ok], w):.0f} min | mine {wmed(Tmed[ok], w):.0f} min")
    v = SL[ok]; q = np.nanpercentile(v, [33.3, 66.7]); lab = np.digitize(v, q)
    for i, n in enumerate(["gentler third", "middle third", "steepest third"]):
        s = lab == i; print(f"[slope] {n}: median ratio {np.median(r[s]):.2f}")
    ps = PS[ok]
    for lo, hi, n in [(0, 1e-4, "no mapped path"), (1e-4, 0.05, "path share <5%"), (0.05, 0.12, "5-12%"), (0.12, 1.01, ">12%")]:
        s = (ps >= lo) & (ps < hi)
        if s.sum(): print(f"[paths] {n}: n={s.sum()}, median ratio {np.median(r[s]):.2f}")

    rows = []
    for i, p in pal.iterrows():
        s = (pid == i + 1) & np.isfinite(M); t = M[s]; ww = POP[s]
        d = dict(adm3_pcode=p.adm3_pcode, palika=p.adm3_name, district=p.adm2_name,
                 pop_total_pop=round(ww.sum()), MAP_median_min=round(wmed(t, ww)))
        for th in (30, 60, 120, 240): d[f"MAP_pct_within_{th}"] = round(ww[t <= th].sum() / ww.sum() * 100, 1)
        rows.append(d)
    df = pd.DataFrame(rows)
    mod = pd.read_csv(f"{PROC}/access_baseline_by_palika.csv")[["adm3_pcode", "pop_total_median_min",
          "pop_total_pct_within_60", "pop_total_pct_within_120"]].rename(columns={
          "pop_total_median_min": "model_median_min", "pop_total_pct_within_60": "model_pct_within_60",
          "pop_total_pct_within_120": "model_pct_within_120"})
    df = df.merge(mod, on="adm3_pcode"); df.to_csv(f"{OUT}/access_map_crosscheck_by_palika.csv", index=False)
    print(f"[palikas] Spearman rank correlation of median time: {spearmanr(df.MAP_median_min, df.model_median_min)[0]:.3f}")
    s = (pid > 0) & np.isfinite(M); t = M[s]; ww = POP[s]
    print("[MAP, 3 districts] median %.0f min | within 30/60/120/240: %s | beyond 120: %.0f" % (
          wmed(t, ww), [round(float(ww[t <= x].sum() / ww.sum() * 100), 1) for x in (30, 60, 120, 240)], ww[t > 120].sum()))


if __name__ == "__main__":
    main()
