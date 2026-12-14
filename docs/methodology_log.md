# Methodology log - Project 2: Health access, Jajarkot earthquake response (Karnali Province, Nepal)

## 2026-12-12 - Scope
- Event: 3 Nov 2023 earthquake (6.4), epicentre Jajarkot
- Study area: Jajarkot, Rukum West and Salyan districts (the three districts in the WHO HeRAMS assessment)
- Decision supported: where to site temporary health services; model compared with WHO medical camp kit sites
- Analysis unit: municipality (palika); population grid: WorldPop
- Facility-loss scenarios are a stress test: the list of 13 non-functional facilities is not available to me

## 2026-12-12 - Data sources checked
- Boundaries: HDX COD-AB Nepal (modified 21 Mar 2024). ADM3 has 775 features vs 753 official local levels; does not affect the study area (see below).
- No current downloadable facility list. WHO/Survey Dept points (2015, 2018) and OSM export (2019) are legacy. WHO HeRAMS (Jan 2024) is report-level only; facility-level loss unknown, so facility loss is modelled as a stress test.
- Sources differ on facilities affected (76 vs 77); the source and date used will be cited.

## 2026-12-12 - Study area districts (COD-AB, adm2 layer: 77 districts)
- Rukum West: NPL.006.001 | Salyan: NPL.006.002 | Jajarkot: NPL.006.004
- Neighbouring Surkhet (NPL.006.003) is outside the study area but holds the provincial referral hospital; the model area therefore includes a 25 km buffer (edge effect).

## 2026-12-12 - Study area palikas
- Selected by adm3_pcode prefix from COD-AB adm3 (775 features): N = 23
- Rukum West 6 (NPL.006.001), Salyan 10 (.002), Jajarkot 7 (.004); study area 5,313 km2, model area incl. buffer 16,589 km2
- 775 vs 753 mismatch does not affect the study area
- Two municipalities named Tribeni (Rukum West, Salyan): always join on adm3_pcode, not name
- adm3_type is empty in COD-AB; municipality type not used
- Saved as data/processed/study_area_palikas.gpkg (EPSG:32644)

## 2026-12-12 - Terrain and population (P2-2)
- Model area = study palikas + 25 km buffer (edge effect)
- DEM: Copernicus GLO-30, slope derived; all layers exported at 100 m, EPSG:32644
- Population: WorldPop 2020 100 m age-sex; women 15-49 = F_15..F_45; children under 5 = F_0, M_0, F_1, M_1
- Land cover: ESA WorldCover 2021
- Totals in the three districts: 640,808 people; women 15-49: 176,046 (27%); children <5: 78,150 (12%) (WorldPop 2020 age-sex, native grid)
- Modelled age groups, not counted; under-5 share (12%) looks high and is treated with caution
- WorldPop 2020 pre-dates the Nov 2023 earthquake; no displacement adjustment

