"""Indicator construction and descriptive inequality measures."""

from __future__ import annotations

import numpy as np
import pandas as pd


def add_indicators(
    frame: pd.DataFrame,
    population_col: str = "population",
    facilities_col: str = "functional_facilities",
) -> pd.DataFrame:
    """Add the core availability and share/gap indicators to an aggregate table."""
    out = frame.copy()
    population = pd.to_numeric(out[population_col], errors="coerce").fillna(0)
    facilities = pd.to_numeric(out[facilities_col], errors="coerce").fillna(0)

    out["facilities_per_10000"] = np.where(
        population > 0, facilities / population * 10_000, np.nan
    )
    # Undefined (NaN) rather than infinity: no recorded facilities is unknown pressure,
    # not a measurable population-per-facility value. The count is reported separately.
    out["population_per_facility"] = np.where(
        facilities > 0, population / facilities, np.nan
    )
    out["facility_share_pct"] = np.where(
        facilities.sum() > 0, facilities / facilities.sum() * 100, np.nan
    )
    out["population_share_pct"] = np.where(
        population.sum() > 0, population / population.sum() * 100, np.nan
    )
    out["facility_population_gap_pp"] = (
        out["facility_share_pct"] - out["population_share_pct"]
    )
    out["zero_facility_area"] = facilities == 0
    return out


def add_urban_indicators(frame: pd.DataFrame) -> pd.DataFrame:
    """Compare facility availability in urban and rural parts of each area."""
    out = frame.copy()
    for prefix, population_col, facility_col in (
        ("urban", "urban_population", "urban_facilities"),
        ("rural", "rural_population", "rural_facilities"),
    ):
        population = pd.to_numeric(out[population_col], errors="coerce").fillna(0)
        facilities = pd.to_numeric(out[facility_col], errors="coerce").fillna(0)
        out[f"{prefix}_facilities_per_10000"] = np.where(
            population > 0, facilities / population * 10_000, np.nan
        )
    out["urban_minus_rural_rate"] = (
        out["urban_facilities_per_10000"] - out["rural_facilities_per_10000"]
    )
    return out


def gini(values: pd.Series) -> float:
    """Gini coefficient of a non-negative distribution (0 = equal, 1 = unequal)."""
    x = np.sort(pd.to_numeric(values, errors="coerce").dropna().to_numpy(dtype=float))
    if x.size == 0 or x.sum() == 0:
        return np.nan
    n = x.size
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def disparity_summary(frame: pd.DataFrame, group_col: str, rate_col: str) -> pd.DataFrame:
    """Population-weighted and unweighted dispersion of facility availability."""
    rows = []
    for name, group in frame.groupby(group_col, dropna=False):
        rate = pd.to_numeric(group[rate_col], errors="coerce").dropna()
        population = pd.to_numeric(group.loc[rate.index, "population"], errors="coerce").fillna(0)
        if rate.empty or population.sum() == 0:
            continue
        weighted = float(np.average(rate, weights=population))
        rows.append(
            {
                group_col: name,
                "areas": int(len(group)),
                "population": int(population.sum()),
                "facilities": int(group["functional_facilities"].sum()),
                "unweighted_mean_rate": float(rate.mean()),
                "population_weighted_rate": weighted,
                "median_rate": float(rate.median()),
                "min_rate": float(rate.min()),
                "max_rate": float(rate.max()),
                "rate_ratio_max_min": float(rate.max() / rate.min()) if rate.min() > 0 else np.nan,
                "gini": gini(rate),
                "coefficient_of_variation": float(rate.std(ddof=0) / rate.mean())
                if rate.mean() > 0
                else np.nan,
            }
        )
    return (
        pd.DataFrame(rows)
        .sort_values("population_weighted_rate", ascending=False)
        .reset_index(drop=True)
    )


def priority_score(frame: pd.DataFrame, population_col: str = "population") -> pd.DataFrame:
    """Transparent composite for prioritising further investigation.

    Equal-weighted percentile scores for (a) low facilities per 10,000,
    (b) high population per facility and (c) a negative facility-population gap,
    with a small log-population weight so large underserved areas rank above
    tiny ones. Areas with zero facilities receive the maximum shortage score on
    components (a) and (b). LGAs below 50,000 people are excluded.
    """
    out = frame.copy()
    population = pd.to_numeric(out[population_col], errors="coerce").fillna(0)
    min_population = 50_000
    eligible = population >= min_population

    def percentile(series: pd.Series, higher_is_worse: bool) -> pd.Series:
        values = pd.to_numeric(series, errors="coerce")
        score = values.rank(pct=True, na_option="keep")
        return score if higher_is_worse else 1 - score

    low_rate = percentile(out["facilities_per_10000"], higher_is_worse=False)
    low_rate = low_rate.fillna(1.0)  # zero-facility areas are the most underserved
    pressure = percentile(out["population_per_facility"], higher_is_worse=True)
    pressure = pressure.fillna(1.0)  # undefined ratio because there are no facilities
    gap = percentile(out["facility_population_gap_pp"], higher_is_worse=False)
    gap = gap.fillna(1.0)
    population_weight = np.log1p(population).rank(pct=True) - 0.5

    score = (low_rate + pressure + gap) / 3 + 0.25 * population_weight
    score = score.where(eligible, np.nan)
    out["priority_score"] = score
    out["priority_rank"] = out["priority_score"].rank(ascending=False, method="min")
    out["priority_eligible"] = eligible
    out["priority_note"] = np.where(
        eligible, "", f"Excluded from ranking: population < {min_population:,}"
    )
    return out.sort_values("priority_rank", na_position="last").reset_index(drop=True)
