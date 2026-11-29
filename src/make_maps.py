"""Static choropleths/comparisons and interactive Leaflet maps.

Run: python src/make_maps.py
"""

from __future__ import annotations

import bootstrap  # noqa: F401

import folium
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from folium.plugins import MarkerCluster
from matplotlib.colors import TwoSlopeNorm

from config import FIGURES, MAPS, OUTPUTS, PALETTE, PROCESSED, TABLES


def style_axes(ax: plt.Axes) -> None:
    ax.set_facecolor(PALETTE["background"])
    for spine in ax.spines.values():
        spine.set_color(PALETTE["border"])
    ax.tick_params(colors=PALETTE["text"], labelsize=8)
    ax.set_title(ax.get_title(), color=PALETTE["text"], fontsize=13, pad=12)
    if ax.get_xlabel():
        ax.set_xlabel(ax.get_xlabel(), color=PALETTE["text"], fontsize=9)
    if ax.get_ylabel():
        ax.set_ylabel(ax.get_ylabel(), color=PALETTE["text"], fontsize=9)


def save_figure(figure: plt.Figure, name: str) -> None:
    figure.savefig(
        FIGURES / name, dpi=170, facecolor=PALETTE["background"],
        bbox_inches="tight", pad_inches=0.25,
    )
    plt.close(figure)


def choropleth(
    boundaries: gpd.GeoDataFrame,
    summaries: pd.DataFrame,
    key: str,
    column: str,
    title: str,
    filename: str,
    cmap: str = "YlOrRd",
    vmax: float | None = None,
    norm=None,
    classification_quantiles: bool = False,
) -> None:
    merged = boundaries.merge(summaries[[key, column, "name"]], on=key, how="left")
    merged = merged.dropna(subset=[column])
    if classification_quantiles and vmax is None and norm is None:
        vmax = merged[column].quantile(0.95)
    figure, ax = plt.subplots(figsize=(11, 9), facecolor=PALETTE["background"])
    merged.plot(
        column=column, cmap=cmap, linewidth=0.25, edgecolor=PALETTE["muted"],
        legend=True, ax=ax, vmax=vmax, norm=norm,
        legend_kwds={
            "label": "",
            "shrink": 0.6,
            "orientation": "horizontal",
            "pad": 0.02,
        },
    )
    legend = ax.get_legend()
    if legend is not None:
        legend.set_label("")
        for text in legend.get_texts():
            text.set_color(PALETTE["text"])
        legend.set_facecolor(PALETTE["surface"])
    ax.set_title(title)
    ax.axis("off")
    save_figure(figure, filename)


