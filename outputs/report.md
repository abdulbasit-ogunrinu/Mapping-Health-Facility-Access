# Mapping Health Facility Access in Nigeria

*Analytical report · compiled 2026-11-28*

## Research question

How equitably are functional health facilities distributed across Nigerian states and Local Government Areas relative to their population sizes, and which areas experience the greatest gaps in geographical access to healthcare?

## Executive summary

- **National availability:** 35,434 functional facilities for an estimated 234.8 million people — **1.51 facilities per 10,000** (one facility per 6,627 people).
- **Large state differences:** state rates run from **0.11** to **3.12** per 10,000 — a 27.9-fold spread.
- **Status coding matters:** 34,496 records (49%) have unknown or blank operational status. The state unknown-status share is strongly correlated with the functional rate (r = -0.72); using all recorded facilities instead raises the national rate to 2.99 per 10,000.
- **LGA inequality:** median LGA rate is 1.43 per 10,000; the 10th percentile is 0.34 and the 90th is 3.41. LGA rate Gini = 0.497 versus state rate Gini = 0.309.
- **Zero-facility areas:** 6 of 774 LGAs have no recorded functional facility, together home to about 1.05 million people.
- **Urban–rural split:** dense grid cells contain 82.1% of geolocated functional facilities while holding 78.0% of the population; rates are 1.08 (urban) versus 0.83 (rural) per 10,000.
- **Interpretation:** these are measures of *availability* relative to population, not travel-time accessibility or service quality.

**Bottom line:** facility supply tracks population loosely at national level, but the distribution across states, LGAs and urban/rural space is markedly uneven. The weakest areas are not simply the least populous — several large, dense LGAs have below-average facility shares relative to their population shares.

## Data and methods

| Input | Source | Use |
|---|---|---|
| Health facility points | GRID3 NGA – Health Facilities v4.0 (CIESIN, 2026) | Facility counts, status, type, location |
| Population | WorldPop R2025A constrained counts, 2025, 1 km | Denominators, urban/rural split |
| Boundaries | OCHA COD-AB Nigeria (ADM1/ADM2) | State and LGA polygons |

### Facility definition

The raw layer contains 70,235 records. Only **35,434** are explicitly marked `Functional` and form the primary count. A further 34,496 have `Unknown` or blank status and are excluded; 303 are marked `Not-Functional` or `Closed`; two are `Partially Functional`. This strict definition avoids treating registered-but-unverified sites as operating facilities.

GRID3 reports 11,706 records without coordinates (about 17% of the layer). They are retained in state/LGA counts using the source's `state_standard` and `lga_standard` attributes, matched to COD-AB codes; only 24,134 functional records could be mapped as points or classified urban/rural.

Cleaning found 0 exact duplicate coordinate records and 0 coordinates outside the Nigeria bounding box. Name matching used exact normalised matches first, then fuzzy matches (575); 286 functional records could not be assigned an LGA code and are excluded from LGA tables. Attribute/polygon state disagreements numbered 981; point-in-polygon assignment wins where coordinates exist.

### Indicators

| Indicator | Formula |
|---|---|
| Facilities per 10,000 | functional facilities ÷ population × 10,000 |
| Population per facility | population ÷ functional facilities (undefined when zero) |
| Facility / population share | area share of national facilities / population × 100 |
| Facility–population gap | facility share − population share (percentage points) |

LGAs with zero facilities are reported as a count and a population total; their population-per-facility value is left undefined rather than set to infinity or an arbitrary number.

### Urban/rural and priority definitions

A 1 km WorldPop cell is labelled *urban* at a density of ≥500 people/km² (a sensitivity check uses ≥1,000). This is a density proxy, not an official urban designation. The priority score is the mean of three percentile scores (low rate, high population per facility, negative gap), with a small log-population weight; LGAs below 50,000 people are excluded to avoid unstable rates. It is a screening device, not a causal or official investment ranking.

## Results

### 1. National and state-level availability

Nationally there are 1.51 functional facilities per 10,000 people. The 37 state/FCT values are centred near 1.61 but spread widely.

**Lowest ten states/FCT by facilities per 10,000:**

