# -*- coding: utf-8 -*-
"""
Linear regression for a 12-hour soil-moisture forecast.

At 30-minute sampling, 12 hours = 24 steps. The model uses lagged moisture
values as features and is evaluated with a chronological train/test split.

Input : data/processed.csv
Output: figures/linear_regression.png
        figures/regression_metrics.txt
"""

import os

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
)

HORIZON = 24          # 24 * 30 min = 12 hours
TRAIN_RATIO = 0.8
LAGS = [0, 2, 4, 12, 24, 48]   # 0, 1, 2, 6, 12, 24 hours ago


def main():
    os.makedirs("figures", exist_ok=True)

    df = pd.read_csv("data/processed.csv", parse_dates=["timestamp"])
    d = df[["timestamp", "moisture_norm"]].copy()

    for lag in LAGS:
        d["lag%d" % lag] = d["moisture_norm"].shift(lag)

    d["target"] = d["moisture_norm"].shift(-HORIZON)
    d = d.dropna().reset_index(drop=True)

    features = ["lag%d" % lag for lag in LAGS]
    split = int(len(d) * TRAIN_RATIO)

    X_train = d[features].iloc[:split]
    X_test = d[features].iloc[split:]
    y_train = d["target"].iloc[:split]
    y_test = d["target"].iloc[split:]

    model = LinearRegression()
    model.fit(X_train, y_train)
    pred = model.predict(X_test)

    rmse = np.sqrt(mean_squared_error(y_test, pred))
    mae = mean_absolute_error(y_test, pred)
    r2 = r2_score(y_test, pred)

    # Convert normalised error back to percentage points.
    y_min = df["moving_avg"].min()
    y_max = df["moving_avg"].max()
    scale = y_max - y_min

    lines = [
        "Linear Regression (12-hour forecast)",
        "RMSE = %.4f (about %.2f percentage points)" % (rmse, rmse * scale),
        "MAE  = %.4f (about %.2f percentage points)" % (mae, mae * scale),
        "R2   = %.4f" % r2,
        "Training samples = %d" % len(X_train),
        "Test samples     = %d" % len(X_test),
    ]
    text = "\n".join(lines)
    print(text)
    with open("figures/regression_metrics.txt", "w") as f:
        f.write(text + "\n")

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(d["timestamp"].iloc[split:], y_test.values, label="Actual")
    ax.plot(d["timestamp"].iloc[split:], pred,
            label="Predicted (12 h ahead)")
    ax.set_xlabel("Time")
    ax.set_ylabel("Normalised soil moisture")
    ax.set_title("Linear Regression: Actual vs Predicted")
    ax.legend()
    fig.tight_layout()
    fig.savefig("figures/linear_regression.png", dpi=200)

    print("Figure saved to figures/linear_regression.png")


if __name__ == "__main__":
    main()
