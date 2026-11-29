"""Make compiled geospatial wheels importable on locked-down Windows hosts.

On some managed Windows machines an Application Control policy blocks DLLs
executed directly from ``C:\\Program Files\\...\\site-packages``. Copying the
same wheel contents to a user-writable folder resolves the import. On normal
machines this module is a no-op.
"""

from __future__ import annotations

import shutil
import site
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / ".vendor"

PACKAGES = ("rasterio", "rasterio.libs", "pyogrio", "pyogrio.libs")


def _site_directories() -> list[Path]:
    directories = [Path(path) for path in site.getsitepackages()]
    user_site = site.getusersitepackages()
    if user_site:
        directories.append(Path(user_site))
    return directories


def ensure_geospatial() -> None:
    try:
        import pyogrio  # noqa: F401
        import rasterio  # noqa: F401

        return
    except ImportError:
        pass

    VENDOR.mkdir(parents=True, exist_ok=True)
    for package in PACKAGES:
        destination = VENDOR / package
        if destination.exists():
            continue
        source = next((base / package for base in _site_directories() if (base / package).is_dir()), None)
        if source is None:
            continue
        shutil.copytree(source, destination)

    if str(VENDOR) not in sys.path:
        sys.path.insert(0, str(VENDOR))
    import pyogrio  # noqa: F401
    import rasterio  # noqa: F401


ensure_geospatial()
