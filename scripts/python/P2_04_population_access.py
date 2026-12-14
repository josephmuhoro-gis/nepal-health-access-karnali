#!/usr/bin/env python3
"""
P2-3.3  Population access to health facilities: summaries by palika and district
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

Inputs : travel_time_walk_min_baseline.tif   (minutes, 100 m, EPSG:32644)
         worldpop_2020_age_sex_100m_v2.tif   (people per cell; bands pop_total,
                                              women_15_49, children_u5)
         study_area_palikas.gpkg             (23 palikas, OCHA COD-AB)
Output : access_baseline_by_palika.csv, access_baseline_by_district.csv

Each person is assigned the travel time of the 100 m cell they live in.
Medians are population-weighted. Thresholds follow common practice in
health-access studies (30 / 60 / 120 / 240 minutes of walking).
"""
import sys
import numpy as np
import pandas as pd
import rasterio
import geopandas as gpd
from rasterio import features

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
OUT = sys.argv[3] if len(sys.argv) > 3 else "data/processed"
SCEN = sys.argv[4] if len(sys.argv) > 4 else "baseline"
THRESH = (30, 60, 120, 240)


def wmedian(t, w):
    o = np.argsort(t); t, w = t[o], w[o]
    c = np.cumsum(w) / w.sum()
    return float(t[np.searchsorted(c, 0.5)])


def summarise(mask, tt, pops):
    rows = {}
    for name, p in pops.items():
        sel = mask & np.isfinite(tt)
        t, w = tt[sel], p[sel]
        tot = w.sum()
        rows[f"{name}_pop"] = round(float(tot))
        rows[f"{name}_median_min"] = round(wmedian(t, w)) if tot > 0 else np.nan
        for th in THRESH:
            rows[f"{name}_pct_within_{th}"] = round(float(w[t <= th].sum() / tot * 100), 1) if tot > 0 else np.nan
        rows[f"{name}_n_beyond_120"] = round(float(w[t > 120].sum()))
    return rows


def main():
    with rasterio.open(f"{PROC}/travel_time_walk_min_{SCEN}.tif") as r:
        tt = r.read(1); tr = r.transform; shape = r.shape
    with rasterio.open(f"{RAW}/worldpop_2020_age_sex_100m_v2.tif") as r:
        pops = {n: np.nan_to_num(r.read(i)) for i, n in enumerate(r.descriptions, 1)}
    pal = gpd.read_file(f"{PROC}/study_area_palikas.gpkg").to_crs(32644).reset_index(drop=True)
    pid = features.rasterize(((g, i + 1) for i, g in enumerate(pal.geometry)),
                             out_shape=shape, transform=tr, fill=0, dtype="int32")
    out = []
    for i, row in pal.iterrows():
        d = {"adm3_pcode": row["adm3_pcode"], "palika": row["adm3_name"], "district": row["adm2_name"]}
        d.update(summarise(pid == i + 1, tt, pops)); out.append(d)
    pt = pd.DataFrame(out)
    pt.to_csv(f"{OUT}/access_{SCEN}_by_palika.csv", index=False)
    dist = []
    for dname in pal["adm2_name"].unique():
        d = {"district": dname}
        d.update(summarise(np.isin(pid, [i + 1 for i in pal.index[pal["adm2_name"] == dname]]), tt, pops)); dist.append(d)
    d = {"district": "ALL 3 DISTRICTS"}; d.update(summarise(pid > 0, tt, pops)); dist.append(d)
    dt = pd.DataFrame(dist); dt.to_csv(f"{OUT}/access_{SCEN}_by_district.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    cols = ["district", "pop_total_pop", "pop_total_median_min"] + [f"pop_total_pct_within_{t}" for t in THRESH] + ["pop_total_n_beyond_120"]
    print(dt[cols].to_string(index=False))
    print()
    print(pt.sort_values("pop_total_median_min", ascending=False)[["palika", "district", "pop_total_pop", "pop_total_median_min",
          "pop_total_pct_within_60", "pop_total_pct_within_120", "pop_total_n_beyond_120"]].to_string(index=False))


if __name__ == "__main__":
    main()
