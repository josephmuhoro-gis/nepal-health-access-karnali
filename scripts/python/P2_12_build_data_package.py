#!/usr/bin/env python3
"""
P2-12  Data package: HXL-tagged tables + data dictionary
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

Reads the analysis outputs in data/processed and writes data/package/:
  palika_priority_index.csv      one row per palika (23)
  palika_access_indicators.csv   one row per palika (23)
  facility_criticality.csv       one row per removable service site (107)
  road_link_criticality.csv      one row per candidate road/trail link (40)
  facilities_v2.csv              all 347 facility points with coordinates
  validation_mck_palikas.csv     the three palikas that received WHO camp kits
  data_dictionary.csv            column, HXL tag, description, unit, file
Each CSV has the column names in row 1 and HXL hashtags in row 2 (HXL standard).

Usage: python P2_12_build_data_package.py <data/processed> <data/package>
"""
import sys, os
import pandas as pd, geopandas as gpd

PROC = sys.argv[1] if len(sys.argv) > 1 else "data/processed"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/package"
os.makedirs(OUT, exist_ok=True)

# (column, hxl tag, description, unit)
SPEC = {
 "palika_priority_index.csv": ("priority_index_by_palika.csv", [
  ("adm3_pcode", "#adm3+code", "OCHA COD-AB municipality (palika) code", "text"),
  ("palika", "#adm3+name", "Municipality name", "text"),
  ("district", "#adm2+name", "District name", "text"),
  ("pop_total", "#population+total", "Population 2020 on the 100 m grid (WorldPop age-sex, density-conserving aggregation)", "people"),
  ("C1_access_deficit_score", "#indicator+score+access_deficit", "Criterion 1 score (0-100): share of population more than 120 min walk from a service site", "score"),
  ("C2_hospital_access_score", "#indicator+score+hospital_access", "Criterion 2 score (0-100): median walking-plus-vehicle minutes to a district or referral hospital", "score"),
  ("C3_vulnerable_people_score", "#indicator+score+vulnerable", "Criterion 3 score (0-100): number of women 15-49 and children under 5 more than 120 min from a service site", "score"),
  ("C4_facility_fragility_score", "#indicator+score+fragility", "Criterion 4 score (0-100): expected extra walking minutes per resident if 13 random facilities fail (100 draws)", "score"),
  ("C5_road_dependence_score", "#indicator+score+road_dependence", "Criterion 5 score (0-100): mean extra person-hours per 1,000 residents when one of the 40 most used road links closes", "score"),
  ("priority_score", "#indicator+score+priority", "Weighted priority score (weights 25/25/20/15/15)", "score 0-100"),
  ("rank", "#indicator+rank+priority", "Rank by priority score (1 = highest priority)", "rank"),
  ("rank_median_random_w", "#indicator+rank+median", "Median rank over 10,000 random-weight draws (Dirichlet); tier 1 = median rank 1-6, tier 2 = 7-12, tier 3 = 13-23", "rank"),
  ("rank_p5", "#indicator+rank+p5", "5th percentile rank over random-weight draws", "rank"),
  ("rank_p95", "#indicator+rank+p95", "95th percentile rank over random-weight draws", "rank"),
  ("pct_draws_top5", "#indicator+pct+top5", "Share of random-weight draws in which the palika is in the top 5", "percent"),
  ("tier", "#status+priority_tier", "Priority tier (1 highest)", "text")]),
 "palika_access_indicators.csv": ("palika_indicators.csv", [
  ("adm3_pcode", "#adm3+code", "OCHA COD-AB municipality (palika) code", "text"),
  ("palika", "#adm3+name", "Municipality name", "text"),
  ("district", "#adm2+name", "District name", "text"),
  ("pop_total", "#population+total", "Population 2020", "people"),
  ("women_15_49", "#population+f+age_15_49", "Women aged 15-49", "people"),
  ("children_u5", "#population+children+age_0_4", "Children under 5", "people"),
  ("fac_n_beyond_120", "#affected+inneed+access", "People more than 120 min walk from the nearest service site (baseline)", "people"),
  ("fac_pct_beyond_120", "#indicator+pct+beyond_120", "Same, as share of palika population", "percent"),
  ("vuln_n_beyond_120", "#affected+inneed+vulnerable", "Women 15-49 and under-5 children beyond 120 min", "people"),
  ("fac_pct_beyond_120_map", "#indicator+pct+beyond_120+map", "Same share using the Malaria Atlas Project friction surface (fast bound)", "percent"),
  ("loss13_increase_pp", "#indicator+pp+loss13", "Increase in share beyond 120 min if 13 random facilities are lost (median of 100 draws)", "percentage points"),
  ("loss13_extra_min", "#indicator+min+loss13", "Expected extra walking minutes per resident if 13 random facilities are lost (100 draws)", "minutes"),
  ("hosp_pct_beyond_120", "#indicator+pct+hospital_beyond_120", "Share more than 120 min from a district hospital (walk plus vehicle)", "percent"),
  ("hosp_median_min", "#indicator+min+hospital", "Median minutes to a district hospital (walk plus vehicle)", "minutes"),
  ("road_ph_per_1000", "#indicator+ph+road", "Mean person-hours added per 1,000 residents when one of the 40 candidate links closes", "person-hours"),
  ("road_ph_max_closure_per_1000", "#indicator+ph+road_max", "Largest single-link effect (most damaging closure), person-hours per 1,000 residents", "person-hours")]),
 "facility_criticality.csv": ("facility_criticality.csv", [
  ("fac_id", "#meta+id", "Facility id in facilities_v2.csv", "integer"),
  ("level", "#org+type+level", "Facility level", "text"),
  ("hf_type", "#org+type", "Facility type as in the source", "text"),
  ("position_tier", "#meta+position_tier", "Position reliability tier A-D (Open Buildings check); verified = checked on satellite imagery", "text"),
  ("district", "#adm2+name", "District name", "text"),
  ("palika", "#adm3+name", "Municipality name", "text"),
  ("pop_nearest", "#population+nearest", "People for whom this facility is nearest", "people"),
  ("median_extra_min", "#indicator+min+extra", "Median extra minutes for those people if the facility is lost", "minutes"),
  ("newly_beyond_120", "#affected+inneed+newly_beyond_120", "People pushed beyond 120 min by its loss", "people"),
  ("person_hours_added", "#indicator+ph+added", "Total person-hours added by its loss", "person-hours"),
  ("node_shared", "#meta+node_shared", "1 if the facility shares a grid cell with another", "0/1"),
  ("rank", "#indicator+rank+criticality", "Rank by person-hours added (1 = most critical)", "rank")]),
 "road_link_criticality.csv": ("road_link_criticality.csv", [
  ("osm_way_id", "#meta+id+osm", "OpenStreetMap way id (snapshot 1 Nov 2023)", "integer"),
  ("highway", "#meta+highway", "OSM highway class", "text"),
  ("ref", "#meta+ref", "Road reference (for example NH27)", "text"),
  ("name", "#loc+name", "Road name where mapped", "text"),
  ("surface", "#meta+surface", "OSM surface tag where mapped", "text"),
  ("length_km", "#meta+length_km", "Link length", "km"),
  ("max_flow_people", "#indicator+people+flow", "People whose fastest route to a hospital uses the link", "people"),
  ("person_hours_added", "#indicator+ph+added", "Person-hours added by closing the link", "person-hours"),
  ("people_delayed_over_30min", "#affected+delayed_30", "People delayed more than 30 min", "people"),
  ("newly_beyond_120", "#affected+inneed+newly_beyond_120", "People pushed beyond 120 min to a hospital", "people"),
  ("newly_beyond_240", "#affected+inneed+newly_beyond_240", "People pushed beyond 240 min to a hospital", "people"),
  ("median_extra_min_delayed", "#indicator+min+extra", "Median extra minutes among delayed people", "minutes"),
  ("rank", "#indicator+rank+criticality", "Rank by person-hours added", "rank"),
  ("share_inside_study_area", "#meta+share_inside", "Share of link length inside the three districts", "fraction")]),
 "validation_mck_palikas.csv": ("validation_mck_palikas.csv", [
  ("palika", "#adm3+name", "Municipality that received a WHO camp-kit temporary facility", "text"),
  ("district", "#adm2+name", "District name", "text"),
  ("rank", "#indicator+rank+priority", "Rank by priority score", "rank"),
  ("priority_score", "#indicator+score+priority", "Priority score", "score 0-100"),
  ("rank_p5", "#indicator+rank+p5", "5th percentile rank over random-weight draws", "rank"),
  ("rank_p95", "#indicator+rank+p95", "95th percentile rank over random-weight draws", "rank"),
  ("pct_draws_top5", "#indicator+pct+top5", "Share of draws in the top 5", "percent"),
  ("tier", "#status+priority_tier", "Priority tier", "text"),
  ("fac_pct_beyond_120", "#indicator+pct+beyond_120", "Share beyond 120 min of a service site", "percent"),
  ("hosp_median_min", "#indicator+min+hospital", "Median minutes to a district hospital", "minutes"),
  ("exact_test_p_mean_rank", "#indicator+p+mean_rank", "Exact permutation test p-value, mean rank of the three palikas", "p-value"),
  ("exact_test_p_all_top6", "#indicator+p+all_top6", "Exact test p-value, all three within the top six", "p-value")]),
}


