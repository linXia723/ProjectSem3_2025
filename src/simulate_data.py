#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate a physically plausible soil-moisture dataset.

Why simulation:
    The Raspberry Pi 5 has no on-board ADC, so the analog output (AO) of the
    FC-28 sensor cannot be sampled directly. The project brief explicitly
    allows simulated sensor data when real collection is difficult.

The generated CSV has the same schema as the real logger:
    timestamp, raw, voltage, moisture_pct
"""

import argparse
import os

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate(days=5, interval_min=30, seed=42):
    rng = np.random.RandomState(seed)

    periods = int(days * 24 * 60 / interval_min)
    start = pd.Timestamp("2025-12-10 00:00:00")
    timestamps = pd.date_range(
        start, periods=periods + 1, freq="%dmin" % interval_min
    )

    t_days = np.arange(len(timestamps)) * interval_min / (24 * 60)
    hours = (timestamps.hour + timestamps.minute / 60).values

    # 1) Exponential drying: about 68% -> 22% over the simulated period.
    m0, m_res = 68.0, 12.0
    k = -np.log((22.0 - m_res) / (m0 - m_res)) / days
    base = m_res + (m0 - m_res) * np.exp(-k * t_days)

    # 2) Diurnal cycle: faster evaporation in the afternoon.
    daily = -1.8 * np.cos(2 * np.pi * (hours - 15) / 24)

    # 3) Measurement noise.
    noise = rng.normal(0, 0.7, len(timestamps))
    moisture = base + daily + noise

    # 4) A few spikes (bad contact / interference).
    n_out = max(1, len(timestamps) // 80)
    idx = rng.choice(len(timestamps), size=n_out, replace=False)
    moisture[idx] += (
        rng.choice([-1, 1], n_out) * rng.uniform(4, 9, n_out)
    )
    moisture = np.clip(moisture, 0, 100)

    # 5) A few missing samples (power loss / restart).
    n_miss = max(1, len(timestamps) // 60)
    miss = rng.choice(len(timestamps), size=n_miss, replace=False)
    moisture[miss] = np.nan

    # 6) Convert moisture back to a 16-bit ADC raw value and voltage.
    #    This matches an ADS1115 with +/-4.096 V range.
    s = pd.Series(moisture)
    DRY_RAW, WET_RAW = 26000, 12000
    raw = WET_RAW + (s.interpolate() / 100.0) * (DRY_RAW - WET_RAW)
    raw = raw.values + rng.normal(0, 25, len(raw))
    raw = np.clip(raw, 0, 32767)
    voltage = raw * 4.096 / 32767.0

    df = pd.DataFrame({
        "timestamp": timestamps,
        "raw": np.round(raw, 1),
        "voltage": np.round(voltage, 4),
        "moisture_pct": np.round(moisture, 2),
    })
    df.loc[s.isna().values, ["raw", "voltage"]] = np.nan
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=float, default=5,
                        help="number of simulated days")
    parser.add_argument("--interval", type=int, default=30,
                        help="sampling interval in minutes")
    parser.add_argument("--seed", type=int, default=42,
                        help="random seed for reproducibility")
    parser.add_argument("--out", default="data/moisture.csv",
                        help="output CSV path")
    args = parser.parse_args()

    df = generate(args.days, args.interval, args.seed)

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    df.to_csv(args.out, index=False)

    os.makedirs("figures", exist_ok=True)
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(df["timestamp"], df["moisture_pct"], ".", markersize=2)
    ax.set_xlabel("Time")
    ax.set_ylabel("Soil moisture (%)")
    ax.set_title("Simulated soil moisture dataset")
    fig.tight_layout()
    fig.savefig("figures/simulated_data.png", dpi=200)

    print("Wrote %d rows to %s" % (len(df), args.out))
    print(df.head())
    print(df["moisture_pct"].describe())


if __name__ == "__main__":
    main()
