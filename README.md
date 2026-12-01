# Mapping Health Facility Access in Nigeria

This project examines how equitably functional health facilities are distributed across Nigerian states and Local Government Areas (LGAs) relative to population, and highlights areas with the largest geographical access gaps. It combines GRID3 health facility records, WorldPop 2025 population estimates, and OCHA COD-AB administrative boundaries to produce reproducible indicators, maps, charts, tables, a report, and an interactive dashboard.

**Coverage:** 36 states + FCT, 774 LGAs · GRID3 Health Facilities v4.0 (2026) · WorldPop 2025 population (1 km) · OCHA COD-AB boundaries · compiled 28 Nov 2026.

**Live:** [Dashboard](https://abdulbasit-ogunrinu.github.io/Mapping-Health-Facility-Access/outputs/dashboard.html) · [State map](https://abdulbasit-ogunrinu.github.io/Mapping-Health-Facility-Access/outputs/maps/state_access_interactive.html) · [LGA map + facilities](https://abdulbasit-ogunrinu.github.io/Mapping-Health-Facility-Access/outputs/maps/lga_access_interactive.html)

**Files:** [Full report](outputs/report.md) · [Sources and caveats](data/raw/sources.md) · [Repository](https://github.com/abdulbasit-ogunrinu/Mapping-Health-Facility-Access)

---

## Aim

To assess the equity of functional health facility distribution across Nigeria by mapping facility availability relative to population at state and LGA levels, and to identify areas with the greatest geographical access gaps.

## Objectives

1. **Compile and prepare data**: Collect and clean GRID3 health facility data, WorldPop 2025 population estimates, and OCHA COD-AB administrative boundaries for Nigeria.
2. **Measure availability**: Calculate key indicators, including functional facilities per 10,000 people, population per facility, and facility–population share gaps at national, state, and LGA levels.
3. **Assess spatial disparities**: Analyze differences in facility availability across states, LGAs, geopolitical zones, and urban/rural areas.
4. **Evaluate data sensitivity**: Examine how operational-status coding (functional vs. unknown/blank status) affects observed patterns.
5. **Identify priority areas**: Rank LGAs with the largest gaps in health facility availability relative to population for further investigation.
6. **Communicate findings**: Produce reproducible outputs, including maps, figures, tables, an analytical report, and an interactive dashboard.

## Research Questions

### Main Research Question

How equitably are functional health facilities distributed across Nigerian states and Local Government Areas relative to their population sizes, and which areas experience the greatest gaps in geographical access to healthcare?

### Supporting Questions

1. How does functional health facility availability vary across states and LGAs when measured as facilities per 10,000 people and population per facility?
2. Which states, LGAs, and geopolitical zones show the largest facility–population gaps?
3. How does the urban/rural distribution of geolocated functional facilities compare with population distribution?
4. To what extent do unknown or blank operational-status records affect the observed spatial pattern of facility availability?
5. Which LGAs should be prioritized for further investigation based on low availability, high population pressure, and negative facility–population gaps?

---

## Key Findings

**Answer.** Not equitably. Nigeria has about **1.51 functional facilities per 10,000 people** (~6,627 people per facility), but state rates range from **0.11 (Jigawa)** to **3.12 (Benue)** per 10,000 — a 27.9-fold spread. Six LGAs have no recorded functional facility at all, and the North-West and North-East lag far behind the South-East. A large part of that gap, however, is a **data-quality signal**: 49% of GRID3 records have unknown or blank operational status, concentrated in the same northern states. Counting all recorded facilities roughly doubles the national rate to 2.99 per 10,000 and reshuffles the rankings.

### At a Glance

| Indicator | Value | Read |
|---|---:|---|
| Population (WorldPop 2025) | 234.8m | Modelled estimate, not a census |
| Functional facilities | 35,434 | Only records explicitly marked `Functional` |
| Facilities per 10,000 | 1.51 | National average |
| People per facility | 6,627 | National average |
| All recorded facilities per 10,000 | 2.99 | Sensitivity: includes unknown status |
| Functional facilities with coordinates | 24,134 | 68% of functional records |
| Unknown / blank status records | 34,496 | 49% of the raw layer |
| LGAs with zero functional facilities | 6 | ~1.05m people |
| State rate range | 0.11 – 3.12 | Jigawa – Benue |
| LGA rate (median / p10 / p90) | 1.43 / 0.34 / 3.41 | Strong LGA-level spread |
| LGA rate Gini | 0.497 | vs 0.309 across states |
| Population in dense grid cells | 78.0% | ≥500 people/km² proxy |
| Share of geolocated facilities in dense cells | 82.1% | Urban rate 1.08 vs rural 0.83 |

**Bottom line:** Population and facility counts are moderately correlated across LGAs (Pearson r = 0.57), but facility *rates* are essentially uncorrelated with population (r = −0.07). Supply does not consistently follow where people live.

---

## Charts

### 1. State Availability

![State facility rate](outputs/figures/01_state_facility_rate.png)

Jigawa (0.11), Yobe (0.37), Borno (0.49) and Zamfara (0.55) sit at the bottom; Benue (3.12), Imo (3.00), Abia (2.82) and Ebonyi (2.77) at the top.

### 2. LGA Availability

![LGA facility rate](outputs/figures/02_lga_facility_rate.png)

The LGA picture is much more heterogeneous than the state picture: the 10th–90th percentile range is 0.34–3.41 per 10,000.

### 3. Facility–Population Gap

![Facility-population gap](outputs/figures/03_lga_facility_population_gap.png)

Green means an LGA has a larger share of facilities than of population; red means the reverse. Among LGAs with ≥50,000 people, the most negative gaps include Obia/Akpor (Rivers), Abuja Municipal (FCT), Ado-Odo/Ota (Ogun), Maiduguri (Borno), and Ifo (Ogun).

### 4. Status-Coding Sensitivity

![Status sensitivity](outputs/figures/09_status_sensitivity.png)

Operational-status recording, not just physical supply, drives part of the north–south gradient. State unknown-status share correlates with the functional rate at r = −0.72.

### 5. Regional Disparity

![Zone disparity](outputs/figures/06_zone_disparity.png)

Population-weighted state rates: South East 2.70, North Central 2.13, South West 1.97, South South 1.38, North East 0.77, North West 0.67 per 10,000.

### 6. Urban–Rural

![Urban rural](outputs/figures/07_urban_rural.png)

Dense grid cells hold 82% of geolocated functional facilities but 78% of the population — a modest urban advantage of about 1.08 vs 0.83 facilities per 10,000.

---

## Contributors

- [Ogunrinu Abdulbasit](https://github.com/abdulbasit-ogunrinu)
- [Blueeloop](https://github.com/Blueeloop)

---

## Data and Methods

### Data Sources

| Input | Source | Use |
|---|---|---|
| Health facility points | GRID3 NGA – Health Facilities v4.0 (CIESIN, 2026) | Facility counts, status, type, location |
| Population | WorldPop R2025A constrained counts, 2025, 1 km | Denominators, urban/rural split |
| Boundaries | OCHA COD-AB Nigeria (ADM1/ADM2) | State and LGA polygons |

Detailed source notes, citations, and caveats are in [`data/raw/sources.md`](data/raw/sources.md). Download metadata is in [`data/raw/manifest.json`](data/raw/manifest.json).

### What Was Measured

| Dimension | Measure | Source |
|---|---|---|
| Facility supply | Count of points marked `Functional` | GRID3 NGA Health Facilities v4.0 |
| Demand | Population summed to polygons from 1 km grid | WorldPop R2025A constrained counts, 2025 |
| Geography | ADM1 (37) and ADM2 (774) polygons | OCHA COD-AB Nigeria |
| Availability | Functional facilities ÷ population × 10,000 | Derived |
| Pressure | Population ÷ functional facilities | Derived; undefined for zero-facility LGAs |
| Balance | Facility share − population share (pp) | Derived |
| Urban proxy | 1 km cell density ≥500 people/km² (≥1,000 sensitivity) | Derived from WorldPop |

### Key Data Decisions

- **Strict functional definition.** 35,434 records are `Functional`; 34,496 are `Unknown`/blank and 303 are `Not-Functional` or `Closed`. Unknown-status records are excluded from headline rates but used in the sensitivity scenario.
- **Missing coordinates retained.** 11,706 records have no coordinates. They are still counted by state/LGA using GRID3's own `state_standard`/`lga_standard` attributes; only geolocated records enter point maps and the urban/rural split.
- **Administrative matching.** 58,491 records assigned by point-in-polygon, 10,880 by normalised name, 575 by fuzzy name match; 286 functional records remain unassigned to an LGA.
- **Boundary disagreement.** 981 geolocated records have a GRID3 state attribute that differs from the COD-AB polygon; point-in-polygon wins.
- **No travel time.** These indicators measure *availability*, not accessibility. Roads, terrain, opening hours, staffing and capacity are outside the scope.

---

## Priority Areas

The composite ranking (low rate + high population per facility + negative gap + population size, LGAs ≥50,000 people) puts **Obia/Akpor (Rivers), Nasarawa (Kano), Kafin Hausa (Jigawa), Maiduguri (Borno), Darazo (Bauchi)** and **Fune (Yobe)** at the top for further investigation. Six zero-facility LGAs — all in Jigawa — are listed separately in the report because their population-per-facility ratios are undefined.

For the full priority table and interpretation, see [`outputs/report.md`](outputs/report.md) and [`outputs/tables/priority_lgas.csv`](outputs/tables/priority_lgas.csv).

---

## Outputs

| Path | Contents |
|---|---|
| `outputs/dashboard.html` | Self-contained HTML dashboard with embedded charts |
| `outputs/report.md` | Full analytical report with tables and interpretation |
| `outputs/figures/*.png` | Nine Matplotlib charts |
| `outputs/maps/*.html` | Interactive Leaflet state and LGA maps (LGA map includes facility points) |
| `outputs/tables/*.csv` | State/LGA summaries, rankings, zone disparity, urban/rural, priority list, sensitivity |
| `outputs/key_facts.json` | Headline numbers used by the report and dashboard |
| `data/processed/` | Cleaned facilities, polygon population tables, data-quality report |
| `data/raw/` | Downloaded snapshots, manifest with checksums, source notes |

---

## Reproducing the Analysis

Requires Python 3.11+ (built on 3.14).

```bash
pip install -r requirements.txt

python src/fetch_data.py       # download GRID3, WorldPop and COD-AB snapshots
python src/build_dataset.py    # clean points, join LGAs, aggregate raster population
python src/analyze.py          # indicators, rankings, disparity and priority tables
python src/make_maps.py        # static figures + interactive maps
python src/report.py           # outputs/report.md
python src/build_dashboard.py  # outputs/dashboard.html
```

Fetch scripts need internet access; all later steps run offline from `data/raw/`. `src/bootstrap.py` transparently works around an Application Control policy on some managed Windows hosts by copying blocked GDAL/Rasterio binaries into the project's `.vendor/` folder; it is a no-op elsewhere.

---

## Limitations

- **Facility completeness and status.** GRID3 describes the facility layer as **non-exhaustive and non-validated**; some listed facilities may be abandoned, and some operating facilities may be missing.
- **Operational status is the dominant uncertainty.** Unknown-status records are heavily concentrated in northern states, so the lowest strict rates should not be read as confirmed physical scarcity without field validation.
- **Different reference periods.** Facilities (2026 release) and population (2025 estimate) refer to different periods.
- **Zero-facility LGAs.** Six LGAs have zero recorded functional facilities; their population-per-facility value is undefined, not infinite.
- **Availability ≠ accessibility.** Distance, travel time, road networks, terrain, opening hours, staffing and facility capacity are not modelled.
- **Facility type not weighted.** A health post and a teaching hospital each count as one facility.
- **Urban proxy.** The urban/rural comparison uses a density proxy and only geolocated facilities in the numerator; it is indicative, not an official urban classification.

---

## References

- Center for Integrated Earth System Information (CIESIN), Columbia University (2026). *GRID3 NGA – Health Facilities v4.0*. https://data.humdata.org/dataset/grid3-nga-health-facilities-v4-0
- WorldPop (R2025A). *Nigeria – Spatial Distribution of Population (2015–2030), constrained counts, 1 km, 2025*. https://data.humdata.org/dataset/worldpop-population-counts-2015-2030-nga
- OCHA. *Nigeria – Subnational Administrative Boundaries (COD-AB)*. https://data.humdata.org/dataset/cod-ab-nga

For exact file URLs, checksums, retrieval times, and indicator definitions, see [`data/raw/manifest.json`](data/raw/manifest.json) and [`data/raw/sources.md`](data/raw/sources.md).
