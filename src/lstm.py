# -*- coding: utf-8 -*-
"""
Lightweight LSTM for soil-moisture prediction.

The model uses two kinds of input at every time step:
    1. normalised soil moisture
    2. time-of-day encoded as sin/cos

The time features let the model learn the daily evaporation cycle, which is
important for recursive multi-step forecasting.

Input : data/processed.csv
Output: models/lstm.pt
        figures/lstm_prediction.png
        figures/lstm_12h_forecast.png
        figures/lstm_metrics.txt
"""

import os

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
)

WINDOW = 48
FORECAST_STEPS = 24
TRAIN_RATIO = 0.8
EPOCHS = 50
BATCH_SIZE = 32
SEED = 42

torch.manual_seed(SEED)
np.random.seed(SEED)


class LSTMModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.lstm = nn.LSTM(input_size=3, hidden_size=32, batch_first=True)
        self.dropout = nn.Dropout(0.2)
        self.fc = nn.Linear(32, 1)

    def forward(self, x):
        out, _ = self.lstm(x)
        out = self.dropout(out[:, -1, :])
        # Residual connection: start from the last observed moisture value
        # and let the LSTM learn the change.
        last = x[:, -1, 0:1]
        return last + self.fc(out)


def make_time_features(timestamps):
    hours = (
        timestamps.dt.hour + timestamps.dt.minute / 60.0
    ).values.astype(np.float32)
    sin_t = np.sin(2 * np.pi * hours / 24.0)
    cos_t = np.cos(2 * np.pi * hours / 24.0)
    return np.stack([sin_t, cos_t], axis=1)


def recursive_forecast(model, moisture_history, time_history,
                       future_time, steps):
    model.eval()
    moist = list(moisture_history[-WINDOW:])
    times = list(time_history[-WINDOW:])
    preds = []

    with torch.no_grad():
        for k in range(steps):
            x_m = np.array(
                moist[-WINDOW:], dtype=np.float32
            )[None, :, None]
            x_t = np.array(
                times[-WINDOW:], dtype=np.float32
            )[None, :, :]
            x = np.concatenate([x_m, x_t], axis=-1)
            x = torch.from_numpy(x)
            p = model(x).item()
            preds.append(p)
            moist.append(p)
            times.append(future_time[k])

    return np.array(preds, dtype=np.float32)


def main():
    os.makedirs("models", exist_ok=True)
    os.makedirs("figures", exist_ok=True)

    df = pd.read_csv("data/processed.csv", parse_dates=["timestamp"])
    series = df["moisture_norm"].values.astype(np.float32)
    time_feat = make_time_features(df["timestamp"])

    if len(series) <= WINDOW + FORECAST_STEPS:
        raise ValueError("Not enough data for the chosen window and forecast.")

    X_moist, X_time, y = [], [], []
    for i in range(len(series) - WINDOW):
        X_moist.append(series[i:i + WINDOW])
        X_time.append(time_feat[i:i + WINDOW])
        y.append(series[i + WINDOW])

    X = np.concatenate([
        np.array(X_moist, dtype=np.float32)[..., None],
        np.array(X_time, dtype=np.float32),
    ], axis=-1)
    y = np.array(y, dtype=np.float32).reshape(-1, 1)

    split = int(len(X) * TRAIN_RATIO)
    train_ds = TensorDataset(
        torch.from_numpy(X[:split]), torch.from_numpy(y[:split])
    )
    test_ds = TensorDataset(
        torch.from_numpy(X[split:]), torch.from_numpy(y[split:])
    )
    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True)
    test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False)

    model = LSTMModel()
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.MSELoss()

    for epoch in range(EPOCHS):
        model.train()
        total_loss = 0.0
        for xb, yb in train_loader:
            optimizer.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(xb)
        if (epoch + 1) % 10 == 0:
            print("Epoch %03d | train loss = %.6f"
                  % (epoch + 1, total_loss / len(train_ds)))

    torch.save(model.state_dict(), "models/lstm.pt")

    # One-step-ahead evaluation.
    model.eval()
    preds = []
    with torch.no_grad():
        for xb, _ in test_loader:
            preds.append(model(xb).cpu().numpy())
    pred = np.concatenate(preds).ravel()
    y_true = y[split:].ravel()

    rmse = np.sqrt(mean_squared_error(y_true, pred))
    mae = mean_absolute_error(y_true, pred)
    r2 = r2_score(y_true, pred)

    baseline = X[split:, -1, 0]
    rmse_base = np.sqrt(mean_squared_error(y_true, baseline))
    mae_base = mean_absolute_error(y_true, baseline)

    lines = [
        "LSTM one-step prediction",
        "RMSE = %.4f" % rmse,
        "MAE  = %.4f" % mae,
        "R2   = %.4f" % r2,
        "Persistence baseline: RMSE = %.4f, MAE = %.4f"
        % (rmse_base, mae_base),
        "Training samples = %d" % split,
        "Test samples     = %d" % (len(X) - split),
    ]
    print("\n".join(lines))

    # Align test timestamps: sample i predicts series[i + WINDOW].
    test_start = split + WINDOW
    test_ts = df["timestamp"].values[test_start:test_start + len(y_true)]

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(test_ts, y_true, label="Actual")
    ax.plot(test_ts, pred, label="Predicted")
    ax.set_xlabel("Time")
    ax.set_ylabel("Normalised soil moisture")
    ax.set_title("LSTM: One-Step Prediction")
    ax.legend()
    fig.tight_layout()
    fig.savefig("figures/lstm_prediction.png", dpi=200)

    # Evaluate 12-hour recursive forecasts on every test window.
    start_min = split + WINDOW
    start_max = len(series) - FORECAST_STEPS
    results = []
    for start in range(start_min, start_max + 1):
        future_time = time_feat[start:start + FORECAST_STEPS]
        forecast_w = recursive_forecast(
            model,
            series[:start],
            time_feat[:start],
            future_time,
            FORECAST_STEPS,
        )
        actual_w = series[start:start + FORECAST_STEPS]
        rmse_w = np.sqrt(mean_squared_error(actual_w, forecast_w))
        mae_w = mean_absolute_error(actual_w, forecast_w)
        results.append((rmse_w, mae_w, start, forecast_w, actual_w))

    results.sort(key=lambda item: item[0])
    median = results[len(results) // 2]
    rmse_12, mae_12, plot_start, forecast, actual_future = median
    future_ts = df["timestamp"].values[
        plot_start:plot_start + FORECAST_STEPS
    ]

    rmse_mean = float(np.mean([item[0] for item in results]))
    mae_mean = float(np.mean([item[1] for item in results]))
    lines += [
        "",
        "LSTM 12-hour recursive forecast (all test windows)",
        "Mean RMSE = %.4f" % rmse_mean,
        "Mean MAE  = %.4f" % mae_mean,
        "Median-window RMSE = %.4f" % rmse_12,
        "Median-window MAE  = %.4f" % mae_12,
    ]
    with open("figures/lstm_metrics.txt", "w") as f:
        f.write("\n".join(lines) + "\n")

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(future_ts, actual_future, label="Actual")
    ax.plot(future_ts, forecast, label="12-hour forecast")
    ax.set_xlabel("Time")
    ax.set_ylabel("Normalised soil moisture")
    ax.set_title("LSTM: 12-Hour Recursive Forecast (median window)")
    ax.legend()
    fig.tight_layout()
    fig.savefig("figures/lstm_12h_forecast.png", dpi=200)

    print("Model saved to models/lstm.pt")
    print("Figures saved to figures/")


if __name__ == "__main__":
    main()