## 2026-12-12 - OSM health snapshot: retrieval and verification
- overpass-api.de blocked the Colab connection (permanent ban message); ohsome v1 API retired (v2 needs API key). Query run from analyst's own browser instead, with [date:"2023-11-01T00:00:00Z"].
- Verified with `out meta`: 1,067 objects, newest edit 2023-10-30, none after 1 Nov 2023; oldest 2014. (Server's timestamp_osm_base shows retrieval date for historical queries, not the snapshot date.)
- Edits by year: 2014: 2, 2016: 12, 2017: 19, 2018: 151, 2019: 15, 2020: 48, 2021: 270, 2022: 459, 2023: 91
- Files: data/raw/osm_health_20231101_raw.json (tags), osm_health_20231101_meta.json (with edit timestamps)

## 2026-12-12 - Facility data completeness finding
- OSM snapshot (1 Nov 2023) has 20 facilities inside the three districts (Salyan 13, Rukum West 6, Jajarkot 1)
- A municipality-level table lists about 113 (Jajarkot 35, Rukum West 30, Salyan 48), vintage unverified; WHO statement says 278. Discrepancy not yet reconciled.
- OSM judged incomplete for health posts; OSM tags unreliable (health posts tagged amenity=hospital)

## 2026-12-12 - Facility layer decision
- WHO 2015 points: 118 inside the 23 palikas (Jajarkot 36, Rukum West 32, Salyan 50); 12 are non-service sites (7 supply centres, 3 district cold rooms, 2 DPHO)
- Check vs published municipal table (11 palikas with counts): 58 WHO vs 56 table; 5 exact, 9 within +/-1, max difference 2
- OSM (1 Nov 2023) and WHO points do not match by distance (median nearest 2.8 km, similar to chance for this density); no dedup by proximity. WHO has no facility name column.
- Decision: WHO 2015 as base layer; OSM district hospitals added to a referral tier after manual check; OSM-only run kept as sensitivity test
- Limitation: palika-level agreement does not prove positional accuracy at km scale

## 2026-12-12 - Referral hospitals verified on satellite imagery (Google Maps, checked 12 Dec 2026)
- Jajarkot District Hospital: OSM point (28.69542, 82.21247) on hospital compound at Khalanga; WHO 2015 "Hospital" point (28.75495, 82.19403) falls in forest, 6.9 km away -> WHO point rejected
- Salyan District Hospital: Google Maps 28.37224, 82.17239 = OSM point; WHO point 1.4 km east, not on hospital -> WHO point rejected
- Rukum District Hospital: confirmed at OSM point in Musikot bazaar; absent from WHO list
- Decision: referral tier = these three OSM positions
- Not checked: second OSM record "Sallay Hospital Areya" 73 m from Rukum hospital (probable duplicate)

## 2026-12-12 - Positional screening with Google Open Buildings (v3, confidence >= 0.7)
- Script: scripts/gee/P2_02_building_check.js; results: data/processed/who_building_check.csv
- Calibration: verified-wrong WHO Jajarkot hospital 1 building within 300 m; verified-right hospitals 20, 92, 194 -> 300 m count discriminates; 1 km count does not
- Tiers (analyst-set after calibration): A >=10 bldgs/300 m; B 5-9; C <5 but >=50 within 1 km; D <5 and <50 within 1 km
- 118 WHO points: A 53, B 8, C 27, D 30 (106 service sites: 46 / 6 / 27 / 27)
- 11 points have 0 buildings within 1 km (Barekot, Nalgad, Banphikot, Aathabisakot, Kalimati)
- D by district (service sites): Jajarkot 14/29, Rukum West 6/28, Salyan 7/47 (WHO non-hospital service sites) (Tribeni palikas 1/8)
- Limitation: building detection can miss houses under forest/steep slopes; D = "needs imagery check", not "wrong"
- Plan: model run 1 all points, run 2 excluding D, run 3 with C snapped to nearest building cluster

## 2026-12-12 - Imagery spot-check of isolated (tier D) points
- Method: 4 of the 11 WHO points with 0 buildings within 1 km checked on Google Maps satellite imagery
- Sakala (Barekot) and Ragda (Nalgad): forest/rock, no structures within ~1.6 km
- Gautamkot (Aathabisakot): few structures ~1 km NE of the point
- Kalimati Kalche: road ~1 km SE of the point
- Reading: in these cases the WHO 2015 coordinates are misplaced, not the buildings undetected
- Limitation: 4 extreme cases chosen from the 11 zero-building points, not a representative sample of tier D (27 service sites); D stays "low position confidence", not "wrong"

## 2026-12-12 - Base facility layer v1
- File: data/processed/facilities_base_v1.gpkg (EPSG:32644, 119 points, 107 service sites); WHO points with tiers kept as data/processed/who2015_checked.gpkg (118 points)
- Source: 118 WHO 2015 points inside the 23 palikas, plus 3 district hospitals verified on satellite imagery (OSM positions); the 3 WHO "Hospital" points are rejected
- Added fields: facility_source, is_service_site (false for Supply Center, District Cold Room, DPHO: 12 admin sites), level, position_tier, b300, b1000, fac_id
- Levels: sub_health_post 77, health_post 22, sub_center 4, district_hospital 3, phc 1 (plus 12 admin sites)
- Service-site tiers: Jajarkot A 11 / B 1 / C 3 / D 14 / verified 1; Rukum West 12 / 3 / 7 / 6 / 1; Salyan 22 / 2 / 16 / 7 / 1
- Decision: no points deleted; position confidence carried as an attribute
- Sensitivity runs planned: all points; excluding D; C snapped to nearest building cluster; OSM-only as a further test
- Known gap: counts differ between sources (WHO statement 278 facilities; municipal table ~113; this layer 107 service sites); not reconciled, reported as a limitation

## 2026-12-13 - Travel-time model: speed assumptions (decided)
- Walking: Tobler's hiking function W = 6*exp(-3.5*|S+0.05|) km/h (Tobler 1993), ~5 km/h on flat ground; off-path multiplier 0.6 (as published with the function); on mapped roads/trails no reduction
- Baseline scenario = walking only; motorised scenario = sensitivity run with road speeds by class, stated as analyst assumptions (no source cited)
- External cross-check planned: Malaria Atlas Project 2019 friction surface, walking-only band (Weiss et al. 2020, Nature Medicine)
- Known limitation: slope raster is non-directional, so up/down asymmetry of Tobler's function is not captured unless a directional cost method is used

## 2026-12-13 - OSM roads and trails snapshot (1 Nov 2023)
- Overpass query with [date:"2023-11-01T00:00:00Z"], highway classes motorway..unclassified, residential, service, living_street, track, path, footway, bridleway, steps, *_link; model-area bounding box
- Single query ran out of server memory (2 GB), so split into 4 quarter tiles (NE, NW, SW, SE), saved as data/raw/osm_roads_20231101_<tile>.json; merged and de-duplicated by way id (48,511 -> 48,199 unique ways) into osm_roads_20231101_raw.json
- Ways by class (approx. length from node coordinates): path 28,007 (19,051 km); unclassified 5,871 (7,237 km); residential 6,715 (2,724 km); track 4,470 (3,256 km); tertiary 850 (1,903 km); secondary 319 (796 km); primary 316 (586 km); trunk 94 (171 km); footway 950 (239 km); service 537 (105 km); other minor classes <10 km; total ~36,000 km
- Tags: surface present on 12,022 ways; bridge on 1,379
- Limitation: this query did not return edit timestamps (out geom, not out meta), so edit dates were not checked directly as for the facilities snapshot; same [date:] mechanism, which was verified on the facilities query
- Limitation: lengths are straight-line sums between nodes on a bounding-box extract, include ways extending beyond the study area; OSM road class and surface tags in rural Nepal are of unknown completeness

## 2026-12-13 - Walking travel-time model, baseline v1
- Script: scripts/python/P2_03_walking_travel_time.py; outputs: data/processed/travel_time_walk_min_<scenario>.tif (minutes, 100 m, EPSG:32644) and nearest_facility_id_<scenario>.tif (fac_id)
- Method: directed 8-neighbour graph on the 100 m grid (2.29 M cells, 17.9 M edges); move time from Tobler's hiking function using DEM height difference in the direction of travel; x0.6 off mapped roads/trails (48,199 OSM ways -> 366,703 path cells); water (WorldCover 80) impassable except on path cells; multi-source Dijkstra from 107 service sites on the reversed graph (time to walk from each cell to the nearest facility)
- Unit tests in script: flat 5.04 km/h; 100 m = 1.19 min on path, 1.99 min off path; 30 deg uphill 0.67 km/h
- Area-based result is dominated by uninhabited mountains (median 636 min) and is not used for conclusions; 6,298 valid cells unreachable (enclosed by water/terrain)
- Cross-check against the Malaria Atlas Project walking-only friction surface: done (see 'Cross-check against MAP' entry)

## 2026-12-13 - Population grid for the travel-time analysis
- Source: WorldPop 2020 age-sex (100 m). Counts converted to people per m2 on the native grid, averaged onto the 100 m UTM grid (area-weighted) and multiplied by the cell area, so totals are conserved
- Script: scripts/gee/P2_01b_worldpop_export_sumpreserving.js; output data/raw/worldpop_2020_age_sex_100m_v2.tif (bands pop_total, women_15_49, children_u5)
- Check: study-area totals native vs 100 m grid: pop_total 640,808 vs 640,353 (-0.07%); women 15-49 176,046 vs 175,922; children <5 78,150 vs 78,093

## 2026-12-13 - Access results, scenario internal_only (107 service sites inside the study area)
- Script: scripts/python/P2_04_population_access.py; tables: data/processed/access_internal_only_by_palika.csv and access_internal_only_by_district.csv
- Population-weighted (WorldPop 2020, 640,020 people on cells with a travel time): median 97 min; 5.2% within 30 min; 20.7% within 60; 64.7% within 120; 91.8% within 240; ~226,000 people more than 120 min from the nearest service site
- By district: Jajarkot median 138 min (42.4% within 120); Rukum West 91 min (69.0%); Salyan 84 min (79.6%)
- Longest median walks (palikas): Barekot 216 min, Nalgad 204, Kalimati 188, Aathabisakot 177, Junichande 153 (Barekot and Nalgad were among the worst-affected palikas; damage figures to be checked against the cited source before this claim is published)
- Reproducibility: rerunning the model with the parameterised script gives identical results (area median 636.2 min)

## 2026-12-13 - Facilities outside the study area (edge effect) and baseline scenario
- Script: scripts/python/P2_05_build_facilities_v2.py -> data/processed/facilities_base_v2.gpkg (347 points, 335 service sites)
- Added: 220 WHO 2015 service points within 25 km of the study area (supply centres, cold rooms, DPHO and WHO hospital points excluded; positions not screened, position_tier = ring_unscreened) and 8 referral hospitals: Karnali Provincial Hospital (Surkhet), Nepalgunj Medical College (Kohalpur), Dailekh District, Rapti Academy of Health Sciences and Rapti Provincial (Dang), Rolpa District, Dolpa District, Karnali Academy of Health Sciences (Jumla)
- Hospital positions checked against Google Maps: OSM vs Google 17-74 m apart for the seven hospitals present in OSM; Surkhet hospital (25 km out, absent from the OSM snapshot) taken from Google Maps; details in data/processed/ring_referral_hospitals_verification.csv
- Baseline scenario = walking, facilities_base_v2 (335 sources); internal_only = study-area facilities only (sensitivity run)
- Result: three-district median 97 -> 96 min; within 120 min 64.7% -> 65.5%; people >120 min 225,975 -> 220,798; Kalimati (Salyan) median 188 -> 154 min; 1 of 23 palikas changes by 5 min or more, so conclusions are robust to the edge effect
- Baseline tables: data/processed/access_baseline_by_palika.csv, access_baseline_by_district.csv

## 2026-12-13 - Cross-check against the Malaria Atlas Project (MAP) walking-only surface
- Scripts: scripts/gee/P2_06_map_crosscheck.js (MAP 2019 v5.1 walking-only friction, cumulative cost to the same 335 service sites) and scripts/python/P2_06_map_crosscheck_compare.py; table: data/processed/access_map_crosscheck_by_palika.csv
- Cell level (6,966 MAP cells, ~1 km, in the study area): Spearman rank correlation 0.82; my model is a median 2.1x (IQR 1.4-2.8x) slower than MAP
- Where the gap comes from: cells with no mapped path 1.2x; cells with mapped paths about 2.6x; ratio by terrain third 2.1 / 2.3 / 1.7. My model slows walking on steep path segments (Tobler on 100 m DEM differences); MAP trail speeds depend little on terrain. In the longest-walk cells (MAP > 240 min) my model is faster (0.8x)
- Palika level: rank correlation of median walking time 0.79; Barekot is worst in both models; 4 of the 5 longest-walk palikas are the same (Barekot, Nalgad, Aathabisakot, Kalimati in both)
- Population-weighted, three districts: MAP median 41 min, 33.5% / 73.6% / 93.0% / 98.5% within 30 / 60 / 120 / 240 min, 45,000 people beyond 120 min; terrain-aware model median 96 min, 5.2% / 20.8% / 65.5% / 93.4%, 220,798 people beyond 120 min
- Decision: report the terrain-aware model as the baseline (slope- and direction-aware, published function) and MAP as the fast bound of a range; absolute shares depend strongly on the speed assumption, rankings do not. No field-measured walking speeds for this area were available to calibrate either model

## 2026-12-13 - Facility-loss stress test (walking, terrain-aware baseline)
- Script: scripts/python/P2_07_facility_loss_stress_test.py (reuses the P2_03 cost graph); outputs: data/processed/facility_criticality.csv, stress_test_13_lost.csv
- Study-area baseline in this run: median 96 min; 223,301 of 642,524 people beyond 120 min (unreachable cells counted as beyond 120)
- A. Single-facility loss: each of the 107 service sites inside the 23 palikas removed in turn; criticality = extra person-hours of walking summed over the study population (also: people whose nearest facility it was, median extra minutes for them, people pushed beyond 120 min)
- Most critical: Health Post in Aathabisakot (fac_id 43; 21,324 people nearest, +119 min median extra, 44,489 person-hours), Barekot sub-health post (fac_id 32; +153 min), Kuse health post (fac_id 11), Aathabisakot sub-health post (fac_id 49), Chhedagad (fac_id 20)
- Concentration: top 10 facilities = 30% and top 20 = 45% of all added person-hours (107 sites). By district: Jajarkot 30 sites carry 277,000 person-hours of exposure, Rukum West 29 sites 175,000, Salyan 48 sites 222,000. Every facility has non-zero impact (no redundant site)
- Position confidence: 4 of the top 10 are tier C or D (positions less certain), so the ranking should be read with the position_tier attribute and checked in the field before operational use
- Referral hospitals: the three district hospitals rank 12th (Bheri Malika), 28th (Sharada) and 106th (Musikot) here, because this test only measures nearest-facility walking time; their referral role is not captured
- B. Loss of 13 facilities (WHO's count of non-functional facilities; which ones unknown): 100 random draws (seed 42) -> people beyond 120 min median 254,958 (5th-95th percentile 245,727-265,538; baseline 223,301); median walk 96 -> 103 min (range 99-108). Worst case, the 13 most critical sites from A removed together: 272,637 beyond 120 min; share within 120 min 65.2% -> 57.6%; median 105 min
- Limitations: random draws ignore that earthquake damage is spatially clustered; losses are complete closures; roads and trails are assumed passable; facility names are not available in the WHO 2015 data, so sites are identified by id and palika

## 2026-12-13 - Referral hospital access and road-link closure stress test
- Script: scripts/python/P2_08_road_closure_stress_test.py; outputs: data/processed/travel_time_hospital_walk_min_baseline.tif, travel_time_hospital_motor_min_baseline.tif, road_link_criticality.csv
- Destinations: 3 district hospitals (Jajarkot, Salyan, Rukum West) + 8 referral hospitals just outside the study area (positions checked on Google Maps)
- Each 100 m move takes the faster of walking (Tobler, as P2_03) and vehicle travel where both cells lie on a mapped road. Vehicle speeds by OSM class are analyst assumptions for hill roads, not sourced: trunk/primary 35, secondary 25, tertiary 20, unclassified/residential 12, service 10, track/living street 8 km/h; x0.7 where the surface tag is unpaved/ground/dirt/gravel (surface tag present on 19% of road ways)
- Baseline, study-area population (642,524): walking only: median 386 min, 20.6% within 240 min; walking + vehicle: median 106 min, 21.0% / 56.8% / 85.6% within 60 / 120 / 240 min, 92,324 people beyond 240 min
- Speed sensitivity (vehicle speeds x0.7 / x1.3): within 120 min 43.3% / 65.2%; median 134 / 91 min
- Candidate links: the 40 OSM road ways carrying the most people on shortest paths to a hospital (flow accumulation on the shortest-path tree, study-area population); all 40 lie inside the three districts
- Closure = way loses vehicle speed (people can still walk across it); metrics: extra person-hours over the study population, people delayed over 30 min, people newly beyond 120 and 240 min
- Result: the most critical links are national-highway sections: NH27 (9.2 km; 46,684 person-hours added; 16,171 people pushed beyond 120 min), NH57 (13.4 km; 34,826 person-hours), NH55 (13.4 km; 34,103 person-hours; 15,361 beyond 120 min). By route, the 40 candidates add up to NH57 14 ways (174,000 person-hours), NH55 7 (114,000), NH27 7 (92,000); person-hours of different links overlap and must not be added across links
- Limitations: no sinuosity or gradient penalty for vehicles; road class, surface and passability from OSM of unknown completeness; closure of a single way, not of correlated landslide blocks; ambulance availability, fuel and time of day not modelled; bridges not identified

## 2026-12-13 - Municipality priority index
- Scripts: scripts/python/P2_09_palika_indicators.py (indicators needing simulation) and P2_10_priority_index.py; tables: data/processed/palika_indicators.csv, priority_index_by_palika.csv, priority_index_sensitivity.csv
- Five components per palika, higher = higher priority: C1 % of residents > 120 min walk from the nearest service site; C2 median minutes (walking + vehicle) to a district/referral hospital; C3 women 15-49 plus children under 5 living > 120 min from a service site (count); C4 expected extra walking minutes per resident if 13 random facilities fail (100 draws, seed 42); C5 mean extra person-hours per 1,000 residents when one of the 40 most used road links closes
- Indicator note: the share of residents beyond 120 min cannot rise much in palikas already near 100%, so facility fragility (C4) is measured in extra minutes per resident, which has no ceiling
- Score: min-max scaling of each component to 0-100; weights 25 / 25 / 20 / 15 / 15 (analyst choice, stated here and tested below)
- Sensitivity: equal weights, percentile-rank scaling, access only, each component dropped in turn, the Malaria Atlas Project surface in C1, and 10,000 random weight sets (Dirichlet, seed 42). Spearman correlation with the baseline ranking 0.91-0.995 in every variant; Barekot is rank 1 in all variants (rank 1-3 in 90% of random weight sets); the same six palikas fill the top six in the baseline
- Tiers: natural break in the baseline score (62.5 at rank 6, 43.5 at rank 7). Tier 1: Barekot, Junichande, Nalgad, Kuse, Aathabisakot, Chhedagad (Jajarkot 5, Rukum West 1; 29% of the population, 59% of the people more than 120 min from a service site). Tier 2: Kalimati, Banagad Kupinde, Shivalaya, Banphikot, Bheri Malika, Sanibheri. Tier 3: the other 11
- Limitations: weights reflect judgement, not an empirical model of outcomes; components C3-C5 are partly driven by population size and road geometry; WorldPop is modelled, pre-earthquake, and has no displacement adjustment; no data on actual service readiness (staff, supplies) is included

## 2026-12-13 - Outside check: WHO medical camp kit (MCK) sites
- Script: scripts/python/P2_11_mck_validation.py; table: data/processed/validation_mck_palikas.csv
- Source: WHO Nepal, "Ensuring continuity of essential health services post-earthquake in West Nepal", 16 April 2024 (https://www.who.int/nepal/news/detail/16-04-2024-ensuring-continuity-of-essential-health-services-post-earthquake-in-west-nepal): WHO set up three temporary health facilities with MCKs, handed over in Barekot Rural Municipality and Nalgad Municipality (Jajarkot) and Aathbiskot Municipality (Rukum West). Public sources give the municipality, not coordinates, so the check is at palika level
- Context from WHO: of 278 health facilities in the three districts, 77 were affected and 13 became non-functional (https://www.who.int/southeastasia/news/detail/22-01-2024-searhef-nepal-earthquake-2024); counts differ between reports (e.g. 47 damaged in Nov 2023 bulletins, 76 in the joint operational review)
- Result: the MCK palikas rank 1 (Barekot), 3 (Nalgad) and 5 (Aathabisakot) of 23 on the priority index, all in tier 1; mean rank 3.0 vs 12.0 expected by chance. Exact test over all 1,771 triples of palikas: P(mean rank this good or better) = 0.004; P(all three in the top six) = 0.011
- Together the three palikas hold 14% of the study-area population but 32% (70,770) of the people more than 120 min walk from a service site
- Interpretation limits: the index uses no information on where MCKs were placed, but WHO's choice also reflected earthquake damage (e.g. a damaged basic hospital in Nalgad), which the index does not include; agreement shows the index is consistent with where the response was needed, not that it predicts it. Other temporary facilities existed beyond the three MCKs, so the tier 1 palikas without an MCK (Junichande, Kuse, Chhedagad) are not shown to be unserved; this needs checking against HeRAMS (Jan 2024, 80 service units) if facility-level data become available

## P2-13 Data package and data quality statement
- Output tables written as HXL-tagged CSVs in data/package (palika priority index, palika access indicators, facility criticality, road link criticality, facilities v2 with WGS84 coordinates, MCK validation) plus data_dictionary.csv (82 column definitions). Built by scripts/python/P2_12_build_data_package.py, which fails if any column is undocumented.
- Base facility layer v1 is rebuilt from source by scripts/python/P2_02b_build_facilities_v1.py; the rebuilt layer matches the saved layer on all 119 records (types, tiers, building counts, coordinates).
- Licences recorded in DATA_QUALITY.md: OpenStreetMap ODbL 1.0; Malaria Atlas Project friction surface CC BY 4.0; WHO Nepal facility points on HDX carry licence field "other-pd-nr" with rights "Public" (checked on the HDX record); other inputs per publisher terms listed in the statement.
- Reproduction order, requirements.txt and .gitignore (large raw OSM roads file excluded; rebuilt from the Overpass queries) added to the project root.

## 2026-12-14 - Print maps
- Script: scripts/python/P2_13_maps.py; outputs in maps/ at 300 dpi: P2_map1_walking_time_to_facility.png (baseline walking time, masked to the 23 study palikas), P2_map2_priority_tiers.png (priority tiers by municipality), P2_map3_share_beyond_120min.png (share of residents more than 120 min from a service site, by municipality)
- Maps use the baseline walking scenario and the priority index from the data package without change; no new analysis
- Added a project README summarising results, maps, method and limitations