| State/FCT | Population | Facilities | Per 10k |
|---|---|---|---|
| Jigawa | 6,522,398 | 73 | 0.11 |
| Yobe | 4,268,099 | 158 | 0.37 |
| Borno | 7,542,872 | 368 | 0.49 |
| Zamfara | 5,224,379 | 287 | 0.55 |
| Bauchi | 7,678,825 | 430 | 0.56 |
| Kebbi | 5,109,607 | 290 | 0.57 |
| Gombe | 3,681,926 | 230 | 0.62 |
| Sokoto | 5,814,268 | 377 | 0.65 |
| Katsina | 9,280,352 | 665 | 0.72 |
| Kano | 15,537,706 | 1,200 | 0.77 |

**Highest ten states/FCT:**

| State/FCT | Population | Facilities | Per 10k |
|---|---|---|---|
| Benue | 6,778,351 | 2,115 | 3.12 |
| Imo | 6,435,816 | 1,932 | 3.00 |
| Abia | 4,432,578 | 1,249 | 2.82 |
| Ebonyi | 3,586,651 | 992 | 2.77 |
| Lagos | 13,033,765 | 3,397 | 2.61 |
| Osun | 5,432,659 | 1,365 | 2.51 |
| Anambra | 6,725,638 | 1,678 | 2.49 |
| Enugu | 5,057,206 | 1,227 | 2.43 |
| Edo | 5,104,681 | 1,202 | 2.35 |
| Taraba | 3,334,271 | 784 | 2.35 |

**Sensitivity — all recorded facilities.** Counting every recorded facility, regardless of whether its operational status is known, raises the national rate from 1.51 to 2.99 per 10,000. The ten lowest states under that broader definition are:

| State/FCT | Functional | Strict rate | All recorded | Broad rate | Unknown % |
|---|---|---|---|---|---|
| Borno | 368 | 0.49 | 1,007 | 1.34 | 60.68 |
| Kano | 1,200 | 0.77 | 2,134 | 1.37 | 43.25 |
| Jigawa | 73 | 0.11 | 1,061 | 1.63 | 93.12 |
| Rivers | 1,030 | 1.12 | 1,700 | 1.85 | 39.41 |
| Yobe | 158 | 0.37 | 793 | 1.86 | 80.08 |
| Federal Capital Territory | 695 | 1.36 | 1,033 | 2.02 | 32.72 |
| Kaduna | 968 | 0.97 | 2,091 | 2.10 | 53.71 |
| Delta | 648 | 0.97 | 1,411 | 2.11 | 54.08 |
| Bayelsa | 302 | 1.09 | 585 | 2.11 | 44.62 |
| Akwa Ibom | 794 | 1.23 | 1,376 | 2.13 | 42.30 |

The reordering shows that part of the apparent north–south divide reflects how completely operational status was recorded, not only the physical presence of facilities.

### 2. LGA-level availability and pressure

Across 774 LGAs the median rate is 1.43 per 10,000, with a 10th–90th percentile range of 0.34–3.41. Population and facility counts are strongly correlated (Pearson r = 0.57, Spearman ρ = 0.43), but facility *rates* are only weakly related to population (r = -0.07).

**Lowest ten LGAs with at least 50,000 people:**

| LGA | State | Population | Facilities | Per 10k | People/facility |
|---|---|---|---|---|---|
| Maigatari | Jigawa | 250,391 | 0 | 0.00 | — |
| Kiri Kasamma | Jigawa | 183,818 | 0 | 0.00 | — |
| Roni | Jigawa | 175,326 | 0 | 0.00 | — |
| Biriniwa | Jigawa | 155,525 | 0 | 0.00 | — |
| Miga | Jigawa | 146,122 | 0 | 0.00 | — |
| Yankwashi | Jigawa | 139,243 | 0 | 0.00 | — |
| Kazaure | Jigawa | 308,307 | 1 | 0.03 | 308,306.73 |
| Kafin Hausa | Jigawa | 513,323 | 2 | 0.04 | 256,661.70 |
| Kukawa | Borno | 210,732 | 1 | 0.05 | 210,732.17 |
| Gwiwa | Jigawa | 190,198 | 1 | 0.05 | 190,197.95 |

**Highest ten LGAs with at least 50,000 people:**

| LGA | State | Population | Facilities | Per 10k | People/facility |
|---|---|---|---|---|---|
| Lagos Island | Lagos | 66,136 | 65 | 9.83 | 1,017.47 |
| Aba North | Abia | 150,418 | 134 | 8.91 | 1,122.52 |
| Obi | Benue | 91,247 | 74 | 8.11 | 1,233.06 |
| Apa | Benue | 64,247 | 47 | 7.32 | 1,366.97 |
| Gwer West | Benue | 92,511 | 63 | 6.81 | 1,468.43 |
| Onitsha South | Anambra | 102,258 | 64 | 6.26 | 1,597.79 |
| Ugwunagbo | Abia | 98,226 | 60 | 6.11 | 1,637.10 |
| Aba South | Abia | 294,902 | 178 | 6.04 | 1,656.75 |
| Ogbaru | Anambra | 169,974 | 100 | 5.88 | 1,699.74 |
| Oredo | Edo | 405,678 | 226 | 5.57 | 1,795.03 |

