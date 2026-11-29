"""Build state, LGA, zone and urban/rural analytical tables.

Run: python src/analyze.py
"""

from __future__ import annotations

import json

import bootstrap  # noqa: F401

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from config import OUTPUTS, PROCESSED, TABLES
from indicators import add_indicators, add_urban_indicators, disparity_summary, priority_score, gini


def _counts(facilities: pd.DataFrame, key: str) -> pd.DataFrame:
    functional = facilities.loc[facilities["is_functional"]]
    grouped = functional.groupby(key, dropna=False)
    out = grouped.size().rename("functional_facilities").to_frame()
    out["all_recorded_facilities"] = facilities.groupby(key, dropna=False).size()
    out["unknown_status_facilities"] = (
        facilities.loc[facilities["status_unknown"]].groupby(key, dropna=False).size()
    )
    out["nonfunctional_facilities"] = (
        facilities.loc[facilities["is_nonfunctional"]].groupby(key, dropna=False).size()
    )
    out["primary_level_facilities"] = (
        functional.loc[functional["facility_level"].eq("Primary")]
        .groupby(key, dropna=False).size()
    )
    out["secondary_plus_facilities"] = (
        functional.loc[functional["facility_level"].isin(["Secondary", "Tertiary"])]
        .groupby(key, dropna=False).size()
    )
    out["hospital_type_facilities"] = (
        functional.loc[functional["facility_type"].fillna("").str.contains("Hospital", case=False)]
        .groupby(key, dropna=False).size()
    )
    return out.fillna(0).astype(int)


def _urban_counts(facilities: pd.DataFrame, key: str, urban_col: str = "urban_cell_500") -> pd.DataFrame:
    geolocated = facilities.loc[
        facilities["is_functional"] & facilities["has_coords"] & facilities[key].notna()
    ]
    counts = (
        geolocated.groupby([key, urban_col], dropna=False).size()
        .unstack(fill_value=0)
        .reindex(columns=[True, False], fill_value=0)
    )
    counts.columns = ["urban_facilities", "rural_facilities"]
    return counts


def _rank_table(frame: pd.DataFrame, level: str, metric: str, ascending: bool, n: int = 10) -> pd.DataFrame:
    ordered = frame.dropna(subset=[metric]).sort_values(metric, ascending=ascending).head(n)
    columns = {
        "level": level,
        "rank": range(1, len(ordered) + 1),
        "metric": metric,
        "name": ordered["name"].to_numpy(),
        "state": ordered["state_name"].to_numpy() if level == "LGA" else "",
        "zone": ordered["zone"].to_numpy(),
        "population": ordered["population"].to_numpy(),
        "functional_facilities": ordered["functional_facilities"].to_numpy(),
        "value": ordered[metric].to_numpy(),
    }
    return pd.DataFrame(columns)


