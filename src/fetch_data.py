"""Download the three primary datasets from their public source URLs.

Usage:
    python src/fetch_data.py            # skip files that already exist
    python src/fetch_data.py --force    # re-download everything
    python src/fetch_data.py --only facilities,boundaries
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from config import (
    BOUNDARY_ZIP,
    FACILITY_FILE,
    HDX_PACKAGE_URLS,
    POP_YEAR,
    RAW,
    RELEASE_NOTES,
)

SOURCES = {
    "facilities": [
        (
            FACILITY_FILE,
            "https://data.humdata.org/dataset/8fc250b2-5805-4f7a-8818-031efab5b36c/"
            "resource/68a37a8f-80ef-4b80-a343-da8bf54c4d62/download/"
            "grid3_nga_health_facility_v4.gpkg",
            "GRID3 NGA - Health Facilities v4.0 (point geopackage)",
            HDX_PACKAGE_URLS["facilities"],
        ),
        (
            RELEASE_NOTES,
            "https://data.humdata.org/dataset/8fc250b2-5805-4f7a-8818-031efab5b36c/"
            "resource/c0946946-0d0f-4a65-b822-0506234c252b/download/"
            "grid3-nga-health-facilities-v4.0-data-release-notes.pdf",
            "GRID3 NGA Health Facilities v4.0 release notes",
            HDX_PACKAGE_URLS["facilities"],
        ),
    ],
    "boundaries": [
        (
            BOUNDARY_ZIP,
            "https://data.humdata.org/dataset/81ac1d38-f603-4a98-804d-325c658599a3/"
            "resource/7e30ec96-7f29-4ee8-9f4c-77633b353cbb/download/"
            "nga_admin_boundaries.geojson.zip",
            "Nigeria COD-AB administrative boundaries (GeoJSON, all levels)",
            HDX_PACKAGE_URLS["boundaries"],
        ),
    ],
    "population": [
        (
            RAW / f"nga_pop_{POP_YEAR}_cn_1km.tif",
            f"https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/"
            f"{POP_YEAR}/NGA/v1/1km_ua/constrained/"
            f"nga_pop_{POP_YEAR}_CN_1km_R2025A_UA_v1.tif",
            f"WorldPop constrained population count {POP_YEAR}, 1 km",
            HDX_PACKAGE_URLS["population"],
        ),
    ],
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, destination: Path, force: bool = False) -> bool:
    if destination.exists() and destination.stat().st_size > 0 and not force:
        print(f"skip      {destination.name} ({destination.stat().st_size:,} bytes)")
        return False

    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    print(f"download  {destination.name}  <- {url}")
    for attempt in range(1, 4):
        try:
            with requests.get(url, stream=True, timeout=(30, 120)) as response:
                response.raise_for_status()
                with partial.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            handle.write(chunk)
            partial.replace(destination)
            print(f"ok        {destination.name} ({destination.stat().st_size:,} bytes)")
            return True
        except Exception as exc:  # noqa: BLE001 - retry on any network failure
            print(f"attempt {attempt} failed: {exc}")
            partial.unlink(missing_ok=True)
            if attempt < 3:
                time.sleep(2 * attempt)
    raise RuntimeError(f"Could not download {url}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--only", help="comma-separated subset: facilities,boundaries,population")
    args = parser.parse_args()

    selected = set(args.only.split(",")) if args.only else set(SOURCES)
    manifest: dict[str, object] = {
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
        "files": [],
    }
    for group, entries in SOURCES.items():
        if group not in selected:
            continue
        for path, url, title, dataset_url in entries:
            changed = download(url, path, force=args.force)
            manifest["files"].append(
                {
                    "group": group,
                    "title": title,
                    "dataset_url": dataset_url,
                    "source_url": url,
                    "file": path.relative_to(RAW).as_posix(),
                    "bytes": path.stat().st_size,
                    "sha256": sha256(path),
                    "redownloaded": changed,
                }
            )
    manifest_path = RAW / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"manifest  {manifest_path}")


if __name__ == "__main__":
    main()
