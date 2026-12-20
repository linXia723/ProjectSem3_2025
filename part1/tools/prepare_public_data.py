#!/usr/bin/env python3
"""Download and prepare the public Aloe vera dataset used for the report.

Source:
    firefly-cpp/smart-agriculture-datasets
    plant-monitoring-esp32/measures.csv

The original file is sampled about every 5 seconds. This script averages the
four sensor channels into 30-minute bins and rescales the uncalibrated soil
moisture ADC reading to a 0-100 relative index. Temperature and relative
humidity are kept in their original units.

    python prepare_public_data.py
    python prepare_public_data.py --source path/to/measures.csv
"""

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT = RAW_DIR / "public_plant_log.csv"
META = RAW_DIR / "public_plant_log_metadata.json"
SOURCE_URL = (
    "https://raw.githubusercontent.com/firefly-cpp/smart-agriculture-datasets/"
    "main/plant-monitoring-esp32/measures.csv"
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=None, help="local source CSV")
    args = parser.parse_args()

    if args.source:
        frame = pd.read_csv(args.source)
    else:
        frame = pd.read_csv(SOURCE_URL)

    frame["timestamp"] = pd.to_datetime(frame["date"] + " " + frame["time"])
    frame = frame.set_index("timestamp").sort_index()
    raw_rows = len(frame)

    # Resample all variables to 30-minute means.
    data = frame[["temperature", "humidity", "moisture", "light"]].resample("30min").mean()
    data = data.interpolate()

    low = float(data["moisture"].min())
    high = float(data["moisture"].max())
    data["soil_moisture"] = (data["moisture"] - low) / (high - low) * 100.0

    output = data.reset_index()[["timestamp", "soil_moisture", "temperature", "humidity"]]
    output["soil_moisture"] = output["soil_moisture"].round(2)
    output["temperature"] = output["temperature"].round(2)
    output["humidity"] = output["humidity"].round(2)
    output.to_csv(OUT, index=False)

    metadata = {
        "source_repository": "https://github.com/firefly-cpp/smart-agriculture-datasets",
        "source_file": "plant-monitoring-esp32/measures.csv",
        "source_url": SOURCE_URL,
        "license": "CC BY-SA 4.0",
        "citation": (
            "Fister Jr., I. (2023). firefly-cpp/smart-agriculture-datasets: 1.0. "
            "Zenodo. https://doi.org/10.5281/zenodo.10436752"
        ),
        "original_rows": int(raw_rows),
        "resampled_interval_minutes": 30,
        "resampled_rows": int(len(output)),
        "period_start": output["timestamp"].min().isoformat(),
        "period_end": output["timestamp"].max().isoformat(),
        "moisture_raw_min": round(low, 4),
        "moisture_raw_max": round(high, 4),
        "moisture_preprocessing": (
            "soil moisture reading was rescaled linearly to a 0-100 relative "
            "index using the minimum and maximum of the 30-minute series"
        ),
        "columns": ["timestamp", "soil_moisture", "temperature", "humidity"],
    }
    META.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Wrote {OUT} ({len(output)} rows)")
    print(f"Wrote {META}")


if __name__ == "__main__":
    main()