def write_hxl(df, tags, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(",".join(df.columns) + "\n")
        f.write(",".join(tags) + "\n")
    df.to_csv(path, mode="a", header=False, index=False, encoding="utf-8", lineterminator="\n")


def main():
    dd = []
    for out, (src, cols) in SPEC.items():
        df = pd.read_csv(f"{PROC}/{src}")
        missing = [c for c, *_ in cols if c not in df.columns]
        assert not missing, (src, missing)
        extra = [c for c in df.columns if c not in [c for c, *_ in cols]]
        assert not extra, (src, "undocumented columns", extra)
        df = df[[c for c, *_ in cols]]
        write_hxl(df, [t for _, t, *_ in cols], f"{OUT}/{out}")
        dd += [(out, c, t, d, u) for c, t, d, u in cols]
        print(out, df.shape)

    # facilities_v2 with coordinates (WGS84)
    g = gpd.read_file(f"{PROC}/facilities_base_v2.gpkg")
    g4 = g.to_crs(4326)
    g["lon"] = g4.geometry.x.round(5); g["lat"] = g4.geometry.y.round(5)
    fac = g[["fac_id", "facility_name", "hf_type", "level", "is_service_site", "facility_source", "position_tier",
             "adm2_name", "adm3_name", "adm3_pcode", "lon", "lat"]].rename(
        columns={"adm2_name": "district", "adm3_name": "palika"})
    fac["is_service_site"] = fac["is_service_site"].astype(int)
    fspec = [
     ("fac_id", "#meta+id", "Facility id (key used in the other tables)", "integer"),
     ("facility_name", "#org+name", "Facility name (only where verified individually)", "text"),
     ("hf_type", "#org+type", "Facility type as in the source", "text"),
     ("level", "#org+type+level", "Facility level used in the model", "text"),
     ("is_service_site", "#meta+service_site", "1 = delivers clinical services and is a source in the access model; 0 = store, cold room or administrative office", "0/1"),
     ("facility_source", "#meta+source", "Origin of the record", "text"),
     ("position_tier", "#meta+position_tier", "Position reliability: A settlement, B edge, C offset, D isolated (Open Buildings check); verified = checked on satellite imagery; ring_unscreened = ring service point outside the study area, not position-screened", "text"),
     ("district", "#adm2+name", "District", "text"),
     ("palika", "#adm3+name", "Municipality", "text"),
     ("adm3_pcode", "#adm3+code", "OCHA COD-AB municipality code", "text"),
     ("lon", "#geo+lon", "Longitude, WGS84 (5 decimals, about 1 m)", "degrees"),
     ("lat", "#geo+lat", "Latitude, WGS84", "degrees")]
    assert set(fac.columns) == {c for c, *_ in fspec}, set(fac.columns) ^ {c for c, *_ in fspec}
    fac = fac[[c for c, *_ in fspec]]
    write_hxl(fac, [t for _, t, *_ in fspec], f"{OUT}/facilities_v2.csv")
    dd += [("facilities_v2.csv", c, t, d, u) for c, t, d, u in fspec]
    print("facilities_v2.csv", fac.shape, "| service sites", int(fac.is_service_site.sum()))

    ddf = pd.DataFrame(dd, columns=["file", "column", "hxl_tag", "description", "unit"])
    write_hxl(ddf, ["#meta+file", "#meta+column", "#meta+hxl_tag", "#meta+description", "#meta+unit"], f"{OUT}/data_dictionary.csv")
    print("data_dictionary.csv", ddf.shape)


if __name__ == "__main__":
    main()
