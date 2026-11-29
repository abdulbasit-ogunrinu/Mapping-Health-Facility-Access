# Data sources and definitions

All three primary inputs are public and were retrieved programmatically by `src/fetch_data.py`. The exact URLs, byte sizes, SHA-256 checksums and retrieval timestamps are recorded in [`manifest.json`](manifest.json).

## 1. Health facilities — GRID3 Nigeria, v4.0

- Dataset: [GRID3 NGA – Health Facilities v4.0](https://data.humdata.org/dataset/grid3-nga-health-facilities-v4-0)
- File used: `GRID3_NGA_health_facility_v4.gpkg` (point geopackage, all 36 states + FCT)
- Publisher: Center for Integrated Earth System Information (CIESIN), Columbia University, 2026
- Licence: CC BY 4.0
- Notes: "a non-exhaustive, non-validated geographic representation of health facility points". v4.0 is the second 2026 release, superseding v3.0 and v2.0. Ward attributes were updated to GRID3 Operational Wards v4.0.

**Citation:** Center for Integrated Earth System Information (CIESIN), Columbia University (2026). *GRID3 NGA – Health Facilities v4.0*. https://data.humdata.org/dataset/grid3-nga-health-facilities-v4-0. Accessed 28 November 2026.

## 2. Population — WorldPop, R2025A

- Dataset: [Nigeria – Spatial Distribution of Population (2015–2030)](https://data.humdata.org/dataset/worldpop-population-counts-2015-2030-nga)
- File used: `nga_pop_2025_CN_1km_R2025A_UA_v1.tif` — constrained population **counts**, 1 km resolution, 2025
- Aggregation: grid-cell centroids within state/LGA polygons; counts summed to administrative units.
- Resolution choice: 1 km is small enough for 774 LGAs while keeping a manageable raster (~4 MB). The 100 m product (~150 MB) was intentionally not used.
- These are modelled population estimates for 2025, not a census count.

## 3. Administrative boundaries — OCHA COD-AB Nigeria

- Dataset: [Nigeria – Subnational Administrative Boundaries](https://data.humdata.org/dataset/cod-ab-nga)
- File used: `nga_admin_boundaries.geojson.zip` (admin 0, 1 and 2 layers)
- Levels used: ADM1 = states + FCT; ADM2 = Local Government Areas (including area councils in the FCT).

## Derived indicators

| Indicator | Formula |
|---|---|
| Functional facilities per 10,000 | functional facilities ÷ population × 10,000 |
| Population per facility | population ÷ functional facilities (undefined when facilities = 0) |
| Facility share | area facilities ÷ national functional facilities × 100 |
| Population share | area population ÷ national population × 100 |
| Facility–population gap | facility share − population share (percentage points) |
| Urban grid cell | 1 km cell with population density ≥ 500 people/km² (sensitivity tested at 1,000) |

## Known limitations

- **Not a census of facilities.** GRID3 explicitly describes the layer as non-exhaustive and non-validated; recorded facilities are not necessarily staffed or fully functional.
- **Different reference periods.** Facilities are a 2026 release compiled from multiple years of source lists; population is a modelled 2025 estimate. Ratios are indicative, not a snapshot at one date.
- **Availability, not accessibility.** No road network, travel time, terrain or facility-capacity data are used.
- **Facility type is not adjusted for.** A primary health centre and a teaching hospital both count as one facility; type breakdowns are reported separately where the source allows it.
- **Boundary vintage.** GRID3 ward attributes follow Operational Wards v4.0; COD-AB boundaries are a separate product. State/LGA codes are used for joins where possible to reduce name-matching problems.