def main() -> None:
    facilities = pd.read_csv(PROCESSED / "facilities_clean.csv")
    admin1 = pd.read_csv(PROCESSED / "admin1_population.csv")
    admin2 = pd.read_csv(PROCESSED / "admin2_population.csv")
    quality = json.loads((PROCESSED / "data_quality.json").read_text(encoding="utf-8"))

    admin1 = admin1.rename(columns={"pcode": "state_pcode", "name": "state_name"})
    admin2 = admin2.rename(columns={"pcode": "lga_pcode", "name": "lga_name"})
    state_zone = dict(zip(admin1["state_pcode"], admin1["zone"]))
    state_name = dict(zip(admin1["state_pcode"], admin1["state_name"]))
    admin2["state_name"] = admin2["parent_pcode"].map(state_name)
    admin2["zone"] = admin2["parent_pcode"].map(state_zone)

    state_counts = _counts(facilities, "state_pcode")
    lga_counts = _counts(facilities, "lga_pcode")
    state_urban = _urban_counts(facilities, "state_pcode")
    lga_urban = _urban_counts(facilities, "lga_pcode")
    state_urban_1000 = _urban_counts(facilities, "state_pcode", "urban_cell_1000")
    lga_urban_1000 = _urban_counts(facilities, "lga_pcode", "urban_cell_1000")

    state = (
        admin1[
            ["state_pcode", "state_name", "zone", "population", "urban_population",
             "rural_population", "urban_population_share"]
        ]
        .set_index("state_pcode")
        .join(state_counts)
        .join(state_urban)
        .reset_index()
    )
    lga = (
        admin2[
            ["lga_pcode", "lga_name", "parent_pcode", "state_name", "zone", "population",
             "urban_population", "rural_population", "urban_population_share", "area_sqkm"]
        ]
        .set_index("lga_pcode")
        .join(lga_counts)
        .join(lga_urban)
        .reset_index()
    )
    state["functional_facilities"] = state["functional_facilities"].fillna(0).astype(int)
    lga["functional_facilities"] = lga["functional_facilities"].fillna(0).astype(int)
    for column in state_counts.columns:
        state[column] = state[column].fillna(0).astype(int)
    for column in lga_counts.columns:
        lga[column] = lga[column].fillna(0).astype(int)
    for column in state_urban.columns:
        state[column] = state[column].fillna(0).astype(int)
    for column in lga_urban.columns:
        lga[column] = lga[column].fillna(0).astype(int)

    # Sensitivity: treat every recorded (non-closed) facility as available.
    state["all_recorded_per_10000"] = (
        state["all_recorded_facilities"] / state["population"] * 10_000
    )
    lga["all_recorded_per_10000"] = (
        lga["all_recorded_facilities"] / lga["population"] * 10_000
    )
    state["unknown_status_share"] = (
        state["unknown_status_facilities"] / state["all_recorded_facilities"] * 100
    )

    state = add_indicators(add_urban_indicators(state))
    lga = add_indicators(add_urban_indicators(lga))
    state = priority_score(state)
    lga = priority_score(lga)
    state["name"] = state["state_name"]
    lga["name"] = lga["lga_name"]

    for frame, source in ((state, state_urban_1000), (lga, lga_urban_1000)):
        key = "state_pcode" if frame is state else "lga_pcode"
        source = source.rename(columns={"urban_facilities": "urban1000_facilities"})
        frame[key] = frame[key].astype(str)
        source.index = source.index.astype(str)
        frame["urban1000_facilities"] = frame[key].map(source["urban1000_facilities"]).fillna(0).astype(int)

    state.to_csv(TABLES / "state_summary.csv", index=False)
    lga.to_csv(TABLES / "lga_summary.csv", index=False)

    # ---- Regional disparity ------------------------------------------------
    state_zone_summary = disparity_summary(state, "zone", "facilities_per_10000")
    lga_zone_summary = disparity_summary(lga, "zone", "facilities_per_10000")
    state_zone_summary.to_csv(TABLES / "zone_state_disparity.csv", index=False)
    lga_zone_summary.to_csv(TABLES / "zone_lga_disparity.csv", index=False)

    # ---- Rankings -----------------------------------------------------------
    lga_large = lga.loc[lga["population"] >= 50_000].copy()
    rankings = pd.concat(
        [
            _rank_table(state, "state", "facilities_per_10000", False),
            _rank_table(state, "state", "facilities_per_10000", True),
            _rank_table(state, "state", "population_per_facility", False),
            _rank_table(state, "state", "facility_population_gap_pp", True),
            _rank_table(lga_large, "LGA", "facilities_per_10000", False),
            _rank_table(lga_large, "LGA", "facilities_per_10000", True),
            _rank_table(lga_large, "LGA", "population_per_facility", False),
            _rank_table(lga_large, "LGA", "facility_population_gap_pp", True),
        ],
        ignore_index=True,
    )
    rankings.to_csv(TABLES / "rankings.csv", index=False)
    lga.loc[lga["priority_eligible"]].head(25).to_csv(TABLES / "priority_lgas.csv", index=False)
    state.loc[state["priority_eligible"]].head(15).to_csv(TABLES / "priority_states.csv", index=False)

    state_sensitivity = state.sort_values("all_recorded_per_10000")[
        ["name", "population", "functional_facilities", "facilities_per_10000",
         "all_recorded_facilities", "all_recorded_per_10000", "unknown_status_share"]
    ].copy()
    state_sensitivity.to_csv(TABLES / "sensitivity_all_recorded.csv", index=False)

    # ---- Urban / rural comparison -----------------------------------------
    national_population = int(admin2["population"].sum())
    national_functional = int(facilities["is_functional"].sum())
    geolocated_functional = facilities.loc[
        facilities["is_functional"] & facilities["has_coords"] & facilities["cell_density"].notna()
    ]
    urban_500 = int(geolocated_functional["urban_cell_500"].sum())
    rural_500 = int((~geolocated_functional["urban_cell_500"]).sum())
    urban_1000 = int(geolocated_functional["urban_cell_1000"].sum())
    rural_1000 = int((~geolocated_functional["urban_cell_1000"]).sum())
    urban_population = float(lga["urban_population"].sum())
    rural_population = float(lga["rural_population"].sum())
    urban1000_population = float(lga["urban1000_population"].sum()) if "urban1000_population" in lga else np.nan
    urban_comparison = pd.DataFrame(
        [
            {
                "area_class": "Urban",
                "definition": "grid cell >= 500 people/km2",
                "population": urban_population,
                "functional_facilities_geolocated": urban_500,
                "facilities_per_10000": urban_500 / urban_population * 10_000,
            },
            {
                "area_class": "Rural",
                "definition": "grid cell < 500 people/km2",
                "population": rural_population,
                "functional_facilities_geolocated": rural_500,
                "facilities_per_10000": rural_500 / rural_population * 10_000,
            },
            {
                "area_class": "Urban (strict)",
                "definition": "grid cell >= 1000 people/km2 — sensitivity check",
                "population": urban1000_population,
                "functional_facilities_geolocated": urban_1000,
                "facilities_per_10000": urban_1000 / urban1000_population * 10_000,
            },
        ]
    )
    urban_comparison.to_csv(TABLES / "urban_rural_comparison.csv", index=False)

    # Urban-dominated vs rural-dominated LGAs (share of population in dense cells).
    lga["urban_dominated"] = lga["urban_population_share"] >= 50
    urban_lga_summary = lga.groupby("urban_dominated").agg(
        lgas=("lga_pcode", "size"),
        population=("population", "sum"),
        functional_facilities=("functional_facilities", "sum"),
    )
    urban_lga_summary["facilities_per_10000"] = (
        urban_lga_summary["functional_facilities"]
        / urban_lga_summary["population"] * 10_000
    )
    urban_lga_summary.to_csv(TABLES / "urban_dominated_lga_summary.csv")

    # ---- Distribution statistics ------------------------------------------
    correlation = {
        "lga_pearson_population_vs_facilities": float(
            pearsonr(lga["population"], lga["functional_facilities"])[0]
        ),
        "lga_spearman_population_vs_facilities": float(
            spearmanr(lga["population"], lga["functional_facilities"])[0]
        ),
        "lga_pearson_population_vs_rate": float(
            pearsonr(lga["population"], lga["facilities_per_10000"])[0]
        ),
        "gini_lga_rate": gini(lga["facilities_per_10000"]),
        "gini_state_rate": gini(state["facilities_per_10000"]),
        "gini_lga_facility_count": gini(lga["functional_facilities"]),
        "gini_lga_population": gini(lga["population"]),
    }
    (TABLES / "distribution_statistics.json").write_text(
        json.dumps(correlation, indent=2), encoding="utf-8"
    )

    facts = {
        "population_2025_worldpop": national_population,
        "functional_facilities": national_functional,
        "national_facilities_per_10000": national_functional / national_population * 10_000,
        "national_population_per_facility": national_population / national_functional,
        "national_all_recorded_per_10000": int(facilities.shape[0]) / national_population * 10_000,
        "state_unknown_share_vs_functional_rate_correlation": float(
            pearsonr(state["unknown_status_share"], state["facilities_per_10000"])[0]
        ),
        "geolocated_functional_facilities": int(
            (facilities["is_functional"] & facilities["has_coords"]).sum()
        ),
        "urban_population_share": urban_population / national_population * 100,
        "urban_facility_share_geolocated": urban_500 / len(geolocated_functional) * 100,
        "urban_rate": urban_comparison.loc[0, "facilities_per_10000"],
        "rural_rate": urban_comparison.loc[1, "facilities_per_10000"],
        "zero_facility_lgas": int(lga["zero_facility_area"].sum()),
        "zero_facility_lga_population": int(lga.loc[lga["zero_facility_area"], "population"].sum()),
        "state_rate_min": float(state["facilities_per_10000"].min()),
        "state_rate_max": float(state["facilities_per_10000"].max()),
        "lga_rate_median": float(lga["facilities_per_10000"].median()),
        "lga_rate_p10": float(lga["facilities_per_10000"].quantile(0.1)),
        "lga_rate_p90": float(lga["facilities_per_10000"].quantile(0.9)),
        "quality": quality,
        "statistics": correlation,
        "state_zone_summary": state_zone_summary.to_dict(orient="records"),
        "urban_lga_summary": urban_lga_summary.reset_index().to_dict(orient="records"),
    }
    (OUTPUTS / "key_facts.json").write_text(json.dumps(facts, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in facts.items() if k != "quality"}, indent=2))


if __name__ == "__main__":
    main()
