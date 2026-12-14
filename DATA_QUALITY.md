# Data quality statement
**Health access after the November 2023 Jajarkot earthquake: Jajarkot, Rukum West and Salyan districts, Karnali Province, Nepal**

Author: Joseph Muhoro Mwangi (GIS analyst) · Package version 1.0 · Coordinate system of analysis: EPSG:32644 (UTM 44N), 100 m grid

This statement says what the data in `data/package/` are, where they come from, how each input was checked, what the numbers can and cannot support, and how to reproduce them.

---

## 1. What the package contains

| File | Rows | Content |
|---|---|---|
| `palika_priority_index.csv` | 23 | Priority score, rank, tier and rank uncertainty for each municipality |
| `palika_access_indicators.csv` | 23 | Population, women 15–49, children under 5, people beyond 120 min, loss and road indicators |
| `facility_criticality.csv` | 107 | Effect of losing each service site on the people who depend on it |
| `road_link_criticality.csv` | 40 | Effect of closing each candidate road or trail link on access to hospitals |
| `facilities_v2.csv` | 347 | Facility points used in the model (335 service sites) with WGS84 coordinates |
| `validation_mck_palikas.csv` | 3 | The three municipalities that received WHO camp kits, with their model rank |
| `data_dictionary.csv` | 82 | Every column: HXL tag, description, unit |

All CSVs carry HXL hashtags in row 2, so they load directly into HXL-aware tools (HXL Proxy, Humanitarian Data Exchange, OCHA dashboards).

## 2. Inputs, vintages and licences

| Input | Used for | Vintage | Publisher's licence |
|---|---|---|---|
| WorldPop age-sex structures, Nepal | Population, women 15–49, children under 5 | 2020 (constrained estimate) | CC BY 4.0 (confirm on the WorldPop page) |
| Copernicus GLO-30 DEM | Terrain slope | 2011–2015 acquisitions | Free use with attribution (Copernicus data terms) |
| ESA WorldCover | Water as an obstacle to walking | 2021 | CC BY 4.0 (confirm on the ESA page) |
| OpenStreetMap roads and trails | Mapped path network; road-closure test | Snapshot 1 Nov 2023 (48,199 ways) | ODbL 1.0, © OpenStreetMap contributors (stated in the Overpass response) |
| OpenStreetMap health facilities | District hospitals, positional cross-check | Snapshot 1 Nov 2023 | ODbL 1.0 |
| WHO Nepal health facility points ("Health Infrastructure Nepal 3 word Addresses", HDX) | 116 service and storage points in the study area plus 220 in a 25 km ring | Collected 2015; HDX resource modified 2018 | HDX licence field "other-pd-nr"; rights "Public" (checked on the HDX record) |
| Google Open Buildings v3 | Positional check of facility points | v3 | CC BY 4.0 / ODbL (confirm on the dataset page) |
| OCHA COD-AB Nepal administrative boundaries | 23 palika boundaries, codes, names | HDX record modified 21 Mar 2024 | See the HDX record for the licence string before redistribution |
| Malaria Atlas Project walking-only friction surface (2019 v5.1) | Independent cross-check of travel times | 2019 | CC BY 4.0 (GEE catalog) |

Facility coordinates in `facilities_v2.csv` derive from the WHO 2015 points and the OSM snapshot. They are published with 5-decimal precision and with attribution. Anyone redistributing the package should keep the attribution lines in section 8.

## 3. How each input was checked

**Population.** The 100 m grid was built by density-conserving aggregation of the native WorldPop rasters. Study-area total: 640,808 people on the native raster against 640,353 on the grid (−0.07%). The three bands (total, women 15–49, children under 5) were checked the same way.

**Facility positions.** The WHO points are 2015 GPS positions. Each was tested against Google Open Buildings counts within 300 m and 1,000 m and assigned a position tier: A settlement (53 of 118 points), B edge (8), C offset (27), D isolated (30). WHO "Hospital" points were rejected as unreliable. The three district hospitals were replaced by OSM positions verified on Google Maps satellite imagery, as were eight referral hospitals in the ring around the study area. Tiers are carried into every facility table so users can filter on them.

**Facility completeness.** Sources: WHO SEARHEF (January 2024) reports 278 health facilities in the three districts, of which 77 were affected. The model holds 107 service sites inside the study area plus 228 in the ring. The model therefore represents the mapped network, not every facility. The `internal_only` scenario (107 sources) shows that leaving out ring facilities shifts the median walking time by about 1 minute (96 to 97) and the share within 120 min by under 1 point.

**Travel-time model.** Directed 8-neighbour graph over 2.29 million cells (about 17.9 million edges); Tobler hiking speed from DEM slope at 100 m; speed multiplied by 0.6 off mapped paths; water impassable except on path cells; shortest paths by multi-source Dijkstra. The model was compared with an independent surface (Malaria Atlas Project friction): Spearman correlation 0.82 across grid cells and 0.79 across municipalities. The terrain-aware model is on average 2.1 times slower than the MAP surface (1.2 times where no path is mapped, about 2.6 times along mapped paths).

**Stress tests.** Facility loss: 13 facilities removed (the number of non-functional facilities reported by WHO in January 2024), as 100 random draws (seed 42) and once as the worst case (the 13 most critical sites together). Road closure: each of 40 candidate links closed in turn.

