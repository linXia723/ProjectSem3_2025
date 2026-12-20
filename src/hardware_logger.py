#!/usr/bin/env python3
"""Real ADS1115 + FC-28 logger for the Raspberry Pi 5.

    python3 hardware_logger.py --check   # 5 reads, verify the wiring
    python3 hardware_logger.py --once    # one row, then exit
    python3 hardware_logger.py           # one row every 30 min, Ctrl+C to stop

The file is separate from the public dataset used in the report:
    data/raw/hardware_log.csv        (real short validation)
    data/raw/public_plant_log.csv    (public modelling dataset)

Wiring:
    FC-28 VCC  -> 3.3 V
    FC-28 GND  -> GND
    FC-28 AO   -> ADS1115 A0
    FC-28 DO   -> not connected
    ADS1115 VDD -> 3.3 V
    ADS1115 GND -> GND
    ADS1115 SDA -> GPIO2 (pin 3)
    ADS1115 SCL -> GPIO3 (pin 5)
    ADS1115 ADDR -> GND (address 0x48)
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime
from pathlib import Path

BUS = 1
ADDR = 0x48
CHANNEL = 0                 # A0
FULL_SCALE = 4.096          # ADS1115 gain range, volts
DRY = 2.70                  # probe in air   -> 0 %
WET = 1.00                  # probe in water -> 100 %
INTERVAL = 30 * 60          # seconds between samples
CSV_PATH = Path(__file__).resolve().parent / "data" / "raw" / "hardware_log.csv"
FIELDS = ["timestamp", "moisture_raw", "moisture_voltage", "moisture_pct"]


def read_voltage(bus):
    """One single-shot, single-ended conversion on A0."""
    config = (0x8000                # start a conversion
              | ((4 + CHANNEL) << 12)   # MUX: AINx against GND
              | (1 << 9)                # PGA: +-4.096 V
              | 0x0100                  # single-shot mode
              | (4 << 5)                # 128 samples per second
              | 3)                      # comparator disabled
    bus.write_i2c_block_data(ADDR, 0x01, [config >> 8, config & 0xFF])
    time.sleep(0.02)
    hi, lo = bus.read_i2c_block_data(ADDR, 0x00, 2)
    raw = (hi << 8) | lo
    if raw >= 0x8000:               # two's complement
        raw -= 0x10000
    return raw, raw / 32768.0 * FULL_SCALE


def moisture(volts):
    """Map probe voltage to 0-100 % (100 % = soaking wet)."""
    return max(0.0, min(100.0, (DRY - volts) / (DRY - WET) * 100.0))


def sample(bus):
    raw, volts = read_voltage(bus)
    return {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "moisture_raw": raw,
        "moisture_voltage": round(volts, 3),
        "moisture_pct": round(moisture(volts), 1),
    }


def append(row, path):
    """Append one row and force it to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    empty = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if empty:
            writer.writeheader()
        writer.writerow(row)
        handle.flush()
        os.fsync(handle.fileno())


def check_schema(path):
    """Move an old file with a different header out of the way."""
    if not path.exists() or path.stat().st_size == 0:
        return
    with path.open(encoding="utf-8") as handle:
        header = handle.readline().strip().split(",")
    if header != FIELDS:
        backup = path.with_name("hardware_log_old.csv")
        if backup.exists():
            backup.unlink()
        path.replace(backup)
        print("Old CSV moved to", backup.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="take five quick readings and exit")
    parser.add_argument("--once", action="store_true",
                        help="write one row and exit")
    parser.add_argument("--interval", type=int, default=INTERVAL,
                        help="seconds between readings (default 1800)")
    parser.add_argument("--out", default=str(CSV_PATH),
                        help="output CSV path")
    args = parser.parse_args()

    try:
        from smbus2 import SMBus
    except ImportError:
        sys.exit("smbus2 is missing. On the Pi run: pip install smbus2")

    path = Path(args.out)
    check_schema(path)

    try:
        bus = SMBus(BUS)
    except Exception as exc:
        sys.exit(f"Cannot open I2C bus {BUS}: {exc}\n"
                 "Enable I2C with sudo raspi-config, then reboot.")

    try:
        if args.check:
            for _ in range(5):
                row = sample(bus)
                print("raw=%-7s V=%-6s %5s%%" % (
                    row["moisture_raw"], row["moisture_voltage"],
                    row["moisture_pct"]))
                time.sleep(0.5)
            print("raw should be between 0 and 32767. "
                  "0/1 means the DO pin; ~32767 means the sensor is on 5 V.")
            return

        print("Plant monitor (hardware)", flush=True)
        while True:
            row = sample(bus)
            append(row, path)
            print("[%s] Recorded successfully-Moisture Value: %.1f%%" % (
                row["timestamp"][11:19], row["moisture_pct"]), flush=True)
            print("Waiting %d minutes for next reading...\n"
                  % (args.interval // 60), flush=True)
            if args.once:
                return
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nProgram stopped manually. Data has been safely saved.")
    finally:
        try:
            bus.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
