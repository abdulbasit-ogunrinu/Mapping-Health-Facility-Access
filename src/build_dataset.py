"""Clean facility points, assign administrative codes and aggregate population.

Run: python src/build_dataset.py
"""

from __future__ import annotations

import difflib
import json
import re
from collections import Counter

import bootstrap  # noqa: F401  - must precede geospatial imports on locked-down hosts

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point

from config import (
    FACILITY_FILE,
    GEOPOLITICAL_ZONES,
    POP_FILE,
    PROCESSED,
    STATE_NAME_ALIASES,
)
from geo import (
    load_admin0,
    load_admin_boundaries,
    population_density_at_points,
    standardise_admin_names,
    zonal_population,
)

URBAN_THRESHOLD = 500
URBAN_THRESHOLD_HIGH = 1000


def log(message: str) -> None:
    print(message, flush=True)


def canonical_state(name: object) -> str:
    text = str(name).strip()
    return STATE_NAME_ALIASES.get(text, text)


def zone_for(state: str) -> str:
    for zone, states in GEOPOLITICAL_ZONES.items():
        if state in states:
            return zone
    return "Unknown"


def normalise_name(value: object) -> str:
    text = str(value).lower()
    text = re.sub(r"\b(local government|lga|area council)\b", " ", text)
    return re.sub(r"[^a-z0-9]", "", text).strip()