def main() -> None:
    state_summary = pd.read_csv(TABLES / "state_summary.csv")
    lga_summary = pd.read_csv(TABLES / "lga_summary.csv")
    state_boundaries = gpd.read_file(PROCESSED / "admin1_boundaries.geojson").rename(
        columns={"pcode": "state_pcode"}
    )
    lga_boundaries = gpd.read_file(PROCESSED / "admin2_boundaries.geojson").rename(
        columns={"pcode": "lga_pcode"}
    )
    state_summary["state_pcode"] = state_summary["state_pcode"].astype(str)
    lga_summary["lga_pcode"] = lga_summary["lga_pcode"].astype(str)
    state_summary["name"] = state_summary["state_name"]
    lga_summary["name"] = lga_summary["lga_name"]

    state_rate_max = state_summary["facilities_per_10000"].quantile(0.95)
    lga_rate_max = lga_summary.loc[
        lga_summary["population"] >= 50_000, "facilities_per_10000"
    ].quantile(0.95)

    choropleth(
        state_boundaries, state_summary, "state_pcode", "facilities_per_10000",
        "Functional health facilities per 10,000 people — states and FCT (WorldPop 2025)",
        "01_state_facility_rate.png", vmax=state_rate_max,
    )
    choropleth(
        lga_boundaries, lga_summary, "lga_pcode", "facilities_per_10000",
        "Functional health facilities per 10,000 people — LGAs (WorldPop 2025)",
        "02_lga_facility_rate.png", vmax=lga_rate_max,
    )

    gap = lga_summary.dropna(subset=["facility_population_gap_pp"]).copy()
    gap_low, gap_high = gap["facility_population_gap_pp"].quantile([0.05, 0.95])
    norm = TwoSlopeNorm(vmin=gap_low, vcenter=0, vmax=gap_high)
    choropleth(
        lga_boundaries, lga_summary, "lga_pcode", "facility_population_gap_pp",
        "Facility–population gap (percentage points) — LGA",
        "03_lga_facility_population_gap.png", cmap="RdYlGn", norm=norm,
    )

    # ---- State ranking bar chart ------------------------------------------
    ranked = state_summary.sort_values("facilities_per_10000", na_position="last")
    selected = pd.concat([ranked.head(10), ranked.tail(10)])
    figure, ax = plt.subplots(figsize=(11, 7), facecolor=PALETTE["background"])
    colors = [PALETTE["bad"] if value < ranked["facilities_per_10000"].median()
              else PALETTE["good"] for value in selected["facilities_per_10000"]]
    ax.barh(selected["name"], selected["facilities_per_10000"], color=colors, height=0.7)
    ax.axvline(ranked["facilities_per_10000"].median(), color=PALETTE["accent"],
               linestyle="--", linewidth=1, label="National state median")
    ax.set_xlabel("Functional facilities per 10,000 people")
    ax.set_title("Lowest and highest 10 states by facility availability")
    ax.invert_yaxis()
    ax.legend(facecolor=PALETTE["surface"], edgecolor="none", labelcolor=PALETTE["text"])
    style_axes(ax)
    save_figure(figure, "04_state_extremes.png")

    # ---- Status-coding sensitivity ----------------------------------------
    sensitivity = pd.read_csv(TABLES / "sensitivity_all_recorded.csv").head(12)
    figure, ax = plt.subplots(figsize=(10, 6), facecolor=PALETTE["background"])
    positions = np.arange(len(sensitivity))
    ax.barh(positions - 0.2, sensitivity["facilities_per_10000"],
            height=0.38, color=PALETTE["accent"], label="Strict: Functional only")
    ax.barh(positions + 0.2, sensitivity["all_recorded_per_10000"],
            height=0.38, color=PALETTE["bad"], label="Broad: all recorded")
    ax.set_yticks(positions)
    ax.set_yticklabels(sensitivity["name"], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Facilities per 10,000 people")
    ax.set_title("Effect of operational-status coding on state rates")
    ax.legend(facecolor=PALETTE["surface"], edgecolor="none", labelcolor=PALETTE["text"])
    style_axes(ax)
    save_figure(figure, "09_status_sensitivity.png")

    # ---- LGA distribution --------------------------------------------------
    figure, ax = plt.subplots(figsize=(11, 6), facecolor=PALETTE["background"])
    ax.hist(
        lga_summary["facilities_per_10000"].dropna().clip(upper=lga_rate_max * 1.6),
        bins=60, color=PALETTE["accent"], edgecolor=PALETTE["background"],
    )
    ax.axvline(
        lga_summary["facilities_per_10000"].median(), color=PALETTE["text"],
        linestyle="--", linewidth=1, label="Median LGA",
    )
    ax.set_xlabel("Functional facilities per 10,000 people (clipped at 95th percentile × 1.6)")
    ax.set_ylabel("Number of LGAs")
    ax.set_title("Distribution of facility availability across 774 LGAs")
    ax.legend(facecolor=PALETTE["surface"], edgecolor="none", labelcolor=PALETTE["text"])
    style_axes(ax)
    save_figure(figure, "05_lga_distribution.png")

    # ---- Geopolitical zone disparity --------------------------------------
    zone = pd.read_csv(TABLES / "zone_state_disparity.csv")
    figure, ax = plt.subplots(figsize=(11, 6), facecolor=PALETTE["background"])
    zone_sorted = zone.sort_values("population_weighted_rate")
    ax.barh(zone_sorted["zone"], zone_sorted["population_weighted_rate"],
            color=PALETTE["accent"], height=0.65)
    for index, row in zone_sorted.iterrows():
        ax.text(row["population_weighted_rate"], index,
                f"  {row['min_rate']:.1f}–{row['max_rate']:.1f}",
                color=PALETTE["background"], va="center", fontsize=8)
    ax.set_xlabel("Population-weighted facilities per 10,000 (state rates)")
    ax.set_title("Geopolitical zone disparities (labels show state min–max)")
    style_axes(ax)
    save_figure(figure, "06_zone_disparity.png")

    # ---- Urban / rural -----------------------------------------------------
    urban = pd.read_csv(TABLES / "urban_rural_comparison.csv")
    figure, ax = plt.subplots(figsize=(8.5, 6), facecolor=PALETTE["background"])
    subset = urban[urban["area_class"].isin(["Urban", "Rural"])]
    bars = ax.bar(subset["area_class"], subset["facilities_per_10000"],
                  color=[PALETTE["accent"], PALETTE["bad"]], width=0.55)
    for bar, value in zip(bars, subset["facilities_per_10000"]):
        ax.text(bar.get_x() + bar.get_width() / 2, value,
                f"{value:.2f}", ha="center", va="bottom", color=PALETTE["text"])
    ax.set_ylabel("Geolocated functional facilities per 10,000 people")
    ax.set_title("Urban vs rural facility availability (1 km density proxy)")
    style_axes(ax)
    save_figure(figure, "07_urban_rural.png")

    # ---- Priority map ------------------------------------------------------
    priority = pd.read_csv(TABLES / "priority_lgas.csv")
    priority_codes = set(priority["lga_pcode"].astype(str).head(25))
    priority_boundaries = lga_boundaries.copy()
    priority_boundaries["priority"] = np.where(
        priority_boundaries["lga_pcode"].astype(str).isin(priority_codes), "Top 25 priority", "Other LGA"
    )
    figure, ax = plt.subplots(figsize=(11, 9), facecolor=PALETTE["background"])
    priority_boundaries.plot(
        column="priority", ax=ax, linewidth=0.25,
        categorical=True,
        cmap=matplotlib.colors.ListedColormap([PALETTE["primary"], PALETTE["secondary"]]),
        legend=True,
    )
    ax.set_title("Top 25 priority LGAs for further investigation")
    ax.axis("off")
    save_figure(figure, "08_priority_lgas.png")

    # ---- Interactive maps --------------------------------------------------
    def add_geojson_layer(
        map_object: folium.Map,
        boundaries: gpd.GeoDataFrame,
        summaries: pd.DataFrame,
        key: str,
        value_column: str,
        layer_name: str,
    ) -> None:
        summary = summaries[
            [key, value_column, "name", "population", "functional_facilities"]
        ].rename(columns={"name": "area_name"})
        merged = boundaries[[key, "geometry"]].merge(summary, on=key, how="left")
        merged = merged[
            ["geometry", "area_name", value_column, "population", "functional_facilities"]
        ].rename(columns={"area_name": "name"})
        merged[value_column] = merged[value_column].replace([np.inf, -np.inf], np.nan)
        vmax = float(merged[value_column].quantile(0.95))
        geojson = folium.GeoJson(
            merged.to_json(),
            name=layer_name,
            style_function=lambda feature: {
                "fillColor": (
                    PALETTE["secondary"]
                    if feature["properties"].get(value_column) is None
                    else matplotlib.colors.to_hex(
                        plt.cm.YlOrRd(min(feature["properties"][value_column] / vmax, 1.0))
                    )
                ),
                "color": PALETTE["surface"],
                "weight": 0.4,
                "fillOpacity": 0.8,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=["name", value_column, "population", "functional_facilities"],
                aliases=["Area", "Facilities / 10k", "Population 2025", "Functional facilities"],
                localize=True,
            ),
        )
        geojson.add_to(map_object)

    state_map = folium.Map(
        location=[9.5, 8.0], zoom_start=6, tiles="OpenStreetMap",
        control_scale=True,
    )
    add_geojson_layer(
        state_map, state_boundaries, state_summary, "state_pcode",
        "facilities_per_10000", "State facility rate",
    )
    folium.LayerControl().add_to(state_map)
    state_map.save(MAPS / "state_access_interactive.html")

    lga_map = folium.Map(
        location=[9.5, 8.0], zoom_start=6, tiles="OpenStreetMap",
        control_scale=True,
    )
    add_geojson_layer(
        lga_map, lga_boundaries, lga_summary, "lga_pcode",
        "facilities_per_10000", "LGA facility rate",
    )
    points = gpd.read_file(PROCESSED / "functional_facilities.geojson")
    cluster = MarkerCluster(name="Functional facilities with coordinates").add_to(lga_map)
    for latitude, longitude, name in zip(
        points.geometry.y, points.geometry.x, points["facility_name"].fillna("")
    ):
        folium.CircleMarker(
            location=[latitude, longitude], radius=1.4,
            popup=folium.Popup(str(name), max_width=200),
            color=PALETTE["accent"], fill=True, fill_color=PALETTE["accent"],
            fill_opacity=0.7, weight=0,
        ).add_to(cluster)
    folium.LayerControl().add_to(lga_map)
    lga_map.save(MAPS / "lga_access_interactive.html")

    print(f"maps written to {MAPS} and {FIGURES}")


if __name__ == "__main__":
    main()
