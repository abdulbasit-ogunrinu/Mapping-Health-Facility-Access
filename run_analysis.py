"""Run the offline analysis pipeline after the raw data have been downloaded."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    "src/build_dataset.py",
    "src/analyze.py",
    "src/make_maps.py",
    "src/report.py",
    "src/build_dashboard.py",
]


def main() -> None:
    for step in STEPS:
        print(f"\n=== {step} ===", flush=True)
        subprocess.run([sys.executable, "-u", str(ROOT / step)], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
