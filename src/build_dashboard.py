"""Build a self-contained HTML dashboard from the analytical outputs.

Run: python src/build_dashboard.py
"""

from __future__ import annotations

import base64
import html
import json
from datetime import date
from pathlib import Path

import pandas as pd

from config import FIGURES, OUTPUTS, PALETTE, TABLES


def image_tag(filename: str, caption: str) -> str:
    path = FIGURES / filename
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return (
        f'<figure><img src="data:image/png;base64,{encoded}" alt="{html.escape(caption)}">'
        f'<figcaption>{html.escape(caption)}</figcaption></figure>'
    )


def table_html(frame: pd.DataFrame, columns: list[str], headers: list[str], limit: int = 10) -> str:
    rows = []
    for _, row in frame.head(limit).iterrows():
        cells = []
        for column in columns:
            value = row[column]
            integer_columns = {
                "population", "functional_facilities", "all_recorded_facilities",
                "facilities", "areas", "lgas", "functional_facilities_geolocated",
            }
            if isinstance(value, float):
                text = (
                    f"{value:,.0f}" if column in integer_columns else f"{value:,.2f}"
                ) if pd.notna(value) else "—"
            elif isinstance(value, (int,)) and not isinstance(value, bool):
                text = f"{value:,}"
            else:
                text = html.escape(str(value)) if pd.notna(value) else "—"
            cells.append(f"<td>{text}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    header = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    return f"<table><thead><tr>{header}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def main() -> None:
    facts = json.loads((OUTPUTS / "key_facts.json").read_text(encoding="utf-8"))
    state = pd.read_csv(TABLES / "state_summary.csv")
    lga = pd.read_csv(TABLES / "lga_summary.csv")
    rating = pd.read_csv(TABLES / "rankings.csv")
    zone = pd.read_csv(TABLES / "zone_state_disparity.csv")
    priority = pd.read_csv(TABLES / "priority_lgas.csv")
    urban = pd.read_csv(TABLES / "urban_rural_comparison.csv")

    quality = facts["quality"]
    state_lowest = rating[
        (rating["level"] == "state")
        & (rating["metric"] == "facilities_per_10000")
        & (rating["rank"] <= 5)
    ]
    state_highest = rating[
        (rating["level"] == "state")
        & (rating["metric"] == "facilities_per_10000")
        & (rating["rank"] >= 33)
    ]
    lga_lowest = rating[
        (rating["level"] == "LGA")
        & (rating["metric"] == "facilities_per_10000")
        & (rating["rank"] <= 10)
    ]

    kpis = [
        ("Population (WorldPop 2025)", f"{facts['population_2025_worldpop']/1e6:.1f}m"),
        ("Functional facilities", f"{facts['functional_facilities']:,}"),
        ("National rate", f"{facts['national_facilities_per_10000']:.2f} / 10k"),
        ("People per facility", f"{facts['national_population_per_facility']:,.0f}"),
        ("Geolocated functional", f"{facts['geolocated_functional_facilities']:,}"),
        ("LGAs with zero recorded", f"{facts['zero_facility_lgas']} of 774"),
        ("State rate range", f"{facts['state_rate_min']:.2f}–{facts['state_rate_max']:.2f}"),
        ("Facilities in dense cells", f"{facts['urban_facility_share_geolocated']:.1f}%"),
        ("Unknown-status records", f"{quality['unknown_or_blank_status_records']:,}"),
    ]
    kpi_html = "".join(
        f'<div class="kpi"><span>{html.escape(label)}</span><strong>{html.escape(value)}</strong></div>'
        for label, value in kpis
    )

    css = f"""
    :root {{ --bg:{PALETTE['background']}; --surface:{PALETTE['surface']};
      --text:{PALETTE['text']}; --muted:{PALETTE['muted']};
      --border:{PALETTE['border']}; --primary:{PALETTE['primary']};
      --secondary:{PALETTE['secondary']}; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--text);
      font-family:'Segoe UI',Inter,Arial,sans-serif; line-height:1.6; }}
    header {{ padding:48px 6vw 32px; border-bottom:1px solid var(--border); }}
    h1 {{ margin:0 0 8px; font-size:2.4rem; letter-spacing:-0.02em; color:var(--primary); }}
    h2 {{ margin-top:56px; font-size:1.5rem; color:var(--primary); }}
    h3 {{ font-size:1.1rem; color:var(--text); }}
    p.subtitle {{ color:var(--muted); margin:0; max-width:900px; }}
    main {{ padding:0 6vw 80px; max-width:1500px; }}
    .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr));
      gap:12px; margin:32px 0; }}
    .kpi {{ background:var(--surface); padding:18px;
      border:1px solid var(--border); border-left:3px solid var(--primary);
      border-top:2px solid var(--secondary); }}
    .kpi span {{ display:block; font-size:.78rem; color:var(--muted); }}
    .kpi strong {{ display:block; font-size:1.5rem; margin-top:6px; color:var(--primary); }}
    figure {{ margin:24px 0; }}
    figure img {{ width:100%; display:block; background:var(--surface);
      border:1px solid var(--border); border-top:2px solid var(--secondary); }}
    figcaption {{ font-size:.85rem; color:var(--muted); margin-top:8px; }}
    table {{ width:100%; border-collapse:collapse; background:var(--surface);
      font-size:.85rem; }}
    th, td {{ text-align:left; padding:8px 10px; border-bottom:1px solid var(--border); }}
    th {{ color:var(--primary); font-weight:600; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(420px,1fr)); gap:24px; }}
    .callout {{ background:var(--surface); border-left:4px solid var(--primary);
      border:1px solid var(--border); border-left-width:4px;
      padding:16px 20px; margin:24px 0; }}
    .note {{ font-size:.85rem; color:var(--muted); }}
    a {{ color:var(--primary); }}
    """

    html_parts = [
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        "<title>Mapping Health Facility Access in Nigeria</title>",
        f"<style>{css}</style></head><body>",
        "<header><h1>Mapping Health Facility Access in Nigeria</h1>",
        "<p class='subtitle'>Functional health facilities per 10,000 people across 37 states and FCT "
        "and 774 LGAs. GRID3 health facilities v4.0, WorldPop 2025 population, OCHA COD-AB boundaries. "
        f"Compiled {date.today().isoformat()}.</p></header><main>",
        f"<div class='kpis'>{kpi_html}</div>",
        "<div class='callout'><strong>Bottom line.</strong> "
        f"Nigeria has {facts['functional_facilities']:,} recorded functional facilities for "
        f"{facts['population_2025_worldpop']/1e6:.0f} million people — about "
        f"{facts['national_facilities_per_10000']:.2f} per 10,000, or "
        f"{facts['national_population_per_facility']:,.0f} people per facility. "
        f"State rates span {facts['state_rate_min']:.2f} to {facts['state_rate_max']:.2f} per 10,000 "
        f"and {facts['zero_facility_lgas']} LGAs have no recorded functional facility. "
        "These are availability measures, not travel-time accessibility.</div>",
        "<h2>Healthcare availability by state</h2>",
        image_tag("01_state_facility_rate.png", "State choropleth"),
        "<div class='grid'>",
        "<div><h3>Lowest five states</h3>"
        + table_html(state_lowest, ["name", "population", "functional_facilities", "value"],
                     ["State", "Population", "Facilities", "Per 10k"])
        + "</div>",
        "<div><h3>Highest five states</h3>"
        + table_html(state_highest, ["name", "population", "functional_facilities", "value"],
                     ["State", "Population", "Facilities", "Per 10k"])
        + "</div></div>",
        image_tag("04_state_extremes.png", "State extremes"),
        "<h3>How much does operational-status coding change the picture?</h3>",
        image_tag("09_status_sensitivity.png", "Strict versus broad facility definition"),
        "<h2>LGA-level inequalities</h2>",
        image_tag("02_lga_facility_rate.png", "LGA choropleth"),
        image_tag("05_lga_distribution.png", "LGA distribution"),
        "<h3>Ten lowest LGAs (population ≥ 50,000)</h3>"
        + table_html(lga_lowest, ["name", "state", "population", "functional_facilities", "value"],
                     ["LGA", "State", "Population", "Facilities", "Per 10k"]),
        image_tag("03_lga_facility_population_gap.png", "Facility-population gap"),
        "<h2>Regional and urban–rural disparities</h2>",
        image_tag("06_zone_disparity.png", "Zone disparity"),
        image_tag("07_urban_rural.png", "Urban vs rural"),
        "<div class='grid'>",
        "<div><h3>Urban vs rural rates</h3>"
        + table_html(urban, ["area_class", "definition", "population",
                             "functional_facilities_geolocated", "facilities_per_10000"],
                     ["Class", "Definition", "Population", "Facilities", "Per 10k"], 3)
        + "</div>",
        "<div><h3>Zone summary</h3>"
        + table_html(zone, ["zone", "areas", "population", "population_weighted_rate",
                            "min_rate", "max_rate", "gini"],
                     ["Zone", "States", "Population", "Weighted rate", "Min", "Max", "Gini"], 6)
        + "</div></div>",
        "<h2>Investigation priorities</h2>",
        "<p class='note'>Composite of low facilities per 10,000, high population per facility, "
        "negative facility–population gap and population size. LGAs below 50,000 people are excluded "
        "from the ranking to avoid unstable small-area rates.</p>",
        table_html(priority, ["priority_rank", "name", "state_name", "population",
                              "functional_facilities", "facilities_per_10000", "priority_score"],
                   ["Rank", "LGA", "State", "Population", "Facilities", "Per 10k", "Score"], 20),
        image_tag("08_priority_lgas.png", "Priority map"),
        "<h2>Interactive maps</h2>",
        "<p>Open the standalone Leaflet maps for pan/zoom and facility points:</p>",
        "<ul><li><a href='maps/state_access_interactive.html'>State access map</a></li>",
        "<li><a href='maps/lga_access_interactive.html'>LGA access map with facility points</a></li></ul>",
        "<h2>Data quality and caveats</h2>",
        "<div class='grid'><div><h3>Facility records</h3><ul>"
        + "".join(
            f"<li>{html.escape(key.replace('_',' '))}: {value:,}</li>"
            for key, value in quality.items()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        )
        + "</ul></div><div><h3>Interpretation limits</h3><ul>"
        "<li>Only records explicitly marked “Functional” are counted; "
        f"{quality['unknown_or_blank_status_records']:,} records have unknown or blank status. "
        f"Counting all recorded facilities would give "
        f"{facts['national_all_recorded_per_10000']:.2f} per 10,000 nationally.</li>"
        f"<li>{quality['records_missing_coordinates']:,} records have no coordinates; they are still "
        "included in state/LGA counts via source attributes.</li>"
        "<li>GRID3 describes the layer as non-exhaustive and non-validated.</li>"
        "<li>Population is a 2025 modelled estimate, not a census.</li>"
        "<li>No roads, travel time or facility capacity are included.</li>"
        "</ul></div></div>",
        "<p class='note'>Sources: GRID3 NGA Health Facilities v4.0 (CC BY 4.0); "
        "WorldPop R2025A constrained population counts 2025, 1 km; OCHA COD-AB Nigeria. "
        "Full source notes in data/raw/sources.md.</p>",
        "</main></body></html>",
    ]
    destination = OUTPUTS / "dashboard.html"
    destination.write_text("".join(html_parts), encoding="utf-8")
    print(f"dashboard written to {destination} ({destination.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