**Priority index.** Five criteria, weights 25/25/20/15/15. Rank stability was tested with 10,000 random weight sets and with alternative specifications: Spearman 0.91–0.995 against the base ranking; Barekot ranks first in every variant.

**External validation.** WHO Nepal reported that three temporary camp-kit facilities were handed over in Barekot, Nalgad and Aathabisakot (16 April 2024). The index ranks these 1, 3 and 5, all in Tier 1. A permutation test gives p = 0.004 for the mean rank (3.0 against 12.0 expected by chance) and p = 0.011 for all three being in the top six.

## 4. Key results the package supports

- Under the baseline model, the median resident is 96 minutes' walk from the nearest service site; 5.2%, 20.8%, 65.5% and 93.4% are within 30, 60, 120 and 240 minutes. About 220,800 people are more than 120 minutes away.
- Jajarkot is hardest to reach (district median 138 min), against 91 for Rukum West and 83–84 for Salyan.
- Six Tier 1 municipalities (Barekot, Junichande, Nalgad, Kuse, Aathabisakot, Chhedagad) hold 29% of the population and 59% of the people beyond 120 minutes.
- Losing the 10 most critical facilities accounts for 30% of the person-hours added by losing any single facility; the most critical is the Aathabisakot health post (fac_id 43).
- Closing the most damaging road link (NH27, 9.2 km) adds about 46,700 person-hours to hospital access.

## 5. What the numbers can support

- **Ranking and targeting.** Ranking of municipalities and facilities is robust to weights, to the speed assumption and to leaving out ring facilities. It is suitable for prioritising assessment visits, mobile outreach, stock pre-positioning and road clearance.
- **Comparison between places.** Differences of tens of minutes between municipalities are meaningful. Differences of a few minutes are not.
- **Scenario comparison.** Differences between baseline and stress scenarios are the main product; they depend less on absolute speed than the baseline times do.

## 6. What they cannot support

- **Absolute travel times for an individual or a village.** The model has no field-measured walking speeds. The true share beyond 120 minutes lies between the MAP-based figure (about 7% of people) and the terrain-aware baseline (about 34%). Use the baseline for planning with caution and quote both when stating a share.
- **Clinical access.** A facility counts as a source if it exists in the mapped data. Staffing, stock, opening hours, services offered and damage are not in the data.
- **Facility-level decisions without a visit.** Position tiers C and D mean the point may be several hundred metres from the real building. Four of the ten most critical facilities have C or D positions and should be confirmed first.
- **Vehicle times.** Road speeds are planning assumptions (trunk or primary 35 km/h, secondary 25, tertiary 20, unclassified or residential 12, service 10, track 8; unpaved surfaces ×0.7). Within-120-minute hospital access moves from 43.3% to 65.2% across a ±30% change in speed. Treat road-closure results as relative rankings.
- **Population.** WorldPop 2020 is a modelled estimate, not a census count, and predates the earthquake displacement.
- **Seasonal effects.** Monsoon flooding of rivers, landslides and snow are not modelled.

## 7. How to reproduce

1. Install: `pip install -r requirements.txt` (Python 3.10 or later).
2. Earth Engine scripts in `scripts/gee/` (run in the Code Editor with your own project); they export the DEM, slope, WorldCover, WorldPop and MAP rasters to `data/raw/`.
3. Download OSM health facilities and the four quarter-tile road queries (Overpass, snapshot date 1 Nov 2023 via `[date:"2023-11-01T00:00:00Z"]`) with `scripts/python/P2_01_osm_snapshot.ipynb`; merge to `data/raw/osm_roads_20231101_raw.json`.
4. Run, in order, from `scripts/python/`:
   `P2_02b_build_facilities_v1.py` → `P2_03_walking_travel_time.py` → `P2_04_population_access.py` → `P2_05_build_facilities_v2.py` → `P2_06_map_crosscheck_compare.py` → `P2_07_facility_loss_stress_test.py` → `P2_08_road_closure_stress_test.py` → `P2_09_palika_indicators.py` → `P2_10_priority_index.py` → `P2_11_mck_validation.py` → `P2_12_build_data_package.py`.
5. The usage line at the top of each script lists its arguments. Every script reads only `data/raw` and `data/processed` and writes to `data/processed` or `data/package`. Random draws use seed 42.

The full decision record, with each parameter and its source, is in `docs/methodology_log.md`; the input register is in `docs/data_inventory.xlsx`.

## 8. Attribution

Contains information from OpenStreetMap, © OpenStreetMap contributors, available under the Open Database Licence. Population: WorldPop (www.worldpop.org). Land cover: © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data. Elevation: Copernicus DEM GLO-30 © DLR e.V. and Airbus Defence and Space GmbH, provided under COPERNICUS by the European Union and ESA. Health facility points: WHO Nepal, via the Humanitarian Data Exchange. Boundaries: OCHA COD-AB Nepal (Survey Department of Nepal), via HDX. Friction surface: Malaria Atlas Project (Weiss et al. 2020). Hiking function: Tobler (1993).

## 9. Contact

Joseph Muhoro Mwangi · GitHub: josephmuhoro-gis
