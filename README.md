# Health access after the Jajarkot earthquake, Karnali Province, Nepal

Where people are far from health services after the 3 November 2023 Jajarkot earthquake, and which municipalities, facilities and road links matter most. The study covers 23 municipalities (palikas) in Jajarkot, Rukum West and Salyan districts.

![Walking time to the nearest health facility](maps/P2_map1_walking_time_to_facility.png)

## Main results
- **Distance to care.** The median resident is 96 minutes' walk from the nearest service site. About 220,800 people live more than 120 minutes away; 65.5% of residents are within 120 minutes. Jajarkot is hardest to reach (district median 138 minutes).
- **Where the gap is.** Six Tier 1 municipalities (Barekot, Junichande, Nalgad, Kuse, Aathabisakot, Chhedagad) hold 29% of the population and 59% of the people beyond 120 minutes.
- **Outside check.** WHO set up three camp-kit health facilities in Barekot, Nalgad and Aathabisakot. The priority index, which used no information on where they were placed, ranks these municipalities 1, 3 and 5 of 23 (p = 0.004).
- **Stress tests.** Losing the 10 most critical facilities accounts for 30% of the person-hours added by losing any single facility. Closing the most damaging road link (NH27, 9.2 km) adds about 46,700 person-hours to hospital access.

## Maps

| Walking time | Priority tiers | Share beyond 120 minutes |
|---|---|---|
| ![Walking time](maps/P2_map1_walking_time_to_facility.png) | ![Priority tiers](maps/P2_map2_priority_tiers.png) | ![Share beyond 120 minutes](maps/P2_map3_share_beyond_120min.png) |

## Method in brief
1. Walking travel time over a 100 m grid using Tobler's hiking function from terrain slope, slower off mapped paths, water as an obstacle, solved with multi-source shortest paths from all service sites.
2. Population from WorldPop 2020 (total, women 15 to 49, children under 5).
3. Stress tests: loss of 13 facilities (random draws and worst case) and closure of 40 candidate road links.
4. Priority index per municipality from five weighted criteria, with rank stability tested over 10,000 random weight sets.
5. Cross-checks: independent travel-time surface (Malaria Atlas Project friction), positional checks of facility points against Google Open Buildings, and the WHO camp-kit sites.

Details: [docs/methodology_log.md](docs/methodology_log.md). Data package with HXL tags and a data dictionary: [data/package](data/package). Checks, licences and limitations: [DATA_QUALITY.md](DATA_QUALITY.md).

## Important limitations
There are no field-measured walking speeds, so quote the share beyond 120 minutes as a range (about 7% on the independent surface, about 34% on the terrain-aware baseline). Facility data show where facilities are mapped, not staffing, stock or damage. Population is a modelled 2020 estimate that predates the earthquake displacement. See [DATA_QUALITY.md](DATA_QUALITY.md).

## Reproduce
`pip install -r requirements.txt`, then follow the numbered steps in section 7 of [DATA_QUALITY.md](DATA_QUALITY.md). Maps: `python scripts/python/P2_13_maps.py`.

## Data sources
WorldPop 2020, Copernicus GLO-30 DEM, ESA WorldCover 2021, OpenStreetMap (ODbL), WHO Nepal facility points (HDX), Google Open Buildings v3, OCHA COD-AB boundaries, Malaria Atlas Project friction surface.

Author: Joseph Muhoro Mwangi