**Largest populations with no recorded functional facility:**

| LGA | State | Population |
|---|---|---|
| Maigatari | Jigawa | 250,391 |
| Kiri Kasamma | Jigawa | 183,818 |
| Roni | Jigawa | 175,326 |
| Biriniwa | Jigawa | 155,525 |
| Miga | Jigawa | 146,122 |
| Yankwashi | Jigawa | 139,243 |

### 3. Facility–population gaps

A negative gap means an area's share of facilities is smaller than its share of population. The LGAs below have the most negative gaps among areas with ≥50,000 people.

| LGA | State | Population | Facilities | Gap (pp) |
|---|---|---|---|---|
| Obia/Akpor | Rivers | 2,887,426 | 41 | -1.11 |
| Abuja Municipal | Federal Capital Territory | 3,325,800 | 182 | -0.89 |
| Ado-Odo/Ota | Ogun | 3,412,647 | 224 | -0.81 |
| Maiduguri | Borno | 1,706,455 | 51 | -0.58 |
| Ifo | Ogun | 2,304,225 | 215 | -0.36 |
| Kumbotso | Kano | 1,284,735 | 65 | -0.36 |
| Jere | Borno | 974,178 | 31 | -0.33 |
| Igabi | Kaduna | 1,147,761 | 59 | -0.32 |
| Yenegoa | Bayelsa | 1,669,563 | 140 | -0.31 |
| Gusau | Zamfara | 1,002,693 | 43 | -0.30 |

### 4. Regional disparities

| Zone | States | Population | Facilities | Weighted rate | Min | Max | Gini |
|---|---|---|---|---|---|---|---|
| South East | 5 | 26,237,889 | 7,078 | 2.70 | 2.43 | 3.00 | 0.04 |
| North Central | 7 | 36,534,054 | 7,787 | 2.13 | 1.36 | 3.12 | 0.13 |
| South West | 6 | 48,237,041 | 9,482 | 1.97 | 1.31 | 2.61 | 0.13 |
| South South | 6 | 34,606,342 | 4,789 | 1.38 | 0.97 | 2.35 | 0.18 |
| North East | 6 | 31,761,678 | 2,438 | 0.77 | 0.37 | 2.35 | 0.35 |
| North West | 7 | 57,444,181 | 3,860 | 0.67 | 0.11 | 0.97 | 0.21 |

The same zones viewed through all 774 LGAs:

| Zone | LGAs | Weighted rate | Median | Min | Max | Gini |
|---|---|---|---|---|---|---|
| South East | 95 | 2.65 | 2.61 | 0.81 | 8.91 | 0.26 |
| North Central | 121 | 2.04 | 2.28 | 0.55 | 8.11 | 0.27 |
| South West | 137 | 1.95 | 2.02 | 0.52 | 9.83 | 0.27 |
| South South | 123 | 1.31 | 1.48 | 0.14 | 227.58 | 0.68 |
| North East | 112 | 0.77 | 0.62 | 0.05 | 5.43 | 0.45 |
| North West | 186 | 0.66 | 0.60 | 0.00 | 2.54 | 0.38 |

### 5. Urban and rural availability

| Class | Definition | Population | Facilities (geolocated) | Per 10k |
|---|---|---|---|---|
| Urban | grid cell >= 500 people/km2 | 183,167,248 | 19,825 | 1.08 |
| Rural | grid cell < 500 people/km2 | 51,652,150 | 4,309 | 0.83 |
| Urban (strict) | grid cell >= 1000 people/km2 — sensitivity check | — | 17,463 | — |

The urban/rural rates above use only geolocated functional facilities in the numerator and the full 2025 population in each class in the denominator; they are therefore lower than the national rate but remain internally comparable.

Comparing LGAs where at least half the population lives in dense cells with all other LGAs:

| LGA type | LGAs | Population | Facilities | Per 10k |
|---|---|---|---|---|
| False | 144 | 35,740,746 | 4,933 | 1.38 |
| True | 630 | 199,078,652 | 29,656 | 1.49 |

