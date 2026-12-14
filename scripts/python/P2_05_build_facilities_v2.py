#!/usr/bin/env python3
"""
P2-3.4  Facility layer v2: add facilities just outside the study area
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

Why: people living near the edge of the three districts may be closest to a
facility on the other side of the boundary. Leaving those out overestimates
walking times near the edge (edge effect).

Adds to facilities_base_v1.gpkg:
  1. WHO 2015 service points inside a 25 km ring around the study area
     (supply centres, cold rooms, DPHO offices and WHO 'Hospital' points excluded;
     positions not screened -> position_tier = 'ring_unscreened')
  2. Eight referral hospitals in or near the ring, with positions checked
     against Google Maps (OSM position vs Google Maps position, metres apart)

Usage: python P2_05_build_facilities_v2.py <data/raw> <data/processed>
"""
import sys
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
RING_M = 25000

# name, district/area, OSM (lon, lat) or None, Google Maps (lon, lat)
HOSPITALS = [
    ("Karnali Provincial Hospital, Surkhet", "Surkhet",   None,                 (81.6002426, 28.6041469)),
    ("Nepalgunj Medical College, Kohalpur",  "Banke",     (81.6775, 28.1989),   (81.6778097, 28.1983955)),
    ("Dailekh District Hospital",            "Dailekh",   (81.7103, 28.8272),   (81.7099734, 28.8270527)),
    ("Rapti Academy of Health Sciences",     "Dang",      (82.4912, 28.0369),   (82.4916504, 28.0372729)),
    ("Rapti Provincial Hospital, Bijauri",   "Dang",      (82.2976, 28.1359),   (82.2974222, 28.1358954)),
    ("Rolpa District Hospital",              "Rolpa",     (82.6156, 28.3224),   (82.6162649, 28.3220856)),
    ("Dolpa District Hospital",              "Dolpa",     (82.8907, 28.9575),   (82.8903849, 28.9578935)),
    ("Karnali Academy of Health Sciences",   "Jumla",     (82.1830, 29.2829),   (82.1828379, 29.2835135)),
]
LEVEL = {"Primary Health Center": "phc", "Health Post": "health_post",
         "Sub Health Post": "sub_health_post", "Sub Center": "sub_center"}
ADMIN = {"Supply Center", "District Cold Room", "DPHO", "Hospital"}


def main():
    base = gpd.read_file(f"{PROC}/facilities_base_v1.gpkg")
    pal = gpd.read_file(f"{PROC}/study_area_palikas.gpkg").to_crs(32644)
    study = pal.union_all()
    ring = study.buffer(RING_M).difference(study)

    who = gpd.read_file(f"{RAW}/nepal-health-facilities-what3words.geojson").to_crs(32644)
    w = who[who.within(ring) & ~who["hf_type"].isin(ADMIN)].copy()
    w["facility_source"] = "WHO_2015_ring"
    w["is_service_site"] = True
    w["level"] = w["hf_type"].map(LEVEL).fillna("other_service")
    w["position_tier"] = "ring_unscreened"
    w["in_study_area"] = False

    rows = []
    for name, area, osm, ggl in HOSPITALS:
        g = gpd.GeoSeries([Point(ggl)], crs=4326).to_crs(32644).iloc[0]
        d = None
        if osm:
            o = gpd.GeoSeries([Point(osm)], crs=4326).to_crs(32644).iloc[0]
            d = round(o.distance(g))
        rows.append(dict(hospital=name, area=area, osm_lon=osm[0] if osm else None, osm_lat=osm[1] if osm else None,
                         google_lon=ggl[0], google_lat=ggl[1], osm_vs_google_m=d,
                         km_from_study_area=round(g.distance(study) / 1000, 1)))
    hv = pd.DataFrame(rows)
    hv.to_csv(f"{PROC}/ring_referral_hospitals_verification.csv", index=False)
    print(hv.to_string(index=False))

    h = gpd.GeoDataFrame({"hf_type": "Hospital", "dist_name": hv["area"], "facility_source": "Google_Maps_verified",
                          "is_service_site": True, "level": "referral_hospital", "position_tier": "verified",
                          "in_study_area": False}, geometry=[Point(x, y) for x, y in zip(hv.google_lon, hv.google_lat)],
                         crs=4326).to_crs(32644)
    h["facility_name"] = hv["hospital"].values

    keep = ["hf_type", "dist_name", "vdc_name1", "facility_source", "is_service_site", "level", "position_tier",
            "in_study_area", "geometry"]
    add = pd.concat([w.reindex(columns=keep), h.reindex(columns=keep + ["facility_name"])], ignore_index=True)
    add = gpd.GeoDataFrame(add, geometry="geometry", crs=32644)
    out = pd.concat([base, add], ignore_index=True)
    out["fac_id"] = range(1, len(out) + 1)
    out = gpd.GeoDataFrame(out, geometry="geometry", crs=32644)
    out.to_file(f"{PROC}/facilities_base_v2.gpkg", driver="GPKG")
    print("\nring WHO service points added:", len(w), "| referral hospitals added:", len(h))
    print("total points:", len(out), "| service sites:", int(out["is_service_site"].sum()))


if __name__ == "__main__":
    main()
