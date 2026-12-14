#!/usr/bin/env python3
"""
P2-2.4  Base facility layer v1 (study-area facilities)
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

Builds data/processed/facilities_base_v1.gpkg from
  * WHO 2015 facility points (HDX, "Health Infrastructure Nepal 3 word Addresses") inside the 23 palikas
  * position screening with Google Open Buildings (scripts/gee/P2_02_building_check.js ->
    data/processed/who_building_check.csv): tier A >=10 buildings within 300 m; B 5-9;
    C <5 but >=50 within 1 km; D <5 and <50 within 1 km
  * three district hospitals whose positions were verified on Google Maps satellite imagery
    (OSM positions); the WHO 'Hospital' points inside the study area are replaced by these.

Usage: python P2_02b_build_facilities_v1.py <data/raw> <data/processed> <out dir>
"""
import sys
import pandas as pd, geopandas as gpd
from shapely.geometry import Point

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
OUT = sys.argv[3] if len(sys.argv) > 3 else "data/processed"
CRS = 32644
LEVEL = {"Hospital": "hospital", "Primary Health Center": "phc", "Health Post": "health_post",
         "Sub Health Post": "sub_health_post", "Sub Center": "sub_center"}
NON_SERVICE = ["Supply Center", "District Cold Room", "DPHO"]
# verified on Google Maps satellite imagery (lon, lat), palika, district
HOSPITALS = [
    ("Jajarkot District Hospital (Bheri Malika)", 82.21247, 28.69542, "NPL.006.004.002", "Bheri Malika", "Jajarkot", "Khalanga (Jajarkot)"),
    ("Salyan District Hospital (Sharada)", 82.17236, 28.37224, "NPL.006.002.003", "Sharada", "Salyan", "Khalanga (Salyan)"),
    ("Rukum District Hospital (Musikot)", 82.45257, 28.64164, "NPL.006.001.003", "Musikot", "Rukum West", "Musikot Khalanga"),
]


def main():
    pal = gpd.read_file(f"{PROC}/study_area_palikas.gpkg").to_crs(CRS)
    who = gpd.read_file(f"{RAW}/nepal-health-facilities-what3words.geojson").to_crs(CRS)
    j = gpd.sjoin(who, pal[["adm3_pcode", "adm3_name", "adm2_name", "geometry"]], how="inner", predicate="within")
    j = j.drop(columns="index_right"); j["in_study_area"] = "True"
    # The building-check export carries its own row ids, so rows are aligned by order
    # (WHO file order, Hospital rows excluded) and every alignment is asserted.
    chk = pd.read_csv(f"{PROC}/who_building_check.csv")
    chk = chk[chk["hf_type"] != "Hospital"].reset_index(drop=True)
    j = j[j["hf_type"] != "Hospital"].reset_index(drop=True)
    assert len(chk) == len(j), (len(chk), len(j))
    assert (chk["hf_type"].values == j["hf_type"].values).all()
    assert (chk["palika"].values == j["adm3_name"].values).all()
    assert (chk["vdc"].values == j["vdc_name1"].values).all()
    for c in ["b300", "b1000", "position_tier"]:
        j[c] = chk[c].values
    base = gpd.GeoDataFrame(j, geometry="geometry", crs=CRS)
    base["facility_source"] = "WHO_2015"
    base["is_service_site"] = ~base["hf_type"].isin(NON_SERVICE)
    base["level"] = base["hf_type"].map(LEVEL).fillna("admin")
    base = base[base["hf_type"] != "Hospital"].copy()                 # WHO hospital points rejected
    hosp = gpd.GeoDataFrame(
        {"hf_type": "Hospital", "vdc_name1": [h[6] for h in HOSPITALS], "adm3_pcode": [h[3] for h in HOSPITALS],
         "adm3_name": [h[4] for h in HOSPITALS], "adm2_name": [h[5] for h in HOSPITALS],
         "b300": [92, 20, 194], "b1000": [514, 257, 703], "position_tier": "verified", "facility_source": "OSM_2023_verified_GoogleMaps",
         "is_service_site": True, "level": "district_hospital"},
        geometry=[Point(h[1], h[2]) for h in HOSPITALS], crs=4326).to_crs(CRS)
    final = gpd.GeoDataFrame(pd.concat([base, hosp], ignore_index=True), geometry="geometry", crs=CRS)
    final["fac_id"] = range(1, len(final) + 1)
    final.to_file(f"{OUT}/facilities_base_v1.gpkg", driver="GPKG")
    print(f"points {len(final)} | service sites {int(final.is_service_site.sum())}")
    print(final[final.is_service_site].groupby(["adm2_name", "position_tier"]).size().unstack(fill_value=0))


if __name__ == "__main__":
    main()
