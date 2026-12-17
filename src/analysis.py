# -*- coding: utf-8 -*-
"""
Descriptive statistics and time-series visualisation.

Input : data/processed.csv
Output: figures/descriptive_statistics.csv
        figures/time_series.png
        figures/daily_pattern.png
"""

import os

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    os.makedirs("figures", exist_ok=True)

    df = pd.read_csv("data/processed.csv", parse_dates=["timestamp"])

    stats = df[["moisture_pct", "moving_avg", "median_filter"]].describe()
    print(stats)
    stats.to_csv("figures/descriptive_statistics.csv")

    # Raw signal versus the two denoising methods.
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(df["timestamp"], df["moisture_pct"],
            alpha=0.35, label="Raw")
    ax.plot(df["timestamp"], df["moving_avg"],
            label="Moving average")
    ax.plot(df["timestamp"], df["median_filter"],
            label="Median filter")
    ax.set_xlabel("Time")
    ax.set_ylabel("Soil moisture (%)")
    ax.set_title("Soil Moisture Time Series")
    ax.legend()
    fig.tight_layout()
    fig.savefig("figures/time_series.png", dpi=200)

    # Average daily pattern.
    df["hour"] = df["timestamp"].dt.hour
    hourly = df.groupby("hour")["moving_avg"].mean()

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(hourly.index, hourly.values, marker="o")
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Mean soil moisture (%)")
    ax.set_title("Average Daily Moisture Pattern")
    fig.tight_layout()
    fig.savefig("figures/daily_pattern.png", dpi=200)

    print("Figures saved to figures/")


if __name__ == "__main__":
    main()
