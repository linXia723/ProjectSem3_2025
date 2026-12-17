# -*- coding: utf-8 -*-
"""
Clean, denoise and normalise the soil-moisture dataset.

Input : data/moisture.csv   (timestamp, raw, voltage, moisture_pct)
Output: data/processed.csv  (timestamp, moisture_pct, moving_avg,
                             median_filter, moisture_norm)
"""

import os

import numpy as np
import pandas as pd
from scipy.signal import medfilt
from sklearn.preprocessing import MinMaxScaler

INPUT = "data/moisture.csv"
OUTPUT = "data/processed.csv"
RESAMPLE_RULE = "30min"


def main():
    df = pd.read_csv(INPUT, parse_dates=["timestamp"])
    df = df.sort_values("timestamp").drop_duplicates("timestamp")

    # Put the readings on a fixed time grid.
    df = df.set_index("timestamp").resample(RESAMPLE_RULE).mean()

    # Interpolate missing values in both directions.
    df["moisture_pct"] = (
        df["moisture_pct"].interpolate(limit_direction="both")
    )

    # Denoising method 1: moving average (5 points = 2.5 hours at 30 min).
    df["moving_avg"] = (
        df["moisture_pct"]
        .rolling(window=5, center=True, min_periods=1)
        .mean()
    )

    # Denoising method 2: median filter (robust to spikes).
    filled = df["moisture_pct"].ffill().bfill()
    df["median_filter"] = medfilt(filled.values, kernel_size=5)

    # Normalise to [0, 1].
    scaler = MinMaxScaler()
    df["moisture_norm"] = (
        scaler.fit_transform(df[["moving_avg"]]).ravel()
    )

    df = df.reset_index()
    df = df[[
        "timestamp",
        "moisture_pct",
        "moving_avg",
        "median_filter",
        "moisture_norm",
    ]]
    df.to_csv(OUTPUT, index=False)

    print("Processed data saved to %s" % OUTPUT)
    print(df[["moisture_pct", "moving_avg", "median_filter"]].describe())


if __name__ == "__main__":
    main()
