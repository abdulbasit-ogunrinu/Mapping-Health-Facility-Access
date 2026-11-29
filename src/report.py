"""Generate the analytical report from the processed tables.

Run: python src/report.py
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

from config import OUTPUTS, TABLES


INTEGER_COLUMNS = {
    "population", "functional_facilities", "all_recorded_facilities", "facilities",
    "areas", "lgas", "unknown_status_facilities", "functional_facilities_geolocated",
}


def markdown_table(frame: pd.DataFrame, columns: list[str], headers: list[str], limit: int | None = None) -> str:
    selected = frame if limit is None else frame.head(limit)
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for _, row in selected.iterrows():
        cells = []
        for column in columns:
            value = row[column]
            if isinstance(value, float):
                if column in INTEGER_COLUMNS:
                    cells.append(f"{value:,.0f}" if pd.notna(value) else "—")
                else:
                    cells.append(f"{value:,.2f}" if pd.notna(value) else "—")
            elif isinstance(value, (int,)) and not isinstance(value, bool):
                cells.append(f"{value:,}")
            else:
                cells.append(str(value) if pd.notna(value) else "—")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    facts = json.loads((OUTPUTS / "key_facts.json").read_text(encoding="utf-8"))
    quality = facts["quality"]
    state = pd.read_csv(TABLES / "state_summary.csv").sort_values("facilities_per_10000")
    lga = pd.read_csv(TABLES / "lga_summary.csv")
    rankings = pd.read_csv(TABLES / "rankings.csv")
    zone_state = pd.read_csv(TABLES / "zone_state_disparity.csv")
    zone_lga = pd.read_csv(TABLES / "zone_lga_disparity.csv")
    priority = pd.read_csv(TABLES / "priority_lgas.csv")
    urban = pd.read_csv(TABLES / "urban_rural_comparison.csv")
    urban_lga = pd.read_csv(TABLES / "urban_dominated_lga_summary.csv")
    sensitivity = pd.read_csv(TABLES / "sensitivity_all_recorded.csv")
    stats = facts["statistics"]

    state_low = state.head(10)
    state_high = state.tail(10).sort_values("facilities_per_10000", ascending=False)
    lga_valid = lga.loc[lga["population"] >= 50_000].copy()
    lga_low = lga_valid.nsmallest(10, "facilities_per_10000")
    lga_high = lga_valid.nlargest(10, "facilities_per_10000")
    lga_worst_gap = lga_valid.nsmallest(10, "facility_population_gap_pp")
    zero_lgas = lga.loc[lga["zero_facility_area"]].nlargest(10, "population")

    lines = [
        "# Mapping Health Facility Access in Nigeria",
        "",
        f"*Analytical report · compiled {date.today().isoformat()}*",
        "",
        "## Research question",
        "",
        "How equitably are functional health facilities distributed across Nigerian states and "
        "Local Government Areas relative to their population sizes, and which areas experience "
        "the greatest gaps in geographical access to healthcare?",
        "",
        "## Executive summary",
        "",
        f"- **National availability:** {facts['functional_facilities']:,} functional facilities for "
        f"an estimated {facts['population_2025_worldpop']/1e6:.1f} million people — "
        f"**{facts['national_facilities_per_10000']:.2f} facilities per 10,000** "
        f"(one facility per {facts['national_population_per_facility']:,.0f} people).",
        f"- **Large state differences:** state rates run from "
        f"**{facts['state_rate_min']:.2f}** to **{facts['state_rate_max']:.2f}** per 10,000 — "
        f"a {facts['state_rate_max']/facts['state_rate_min']:.1f}-fold spread.",
        f"- **Status coding matters:** {quality['unknown_or_blank_status_records']:,} records "
        f"({quality['unknown_or_blank_status_records']/quality['facility_records_raw']*100:.0f}%) "
        "have unknown or blank operational status. The state unknown-status share is strongly "
        f"correlated with the functional rate (r = "
        f"{facts['state_unknown_share_vs_functional_rate_correlation']:.2f}); using all recorded "
        f"facilities instead raises the national rate to "
        f"{facts['national_all_recorded_per_10000']:.2f} per 10,000.",
        f"- **LGA inequality:** median LGA rate is {facts['lga_rate_median']:.2f} per 10,000; "
        f"the 10th percentile is {facts['lga_rate_p10']:.2f} and the 90th is "
        f"{facts['lga_rate_p90']:.2f}. LGA rate Gini = {stats['gini_lga_rate']:.3f} versus "
        f"state rate Gini = {stats['gini_state_rate']:.3f}.",
        f"- **Zero-facility areas:** {facts['zero_facility_lgas']} of 774 LGAs have no recorded "
        f"functional facility, together home to about "
        f"{facts['zero_facility_lga_population']/1e6:.2f} million people.",
        f"- **Urban–rural split:** dense grid cells contain "
        f"{facts['urban_facility_share_geolocated']:.1f}% of geolocated functional facilities while "
        f"holding {facts['urban_population_share']:.1f}% of the population; rates are "
        f"{facts['urban_rate']:.2f} (urban) versus {facts['rural_rate']:.2f} (rural) per 10,000.",
        "- **Interpretation:** these are measures of *availability* relative to population, "
        "not travel-time accessibility or service quality.",
        "",
        "**Bottom line:** facility supply tracks population loosely at national level, but the "
        "distribution across states, LGAs and urban/rural space is markedly uneven. The weakest "
        "areas are not simply the least populous — several large, dense LGAs have below-average "
        "facility shares relative to their population shares.",
        "",
        "## Data and methods",
        "",
        "| Input | Source | Use |",
        "|---|---|---|",
        "| Health facility points | GRID3 NGA – Health Facilities v4.0 (CIESIN, 2026) | Facility counts, status, type, location |",
        "| Population | WorldPop R2025A constrained counts, 2025, 1 km | Denominators, urban/rural split |",
        "| Boundaries | OCHA COD-AB Nigeria (ADM1/ADM2) | State and LGA polygons |",
        "",
        "### Facility definition",
        "",
        f"The raw layer contains {quality['facility_records_raw']:,} records. Only "
        f"**{quality['functional_records']:,}** are explicitly marked `Functional` and form the "
        "primary count. A further "
        f"{quality['unknown_or_blank_status_records']:,} have `Unknown` or blank status and are "
        f"excluded; {quality['nonfunctional_or_closed_records']:,} are marked `Not-Functional` or "
        "`Closed`; two are `Partially Functional`. This strict definition avoids treating "
        "registered-but-unverified sites as operating facilities.",
        "",
        f"GRID3 reports {quality['records_missing_coordinates']:,} records without coordinates "
        "(about 17% of the layer). They are retained in state/LGA counts using the source's "
        "`state_standard` and `lga_standard` attributes, matched to COD-AB codes; only "
        f"{quality['functional_records_with_coordinates']:,} functional records could be mapped as "
        "points or classified urban/rural.",
        "",
        f"Cleaning found {quality['exact_duplicate_coordinate_records']:,} exact duplicate "
        f"coordinate records and {quality['coordinates_outside_nigeria_bbox']:,} coordinates "
        f"outside the Nigeria bounding box. Name matching used exact normalised matches first, "
        f"then fuzzy matches ({quality['fuzzy_name_matches']:,}); "
        f"{quality['functional_unassigned_to_lga']:,} functional records could not be assigned an "
        "LGA code and are excluded from LGA tables. "
        f"Attribute/polygon state disagreements numbered "
        f"{quality['state_attribute_vs_polygon_mismatches']:,}; point-in-polygon assignment wins "
        "where coordinates exist.",
        "",
        "### Indicators",
        "",
        "| Indicator | Formula |",
        "|---|---|",
        "| Facilities per 10,000 | functional facilities ÷ population × 10,000 |",
        "| Population per facility | population ÷ functional facilities (undefined when zero) |",
        "| Facility / population share | area share of national facilities / population × 100 |",
        "| Facility–population gap | facility share − population share (percentage points) |",
        "",
        "LGAs with zero facilities are reported as a count and a population total; their "
        "population-per-facility value is left undefined rather than set to infinity or an "
        "arbitrary number.",
        "",
        "### Urban/rural and priority definitions",
        "",
        "A 1 km WorldPop cell is labelled *urban* at a density of ≥500 people/km² (a sensitivity "
        "check uses ≥1,000). This is a density proxy, not an official urban designation. The "
        "priority score is the mean of three percentile scores (low rate, high population per "
        "facility, negative gap), with a small log-population weight; LGAs below 50,000 people "
        "are excluded to avoid unstable rates. It is a screening device, not a causal or "
        "official investment ranking.",
        "",
        "## Results",
        "",
        "### 1. National and state-level availability",
        "",
        f"Nationally there are {facts['national_facilities_per_10000']:.2f} functional facilities "
        f"per 10,000 people. The 37 state/FCT values are centred near "
        f"{state['facilities_per_10000'].median():.2f} but spread widely.",
        "",
        "**Lowest ten states/FCT by facilities per 10,000:**",
        "",
        markdown_table(state_low, ["name", "population", "functional_facilities", "facilities_per_10000"],
                       ["State/FCT", "Population", "Facilities", "Per 10k"]),
        "",
        "**Highest ten states/FCT:**",
        "",
        markdown_table(state_high, ["name", "population", "functional_facilities", "facilities_per_10000"],
                       ["State/FCT", "Population", "Facilities", "Per 10k"]),
        "",
        "**Sensitivity — all recorded facilities.** Counting every recorded facility, regardless "
        "of whether its operational status is known, raises the national rate from "
        f"{facts['national_facilities_per_10000']:.2f} to "
        f"{facts['national_all_recorded_per_10000']:.2f} per 10,000. The ten lowest states under "
        "that broader definition are:",
        "",
        markdown_table(sensitivity, ["name", "functional_facilities", "facilities_per_10000",
                                     "all_recorded_facilities", "all_recorded_per_10000",
                                     "unknown_status_share"],
                       ["State/FCT", "Functional", "Strict rate", "All recorded", "Broad rate", "Unknown %"], 10),
        "",
        "The reordering shows that part of the apparent north–south divide reflects how completely "
        "operational status was recorded, not only the physical presence of facilities.",
        "",
        "### 2. LGA-level availability and pressure",
        "",
        f"Across 774 LGAs the median rate is {facts['lga_rate_median']:.2f} per 10,000, with a "
        f"10th–90th percentile range of {facts['lga_rate_p10']:.2f}–"
        f"{facts['lga_rate_p90']:.2f}. Population and facility counts are strongly correlated "
        f"(Pearson r = {stats['lga_pearson_population_vs_facilities']:.2f}, Spearman ρ = "
        f"{stats['lga_spearman_population_vs_facilities']:.2f}), but facility *rates* are only "
        f"weakly related to population (r = {stats['lga_pearson_population_vs_rate']:.2f}).",
        "",
        "**Lowest ten LGAs with at least 50,000 people:**",
        "",
        markdown_table(lga_low, ["lga_name", "state_name", "population", "functional_facilities",
                                 "facilities_per_10000", "population_per_facility"],
                       ["LGA", "State", "Population", "Facilities", "Per 10k", "People/facility"]),
        "",
        "**Highest ten LGAs with at least 50,000 people:**",
        "",
        markdown_table(lga_high, ["lga_name", "state_name", "population", "functional_facilities",
                                  "facilities_per_10000", "population_per_facility"],
                       ["LGA", "State", "Population", "Facilities", "Per 10k", "People/facility"]),
        "",
        "**Largest populations with no recorded functional facility:**",
        "",
        markdown_table(zero_lgas, ["lga_name", "state_name", "population"],
                       ["LGA", "State", "Population"]),
        "",
        "### 3. Facility–population gaps",
        "",
        "A negative gap means an area's share of facilities is smaller than its share of "
        "population. The LGAs below have the most negative gaps among areas with ≥50,000 people.",
        "",
        markdown_table(lga_worst_gap, ["lga_name", "state_name", "population", "functional_facilities",
                                       "facility_population_gap_pp"],
                       ["LGA", "State", "Population", "Facilities", "Gap (pp)"]),
        "",
        "### 4. Regional disparities",
        "",
        markdown_table(zone_state, ["zone", "areas", "population", "facilities",
                                    "population_weighted_rate", "min_rate", "max_rate", "gini"],
                       ["Zone", "States", "Population", "Facilities", "Weighted rate", "Min", "Max", "Gini"]),
        "",
        "The same zones viewed through all 774 LGAs:",
        "",
        markdown_table(zone_lga, ["zone", "areas", "population_weighted_rate", "median_rate",
                                  "min_rate", "max_rate", "gini"],
                       ["Zone", "LGAs", "Weighted rate", "Median", "Min", "Max", "Gini"]),
        "",
        "### 5. Urban and rural availability",
        "",
        markdown_table(urban, ["area_class", "definition", "population",
                               "functional_facilities_geolocated", "facilities_per_10000"],
                       ["Class", "Definition", "Population", "Facilities (geolocated)", "Per 10k"]),
        "",
        "The urban/rural rates above use only geolocated functional facilities in the numerator "
        "and the full 2025 population in each class in the denominator; they are therefore lower "
        "than the national rate but remain internally comparable.",
        "",
        "Comparing LGAs where at least half the population lives in dense cells with all other "
        "LGAs:",
        "",
        markdown_table(urban_lga, ["urban_dominated", "lgas", "population",
                                   "functional_facilities", "facilities_per_10000"],
                       ["LGA type", "LGAs", "Population", "Facilities", "Per 10k"]),
        "",
        "### 6. Priority areas for investigation",
        "",
        markdown_table(priority, ["priority_rank", "name", "state_name", "population",
                                  "functional_facilities", "facilities_per_10000", "priority_score"],
                       ["Rank", "LGA", "State", "Population", "Facilities", "Per 10k", "Score"], 20),
        "",
        "## Limitations",
        "",
        "1. **Facility completeness and status.** GRID3 explicitly describes the layer as "
        "non-exhaustive and non-validated. Only explicitly functional records are counted; "
        "unknown-status records may include operating facilities, so counts are conservative.",
        "2. **Missing coordinates.** A substantial share of records lacks coordinates; LGA "
        "assignment relies on source attributes for those records and cannot be spatially "
        "verified.",
        "3. **Different years.** Facilities are a 2026 release built from multiple source years; "
        "population is a modelled 2025 estimate. Ratios are indicative of a period, not a single "
        "point in time.",
        "4. **Availability ≠ accessibility.** Roads, travel time, terrain, opening hours, "
        "staffing and facility capacity are absent. A facility per 10,000 may still be distant "
        "or unable to deliver services.",
        "5. **Facility type is not weighted.** Hospitals, primary health centres and health posts "
        "each count as one; type-specific analysis is available in the processed table but not "
        "used in the headline rate.",
        "6. **Urban proxy.** The 1 km density threshold is not an official urban classification "
        "and may misclassify peri-urban areas.",
        "7. **Boundary vintage.** GRID3 ward attributes follow Operational Wards v4.0 while COD-AB "
        "is a separate boundary product; small boundary mismatches may remain.",
        "",
        "## Recommendations",
        "",
        "1. Validate the highest-priority LGAs against state health ministry facility registries "
        "before any investment decision.",
        "2. Obtain operational-status updates for the unknown-status records; this is the single "
        "largest source of uncertainty in the facility denominator.",
        "3. Combine these availability maps with travel-time and road-network analysis to convert "
        "'facilities per capita' into genuine geographical access.",
        "4. Analyse higher-level facilities (secondary/tertiary) separately from primary care, "
        "because they serve very different catchment populations.",
        "5. Repeat the analysis with the 100 m WorldPop raster for a small number of priority "
        "LGAs to test sensitivity of the urban/rural classification.",
        "",
        "## Reproducing",
        "",
        "```bash",
        "pip install -r requirements.txt",
        "python src/fetch_data.py",
        "python src/build_dataset.py",
        "python src/analyze.py",
        "python src/make_maps.py",
        "python src/report.py",
        "python src/build_dashboard.py",
        "```",
        "",
        "`src/bootstrap.py` works around an Application Control policy on some Windows hosts by "
        "copying blocked GDAL/Rasterio binaries into a user-writable folder; it is a no-op "
        "elsewhere. Exact source URLs, checksums and retrieval times are in "
        "`data/raw/manifest.json`; definitions and caveats are in `data/raw/sources.md`.",
        "",
    ]
    destination = OUTPUTS / "report.md"
    destination.write_text("\n".join(lines), encoding="utf-8")
    print(f"report written to {destination} ({destination.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
