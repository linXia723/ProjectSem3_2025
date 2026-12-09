
import csv
import math
import os
import random
import time
from datetime import datetime
from pathlib import Path

DRY = 2.70                  # probe in air   -> 0 %
WET = 1.00                  # probe in water -> 100 %
FULL_SCALE = 4.096          # voltage range used to fake the raw value
INTERVAL = 30 * 60          # seconds between samples
CSV_PATH = Path(__file__).resolve().parent / "data" / "raw" / "mock_log.csv"
FIELDS = ["timestamp", "moisture_raw", "moisture_voltage", "moisture_pct",
          "temperature", "humidity"]

START = time.time()


def moisture(volts):
    """Map probe voltage to 0-100 % (100 % = soaking wet)."""
    return max(0.0, min(100.0, (DRY - volts) / (DRY - WET) * 100.0))


def sample():
    """One simulated reading: drying curve + daily cycle + noise."""
    hours = (time.time() - START) / 3600
    volts = 1.60 + 0.95 * (1 - math.exp(-hours / 36))
    volts += 0.02 * math.sin(2 * math.pi * hours / 24)
    volts += random.uniform(-0.015, 0.015)

    daily = math.sin(2 * math.pi * (hours - 9) / 24)
    temperature = 21 + 2.5 * daily + random.uniform(-0.2, 0.2)
    humidity = 50 - 8 * daily + random.uniform(-1.0, 1.0)

    return {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "moisture_raw": int(volts / FULL_SCALE * 32767),
        "moisture_voltage": round(volts, 3),
        "moisture_pct": round(moisture(volts), 1),
        "temperature": round(temperature, 2),
        "humidity": round(max(0.0, min(100.0, humidity)), 2),
    }


def append(row):
    """Append one row and force it to disk, so a power cut loses nothing."""
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    empty = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
    with CSV_PATH.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if empty:
            writer.writeheader()
        writer.writerow(row)
        handle.flush()
        os.fsync(handle.fileno())


def check_schema():
    """Move an old CSV with a different header out of the way."""
    if not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0:
        return
    with CSV_PATH.open(encoding="utf-8") as handle:
        header = handle.readline().strip().split(",")
    if header != FIELDS:
        backup = CSV_PATH.with_name("mock_log_old.csv")
        if backup.exists():
            backup.unlink()
        CSV_PATH.replace(backup)
        print("Old CSV moved to", backup.name)


def main():
    check_schema()
    try:
        while True:
            row = sample()
            append(row)
            print(row["timestamp"], "%.1f%%" % row["moisture_pct"], flush=True)
            now = time.time()
            time.sleep((math.floor(now / INTERVAL) + 1) * INTERVAL - now)
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
