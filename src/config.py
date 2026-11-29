"""Shared configuration for the Nigeria health facility access project."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
FIGURES = OUTPUTS / "figures"
TABLES = OUTPUTS / "tables"
MAPS = OUTPUTS / "maps"

for _directory in (RAW, PROCESSED, OUTPUTS, FIGURES, TABLES, MAPS):
    _directory.mkdir(parents=True, exist_ok=True)

# 1 km constrained population count, WorldPop R2025A (resolution chosen so that
# aggregation to 774 LGAs is stable without the 100 m raster's very large size).
POP_YEAR = 2025
POP_FILE = RAW / f"nga_pop_{POP_YEAR}_cn_1km.tif"

FACILITY_FILE = RAW / "grid3_nga_health_facility_v4.gpkg"
BOUNDARY_ZIP = RAW / "nga_admin_boundaries.geojson.zip"
RELEASE_NOTES = RAW / "grid3_nga_health_facilities_v4_release_notes.pdf"

GEOPOLITICAL_ZONES = {
    "North Central": [
        "Benue", "FCT, Abuja", "Federal Capital Territory", "Kogi", "Kwara",
        "Nasarawa", "Niger", "Plateau",
    ],
    "North East": ["Adamawa", "Bauchi", "Borno", "Gombe", "Taraba", "Yobe"],
    "North West": ["Jigawa", "Kaduna", "Kano", "Katsina", "Kebbi", "Sokoto", "Zamfara"],
    "South East": ["Abia", "Anambra", "Ebonyi", "Enugu", "Imo"],
    "South South": ["Akwa Ibom", "Bayelsa", "Cross River", "Delta", "Edo", "Rivers"],
    "South West": ["Ekiti", "Lagos", "Ogun", "Ondo", "Osun", "Oyo"],
}
STATE_NAME_ALIASES = {
    "FCT, Abuja": "Federal Capital Territory",
    "FCT": "Federal Capital Territory",
    "Abuja": "Federal Capital Territory",
    "Federal Capital Territory (FCT)": "Federal Capital Territory",
}

HDX_PACKAGE_URLS = {
    "facilities": "https://data.humdata.org/dataset/grid3-nga-health-facilities-v4-0",
    "boundaries": "https://data.humdata.org/dataset/cod-ab-nga",
    "population": "https://data.humdata.org/dataset/worldpop-population-counts-2015-2030-nga",
}

# Palette for this project's dashboard and charts.
PALETTE = {
    "primary": "#315B7D",
    "secondary": "#8FAFC4",
    "background": "#F5F7FA",
    "surface": "#FFFFFF",
    "text": "#1F2E3A",
    "muted": "#5B6B77",
    "border": "#C3D1DC",
    "accent": "#315B7D",
    "good": "#2F7D5A",
    "warn": "#B07A21",
    "bad": "#A44944",
}