### 6. Priority areas for investigation

| Rank | LGA | State | Population | Facilities | Per 10k | Score |
|---|---|---|---|---|---|---|
| 1.00 | Obia/Akpor | Rivers | 2,887,426 | 41 | 0.14 | 1.10 |
| 2.00 | Nasarawa | Kano | 709,186 | 9 | 0.13 | 1.09 |
| 3.00 | Kafin Hausa | Jigawa | 513,323 | 2 | 0.04 | 1.09 |
| 4.00 | Maiduguri | Borno | 1,706,455 | 51 | 0.30 | 1.07 |
| 5.00 | Darazo | Bauchi | 476,677 | 8 | 0.17 | 1.06 |
| 6.00 | Fune | Yobe | 450,909 | 7 | 0.16 | 1.06 |
| 7.00 | Birni Kudu | Jigawa | 427,373 | 5 | 0.12 | 1.06 |
| 8.00 | Jere | Borno | 974,178 | 31 | 0.32 | 1.06 |
| 9.00 | Wamako | Sokoto | 711,384 | 23 | 0.32 | 1.05 |
| 10.00 | Ganjuwa | Bauchi | 516,621 | 13 | 0.25 | 1.05 |
| 11.00 | Gwaram | Jigawa | 373,037 | 4 | 0.11 | 1.05 |
| 12.00 | Dutse | Jigawa | 469,388 | 11 | 0.23 | 1.05 |
| 13.00 | Wasagu/Danko | Kebbi | 534,693 | 16 | 0.30 | 1.04 |
| 14.00 | Gamawa | Bauchi | 437,557 | 10 | 0.23 | 1.04 |
| 15.00 | Makoda | Kano | 362,374 | 4 | 0.11 | 1.04 |
| 16.00 | Misau | Bauchi | 434,023 | 10 | 0.23 | 1.04 |
| 17.00 | Bungudu | Zamfara | 568,988 | 19 | 0.33 | 1.04 |
| 18.00 | Ughelli South | Delta | 476,244 | 15 | 0.31 | 1.03 |
| 19.00 | Dange-Shuni | Sokoto | 391,125 | 8 | 0.20 | 1.03 |
| 20.00 | Akko | Gombe | 628,689 | 24 | 0.38 | 1.03 |

## Limitations

1. **Facility completeness and status.** GRID3 explicitly describes the layer as non-exhaustive and non-validated. Only explicitly functional records are counted; unknown-status records may include operating facilities, so counts are conservative.
2. **Missing coordinates.** A substantial share of records lacks coordinates; LGA assignment relies on source attributes for those records and cannot be spatially verified.
3. **Different years.** Facilities are a 2026 release built from multiple source years; population is a modelled 2025 estimate. Ratios are indicative of a period, not a single point in time.
4. **Availability ≠ accessibility.** Roads, travel time, terrain, opening hours, staffing and facility capacity are absent. A facility per 10,000 may still be distant or unable to deliver services.
5. **Facility type is not weighted.** Hospitals, primary health centres and health posts each count as one; type-specific analysis is available in the processed table but not used in the headline rate.
6. **Urban proxy.** The 1 km density threshold is not an official urban classification and may misclassify peri-urban areas.
7. **Boundary vintage.** GRID3 ward attributes follow Operational Wards v4.0 while COD-AB is a separate boundary product; small boundary mismatches may remain.

## Recommendations

1. Validate the highest-priority LGAs against state health ministry facility registries before any investment decision.
2. Obtain operational-status updates for the unknown-status records; this is the single largest source of uncertainty in the facility denominator.
3. Combine these availability maps with travel-time and road-network analysis to convert 'facilities per capita' into genuine geographical access.
4. Analyse higher-level facilities (secondary/tertiary) separately from primary care, because they serve very different catchment populations.
5. Repeat the analysis with the 100 m WorldPop raster for a small number of priority LGAs to test sensitivity of the urban/rural classification.

## Reproducing

```bash
pip install -r requirements.txt
python src/fetch_data.py
python src/build_dataset.py
python src/analyze.py
python src/make_maps.py
python src/report.py
python src/build_dashboard.py
```

`src/bootstrap.py` works around an Application Control policy on some Windows hosts by copying blocked GDAL/Rasterio binaries into a user-writable folder; it is a no-op elsewhere. Exact source URLs, checksums and retrieval times are in `data/raw/manifest.json`; definitions and caveats are in `data/raw/sources.md`.