def main() -> None:
    log("stage: load boundaries")
    admin1, admin2 = load_admin_boundaries()
    admin1 = standardise_admin_names(admin1, 1)
    admin2 = standardise_admin_names(admin2, 2)
    admin1["name"] = admin1["name"].map(canonical_state)
    admin2["state_name"] = admin2["parent_pcode"].map(
        admin1.set_index("pcode")["name"].to_dict()
    )
    admin2["zone"] = admin2["state_name"].map(zone_for)
    admin1["zone"] = admin1["name"].map(zone_for)

    state_by_name = dict(zip(admin1["name"], admin1["pcode"]))
    state_by_pcode = dict(zip(admin1["pcode"], admin1["name"]))

    # ---- Facility cleaning -------------------------------------------------
    log("stage: read facility geopackage")
    facilities = gpd.read_file(FACILITY_FILE)
    raw_records = len(facilities)
    status = facilities["functional"].fillna("").astype(str).str.strip()
    facilities["functional_status"] = status
    facilities["is_functional"] = status.eq("Functional")
    facilities["is_partially_functional"] = status.eq("Partially Functional")
    facilities["is_nonfunctional"] = status.isin(["Not-Functional", "Closed"])
    facilities["status_unknown"] = status.isin(["Unknown", ""])

    latitude = pd.to_numeric(facilities["latitude"], errors="coerce")
    longitude = pd.to_numeric(facilities["longitude"], errors="coerce")
    in_nigeria_box = latitude.between(3.5, 15.5) & longitude.between(1.5, 16.5)
    has_coords = latitude.notna() & longitude.notna() & in_nigeria_box
    facilities["latitude"] = latitude
    facilities["longitude"] = longitude
    facilities["has_coords"] = has_coords
    outside_box = (
        (latitude.notna() & longitude.notna()) & ~in_nigeria_box
    ).sum()

    exact_duplicates = facilities.loc[has_coords].duplicated(
        subset=["facility_name", "latitude", "longitude", "state_standard", "lga_standard"]
    )
    duplicate_count = int(exact_duplicates.sum())

    points = gpd.GeoDataFrame(
        facilities.loc[has_coords].copy(),
        geometry=[Point(xy) for xy in zip(longitude[has_coords], latitude[has_coords])],
        crs="EPSG:4326",
    )
    points = points.loc[~exact_duplicates].copy()

    log("stage: facilities cleaned")

    # ---- Administrative assignment ---------------------------------------
    lga_columns = admin2[["pcode", "name", "parent_pcode", "geometry"]].rename(
        columns={"pcode": "lga_pcode", "name": "lga_name", "parent_pcode": "state_pcode"}
    )
    log("stage: point-in-polygon join")
    joined = gpd.sjoin(points, lga_columns, how="left", predicate="within")
    log("stage: sjoin returned")
    joined = joined[~joined.index.duplicated(keep="first")]
    log("stage: joined deduplicated")

    assignment = pd.Series("unassigned", index=facilities.index, dtype=object)
    state_pcode = pd.Series(pd.NA, index=facilities.index, dtype=object)
    lga_pcode = pd.Series(pd.NA, index=facilities.index, dtype=object)
    lga_name = pd.Series(pd.NA, index=facilities.index, dtype=object)

    # Attribute fallback for all records, including those without coordinates.
    # Vectorised merge avoids the quadratic behaviour of per-row pandas assignment.
    raw_state = facilities["state_standard"].map(canonical_state)
    state_pcode = raw_state.map(state_by_name).astype(object)
    attribute_lga = facilities["lga_standard"]
    lookup = admin2.assign(norm_name=admin2["name"].map(normalise_name))[
        ["parent_pcode", "norm_name", "pcode", "name"]
    ].rename(columns={"norm_name": "lga_norm", "pcode": "matched_pcode", "name": "matched_name"})
    left = pd.DataFrame(
        {
            "row": np.arange(len(facilities)),
            "state_pcode": state_pcode.to_numpy(),
            "lga_norm": attribute_lga.map(normalise_name).to_numpy(),
        }
    )
    matched = left.merge(
        lookup, left_on=["state_pcode", "lga_norm"],
        right_on=["parent_pcode", "lga_norm"], how="left",
    )
    hit = matched["matched_pcode"].notna().to_numpy()
    rows = matched.loc[hit, "row"].to_numpy()
    lga_pcode.iloc[rows] = matched.loc[hit, "matched_pcode"].to_numpy()
    lga_name.iloc[rows] = matched.loc[hit, "matched_name"].to_numpy()
    assignment.iloc[rows] = "name_match"

    log("stage: attribute assignment done")
    # Point-in-polygon assignment takes precedence and is checked against attributes.
    point_hit = joined["lga_pcode"].notna().to_numpy()
    rows = joined.index.to_numpy()[point_hit]
    state_pcode.iloc[rows] = joined.loc[point_hit, "state_pcode"].to_numpy()
    lga_pcode.iloc[rows] = joined.loc[point_hit, "lga_pcode"].to_numpy()
    lga_name.iloc[rows] = joined.loc[point_hit, "lga_name"].to_numpy()
    assignment.iloc[rows] = "point_in_polygon"

    log("stage: point-in-polygon assignment done")
    # Fuzzy fallback for names that differ in punctuation/spelling.
    fuzzy_lists = {
        code: group["name"].tolist() for code, group in admin2.groupby("parent_pcode")
    }
    fuzzy_names = {
        code: [normalise_name(name) for name in names] for code, names in fuzzy_lists.items()
    }
    fuzzy_matches = 0
    for index in facilities.index[
        assignment.eq("unassigned") & lga_pcode.isna() & state_pcode.notna()
    ]:
        code = state_pcode.iloc[index]
        if pd.isna(code):
            continue
        target = normalise_name(attribute_lga.iloc[index])
        names = fuzzy_names.get(code, [])
        close = difflib.get_close_matches(target, names, n=1, cutoff=0.82)
        if close:
            position = names.index(close[0])
            lga_pcode.iloc[index] = fuzzy_lists[code][position]
            lga_name.iloc[index] = fuzzy_lists[code][position]
            assignment.iloc[index] = "fuzzy_name_match"
            fuzzy_matches += 1

    facilities["state_pcode"] = state_pcode
    facilities["state_name"] = state_pcode.map(state_by_pcode)
    facilities["zone"] = facilities["state_name"].map(zone_for)
    facilities["lga_pcode"] = lga_pcode
    facilities["lga_name"] = lga_name
    facilities["assignment_method"] = assignment

    # Mismatches between the GRID3 attribute state and the polygon state.
    attribute_state_pcode = raw_state.map(state_by_name)
    state_mismatch = int(
        (
            facilities["has_coords"]
            & facilities["state_pcode"].notna()
            & attribute_state_pcode.notna()
            & (facilities["state_pcode"] != attribute_state_pcode)
        ).sum()
    )

    log("stage: name matching done")
    # ---- Urban / rural classification at grid-cell level ------------------
    density = np.full(len(facilities), np.nan)
    if has_coords.any():
        geo_for_raster = gpd.GeoDataFrame(
            facilities.loc[has_coords].copy(),
            geometry=[Point(xy) for xy in zip(longitude[has_coords], latitude[has_coords])],
            crs="EPSG:4326",
        )
        density[has_coords.to_numpy()] = population_density_at_points(
            geo_for_raster, POP_FILE
        )
    facilities["cell_density"] = density
    facilities["urban_cell_500"] = density >= URBAN_THRESHOLD
    facilities["urban_cell_1000"] = density >= URBAN_THRESHOLD_HIGH

    log("stage: urban classification done")
    # ---- Population by polygon --------------------------------------------
    admin1 = zonal_population(admin1, POP_FILE, URBAN_THRESHOLD)
    admin2 = zonal_population(admin2, POP_FILE, URBAN_THRESHOLD)
    admin1_strict = zonal_population(admin1, POP_FILE, URBAN_THRESHOLD_HIGH)
    admin2_strict = zonal_population(admin2, POP_FILE, URBAN_THRESHOLD_HIGH)
    admin1["urban1000_population"] = admin1_strict["urban_population"]
    admin2["urban1000_population"] = admin2_strict["urban_population"]

    log("stage: population aggregation done")
    # ---- Persist -----------------------------------------------------------
    clean_columns = [
        "unique_id", "facility_name", "facility_level", "facility_type",
        "functional_status", "is_functional", "is_partially_functional",
        "is_nonfunctional", "status_unknown",
        "state_name", "state_pcode", "zone", "lga_name", "lga_pcode",
        "assignment_method", "latitude", "longitude", "has_coords",
        "cell_density", "urban_cell_500", "urban_cell_1000",
    ]
    log("stage: writing outputs")
    facilities[clean_columns].to_csv(PROCESSED / "facilities_clean.csv", index=False)

    mapped_points = facilities.loc[
        facilities["has_coords"] & facilities["is_functional"],
        ["unique_id", "facility_name", "facility_level", "facility_type",
         "state_name", "lga_name", "lga_pcode", "urban_cell_500", "geometry"],
    ].copy()
    if "geometry" not in mapped_points.columns:
        mapped_points = gpd.GeoDataFrame(
            mapped_points,
            geometry=[Point(xy) for xy in zip(
                facilities.loc[mapped_points.index, "longitude"],
                facilities.loc[mapped_points.index, "latitude"],
            )],
            crs="EPSG:4326",
        )
    mapped_points.to_file(PROCESSED / "functional_facilities.geojson", driver="GeoJSON")

    for name, frame in (("admin1", admin1), ("admin2", admin2)):
        frame.to_csv(PROCESSED / f"{name}_population.csv", index=False)
        frame.to_file(PROCESSED / f"{name}_boundaries.geojson", driver="GeoJSON")

    quality = {
        "facility_records_raw": raw_records,
        "facility_records_after_exact_deduplication": raw_records - duplicate_count,
        "exact_duplicate_coordinate_records": duplicate_count,
        "records_missing_coordinates": int((~has_coords).sum()),
        "coordinates_outside_nigeria_bbox": int(outside_box),
        "functional_records": int(facilities["is_functional"].sum()),
        "functional_records_with_coordinates": int(
            (facilities["is_functional"] & facilities["has_coords"]).sum()
        ),
        "partially_functional_records": int(facilities["is_partially_functional"].sum()),
        "nonfunctional_or_closed_records": int(facilities["is_nonfunctional"].sum()),
        "unknown_or_blank_status_records": int(facilities["status_unknown"].sum()),
        "fuzzy_name_matches": fuzzy_matches,
        "state_attribute_vs_polygon_mismatches": state_mismatch,
        "assignment_methods": dict(Counter(facilities["assignment_method"])),
        "functional_unassigned_to_lga": int(
            (facilities["is_functional"] & facilities["lga_pcode"].isna()).sum()
        ),
        "population_2025_admin1_sum": float(admin1["population"].sum()),
        "population_2025_admin2_sum": float(admin2["population"].sum()),
        "lga_count": int(len(admin2)),
        "state_count": int(len(admin1)),
        "urban_threshold_people_per_km2": URBAN_THRESHOLD,
        "urban_sensitivity_threshold_people_per_km2": URBAN_THRESHOLD_HIGH,
    }
    (PROCESSED / "data_quality.json").write_text(
        json.dumps(quality, indent=2), encoding="utf-8"
    )
    print(json.dumps(quality, indent=2))


if __name__ == "__main__":
    main()
