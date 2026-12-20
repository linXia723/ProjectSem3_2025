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

import csv
import json
import math
import os
import random
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

BUS = 1
ADDR = 0x48
CHANNEL = 0                 # A0
FULL_SCALE = 4.096          # ADS1115 gain range, volts
DRY = 3.29                  # probe in air   -> 0 %
WET = 1.00                  # probe in water -> 100 %
INTERVAL = 30 * 60          # seconds between samples
LAT, LON = 32.20, 118.72    # site coordinates for the weather service

CSV_PATH = Path(__file__).resolve().parent / "data" / "raw" / "hardware_log.csv"
FIELDS = ["timestamp", "moisture_raw", "moisture_voltage",
          "moisture_pct","temperature_c"]


def read_voltage(bus):
    """One single-shot, single-ended conversion on A0."""
    config = (0x8000                  # start a conversion
              | ((4 + CHANNEL) << 12)  # MUX: AINx against GND
              | (1 << 9)               # PGA: +-4.096 V
              | 0x0100                 # single-shot mode
              | (4 << 5)               # 128 samples per second
              | 3)                     # comparator disabled
    bus.write_i2c_block_data(ADDR, 0x01, [config >> 8, config & 0xFF])
    time.sleep(0.02)
    hi, lo = bus.read_i2c_block_data(ADDR, 0x00, 2)
    raw = (hi << 8) | lo
    if raw >= 0x8000:             # two's complement: negative values
        raw -= 0x10000
    return raw, raw / 32768.0 * FULL_SCALE


def moisture(volts):
    """Map probe voltage to 0-100 % (100 % = soaking wet)."""
    return max(0.0, min(100.0, (DRY - volts) / (DRY - WET) * 100.0))


def sim_temperature():
    """Fake winter air temperature with a daily cycle, for --simulate.

    Kept in the same range as the real December readings for Nanjing, so
    simulated runs and real runs look consistent on the same chart.
    """
    now = time.localtime()
    hour = now.tm_hour + now.tm_min / 60.0
    return (4.5 + 3.0 * math.sin((hour - 9.0) / 24.0 * 2 * math.pi)
            + random.uniform(-0.3, 0.3))


def api_temperature():
    """Current air temperature from Open-Meteo (free, no API key)."""
    url = ("https://api.open-meteo.com/v1/forecast"
           "?latitude=%s&longitude=%s&current=temperature_2m&timezone=Asia/Shanghai"
           % (LAT, LON))
    with urllib.request.urlopen(url, timeout=10) as response:
        return json.load(response)["current"]["temperature_2m"]


def sample(bus, simulate, offline=False):
    raw, volts = read_voltage(bus)
    row = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "moisture_raw": raw,
        "moisture_voltage": round(volts, 3),
        "moisture_pct": round(moisture(volts), 1),
        "temperature_c": "",
    }
    if simulate:
        row["temperature_c"] = round(sim_temperature(), 2)
    elif not offline:
        try:
            row["temperature_c"] = round(api_temperature(), 2)
        except Exception as exc:          # no network: keep going, leave it blank
            print("  (temperature unavailable: %s)" % exc, file=sys.stderr)
    return row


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


class FakeBus:
    """Stand-in bus, so the loop can be tested before the ADC arrives."""

    def write_i2c_block_data(self, *args):
        pass

    def read_i2c_block_data(self, *args):
        raw = int(2.60 / FULL_SCALE * 32767) + random.randint(-60, 60)
        return [raw >> 8, raw & 0xFF]


def show(row):
    moisture_text = "%5.1f %%" % row["moisture_pct"]
    if row["temperature_c"] == "":
        temp_text = "  --  "
    else:
        temp_text = "%5.1f C" % row["temperature_c"]
    print("[%s] Recorded - Moisture:%s   Temperature:%s"
          % (row["timestamp"][11:19], moisture_text, temp_text), flush=True)


def main():
    args = sys.argv[1:]
    simulate = "--simulate" in args
    offline = "--offline" in args

    interval_minutes = 30
    if "--interval" in args:
        interval_minutes = int(args[args.index("--interval") + 1])
        if interval_minutes <= 0:
            interval_minutes = 30
    interval = interval_minutes * 60

    if simulate:
        bus = FakeBus()
    else:
        from smbus2 import SMBus          # only needed on the Pi
        bus = SMBus(BUS)

    if "--check" in args:
        for _ in range(5):
            row = sample(bus, simulate, offline)
            print("raw=%-7s V=%-6s %5s%%" % (row["moisture_raw"],
                  row["moisture_voltage"], row["moisture_pct"]))
            time.sleep(0.5)
        print("raw must sit between 0 and 32767; 0/1 means the DO pin, "
              "~32767 means the sensor is on 5 V")
        return

    print("Plant monitor")
    try:
        while True:
            row = sample(bus, simulate, offline)
            append(row)
            show(row)
            if "--once" in args:
                break
            print("Waiting %d minutes for next reading..." % interval_minutes, flush=True)
            now = time.time()
            time.sleep((math.floor(now / interval) + 1) * interval - now)
    except KeyboardInterrupt:
        print("\nProgram stopped manually. Data has been safely saved.")


if __name__ == "__main__":
    main()
