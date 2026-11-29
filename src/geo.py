"""Spatial helpers: boundary loading, raster zonal statistics, urban classification."""

from __future__ import annotations

import json
import math
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio import features, windows
from shapely.geometry import shape

from config import BOUNDARY_ZIP

# WorldPop rasters are WGS84; this converts degree pixel size to km^2 at a latitude.
METRES_PER_DEGREE_LAT = 110_540
METRES_PER_DEGREE_LON = 111_320


def load_admin0(zip_path: Path = BOUNDARY_ZIP) -> gpd.GeoDataFrame:
    """Load Nigeria's national outline from the COD-AB GeoJSON zip."""
    with zipfile.ZipFile(zip_path) as archive:
        name = next(n for n in archive.namelist() if n.lower().endswith("admin0.geojson"))
        with archive.open(name) as handle:
            payload = json.load(handle)
    return gpd.GeoDataFrame.from_features(payload["features"], crs="EPSG:4326")


def load_admin_boundaries(zip_path: Path = BOUNDARY_ZIP) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Return (admin1 = states/FCT, admin2 = LGAs) from the COD-AB GeoJSON zip."""
    with zipfile.ZipFile(zip_path) as archive:
        names = archive.namelist()
        admin1_name = next(n for n in names if n.lower().endswith("admin1.geojson"))
        admin2_name = next(n for n in names if n.lower().endswith("admin2.geojson"))
        frames = []
        for name in (admin1_name, admin2_name):
            with archive.open(name) as handle:
                payload = json.load(handle)
            frame = gpd.GeoDataFrame.from_features(payload["features"], crs="EPSG:4326")
            frames.append(frame)
    return frames[0], frames[1]


def _pick_column(frame: gpd.GeoDataFrame, candidates: list[str]) -> str:
    lower = {column.lower(): column for column in frame.columns}
    for candidate in candidates:
        if candidate.lower() in lower:
            return lower[candidate.lower()]
    raise KeyError(f"None of {candidates} found in {list(frame.columns)}")


def standardise_admin_names(frame: gpd.GeoDataFrame, level: int) -> gpd.GeoDataFrame:
    """Add consistent `name`, `pcode`, `parent_pcode` columns for ADM1/ADM2 data."""
    frame = frame.copy()
    name_col = _pick_column(frame, [f"adm{level}_en", f"adm{level}_name", "name_en", "name"])
    pcode_col = _pick_column(frame, [f"adm{level}_pcode", "pcode"])
    parent_col = (
        _pick_column(frame, ["adm1_pcode"])
        if level == 2
        else _pick_column(frame, ["adm0_pcode"])
    )
    frame["name"] = frame[name_col].astype(str).str.strip()
    frame["pcode"] = frame[pcode_col].astype(str).str.strip()
    frame["parent_pcode"] = frame[parent_col].astype(str).str.strip()
    return frame


def cell_area_km2(transform, row: int) -> float:
    """Approximate ground area of one raster cell in km^2 at its latitude."""
    latitude = transform.f + (row + 0.5) * transform.e
    width_m = abs(transform.a) * METRES_PER_DEGREE_LON * math.cos(math.radians(latitude))
    height_m = abs(transform.e) * METRES_PER_DEGREE_LAT
    return (width_m * height_m) / 1_000_000


def zonal_population(
    polygons: gpd.GeoDataFrame,
    raster_path: Path,
    urban_threshold: int = 500,
) -> gpd.GeoDataFrame:
    """Sum population counts per polygon and split by urban/rural grid cells.

    A cell is urban when its population density is >= `urban_threshold` per km^2.
    Cells are assigned to a polygon by centroid (via rasterio.geometry_mask),
    so overlapping polygons cannot double-count the same raster cell.
    """
    geometries = polygons.to_crs("EPSG:4326").geometry
    population = np.full(len(polygons), np.nan)
    urban_population = np.full(len(polygons), np.nan)
    cell_count = np.zeros(len(polygons), dtype=int)

    with rasterio.open(raster_path) as source:
        if source.crs is not None and source.crs.to_epsg() not in (4326, None):
            raise ValueError(f"Unexpected population raster CRS: {source.crs}")
        transform = source.transform

        for index, geometry in enumerate(geometries):
            if geometry is None or geometry.is_empty:
                continue
            window = windows.from_bounds(*geometry.bounds, transform=transform)
            window = windows.Window(
                col_off=math.floor(window.col_off),
                row_off=math.floor(window.row_off),
                width=math.ceil(window.width) + 1,
                height=math.ceil(window.height) + 1,
            )
            window = window.intersection(windows.Window(0, 0, source.width, source.height))
            if window.width <= 0 or window.height <= 0:
                continue
            values = source.read(1, window=window, masked=True)
            window_transform = source.window_transform(window)
            mask = features.geometry_mask(
                [geometry], out_shape=values.shape, transform=window_transform, invert=True
            )
            masked_values = np.where(mask & ~values.mask, values.data, 0).astype(float)
            population[index] = masked_values.sum()

            rows = np.arange(window.row_off, window.row_off + window.height)
            areas = np.array([cell_area_km2(transform, row) for row in rows])[:, None]
            density = np.divide(
                masked_values, areas, out=np.zeros_like(masked_values), where=areas > 0
            )
            urban_population[index] = masked_values[density >= urban_threshold].sum()
            cell_count[index] = int(mask.sum())

    result = polygons.copy()
    result["population"] = population
    result["urban_population"] = urban_population
    result["rural_population"] = population - urban_population
    result["urban_population_share"] = np.where(
        population > 0, urban_population / population * 100, np.nan
    )
    result["pop_cells"] = cell_count
    return result


def population_density_at_points(points: gpd.GeoDataFrame, raster_path: Path) -> np.ndarray:
    """Population density (people per km^2) of the grid cell holding each point."""
    counts = population_at_points(points, raster_path)
    with rasterio.open(raster_path) as source:
        xs = points.geometry.x.to_numpy()
        ys = points.geometry.y.to_numpy()
        rows, cols = rasterio.transform.rowcol(source.transform, xs, ys)
        height, width = source.shape
        valid = (
            (rows >= 0) & (rows < height) & (cols >= 0) & (cols < width)
            & np.isfinite(rows) & np.isfinite(cols)
        )
        areas = np.ones(len(points), dtype=float)
        areas[valid] = [
            cell_area_km2(source.transform, int(row)) for row in rows[valid]
        ]
    return np.divide(
        counts, areas, out=np.full(len(points), np.nan), where=areas > 0
    )


def population_at_points(points: gpd.GeoDataFrame, raster_path: Path) -> np.ndarray:
    """Read grid-cell population counts at point locations (for urban/rural tagging)."""
    with rasterio.open(raster_path) as source:
        xs = points.geometry.x.to_numpy()
        ys = points.geometry.y.to_numpy()
        rows, cols = rasterio.transform.rowcol(source.transform, xs, ys)
        values = source.read(1)
        height, width = values.shape
        out = np.full(len(points), np.nan)
        valid = (
            (rows >= 0) & (rows < height) & (cols >= 0) & (cols < width)
            & np.isfinite(rows) & np.isfinite(cols)
        )
        out[valid] = values[rows[valid].astype(int), cols[valid].astype(int)]
    return out
