#!/usr/bin/env python3
"""End-to-end analysis for Project Semester 3 in a single file.

Stages
------
1. Load and clean the raw log (or generate a demo dataset with --demo).
2. Denoise, normalise and describe the data.
3. Linear regression, 12-hour forecast.
4. LSTM, one-step and recursive 12-hour forecast.

Examples
--------
    python analysis.py --demo            # simulate data and run everything
    python analysis.py                   # use data/raw/public_plant_log.csv
    python analysis.py --skip-lstm       # skip the LSTM stage
"""

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
RAW = BASE / "data" / "raw" / "soil_log.csv"
PUBLIC = BASE / "data" / "raw" / "public_plant_log.csv"
SIM = BASE / "data" / "raw" / "mock_log.csv"
PROC = BASE / "data" / "processed"
IMG = BASE / "docs" / "images"

INTERVAL = 30          # minutes between samples
HORIZON = 24           # 24 x 30 min = 12 hours
LAGS = 8               # 4 hours of history for the regression
WINDOW = 48            # 24 hours of history for the LSTM
SEED = 42
HIDDEN = 32            # LSTM hidden units
EPOCHS = 150           # LSTM training epochs
LEARNING_RATE = 0.01

CHANNELS = ["soil_moisture", "temperature", "humidity"]

for _folder in (RAW.parent, PROC, IMG):
    _folder.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------- #
# 1. data
# --------------------------------------------------------------------------- #
def make_demo(hours: float = 168) -> Path:
    """Write a realistic simulated dataset and return its path."""
    end = pd.Timestamp.now().floor(f"{INTERVAL}min")
    count = int(hours * 60 / INTERVAL) + 1
    start = end - pd.Timedelta(minutes=INTERVAL * (count - 1))
    rng = np.random.default_rng(SEED)
    spikes = {max(1, count // 5), count // 2, int(count * 0.8)}

    rows = []
    for index in range(count):
        elapsed = index * INTERVAL / 60.0
        moisture = (18 + 47 * math.exp(-elapsed / 36)
                    + 1.5 * math.sin(2 * math.pi * elapsed / 24)
                    + rng.normal(0, 0.7))
        temperature = (21 + 2.5 * math.sin(2 * math.pi * (elapsed - 9) / 24)
                       + rng.normal(0, 0.25))
        humidity = (50 - 8 * math.sin(2 * math.pi * (elapsed - 9) / 24)
                    + rng.normal(0, 1.2))
        if index in spikes:
            moisture += 6.5
        rows.append([start + pd.Timedelta(minutes=INTERVAL * index),
                     round(moisture, 2), round(temperature, 2),
                     round(humidity, 2)])

    frame = pd.DataFrame(rows, columns=["timestamp"] + CHANNELS)
    frame.to_csv(SIM, index=False)
    print(f"Demo data written: {SIM} ({len(frame)} samples)")
    return SIM


def load_clean(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    if "timestamp" not in frame.columns:
        sys.exit(f"{path} has no timestamp column")
    if "soil_moisture" not in frame.columns and "moisture_pct" in frame.columns:
        frame = frame.rename(columns={"moisture_pct": "soil_moisture"})

    frame["timestamp"] = pd.to_datetime(frame["timestamp"], errors="coerce")
    frame = (frame.dropna(subset=["timestamp"])
                  .sort_values("timestamp")
                  .drop_duplicates("timestamp")
                  .reset_index(drop=True))

    present = [c for c in CHANNELS if c in frame.columns]
    missing = {c: int(frame[c].isna().sum()) for c in present}

    for channel in CHANNELS:
        if channel in frame.columns:
            frame[channel] = pd.to_numeric(frame[channel], errors="coerce")

    frame = frame.set_index("timestamp")
    for channel in present:
        if frame[channel].notna().any():
            frame[channel] = (frame[channel]
                              .interpolate(method="time", limit=2)
                              .ffill().bfill())
    frame = frame.reset_index()

    for channel in ("temperature", "humidity"):
        if channel in frame.columns and frame[channel].isna().all():
            frame = frame.drop(columns=[channel])

    print(f"Loaded {len(frame)} samples from {path}")
    print(f"Period: {frame['timestamp'].min()} -> {frame['timestamp'].max()}")
    print(f"Missing values before repair: {missing}")
    return frame


def denoise(frame: pd.DataFrame) -> pd.DataFrame:
    frame["soil_moisture_raw"] = frame["soil_moisture"]
    median = frame["soil_moisture"].rolling(5, center=True, min_periods=1).median()
    frame["soil_moisture"] = (median.rolling(3, center=True, min_periods=1)
                              .mean().clip(0, 100))
    removed = (frame["soil_moisture_raw"] - frame["soil_moisture"]).abs()
    print(f"Denoising removed spikes up to {removed.max():.2f} pp")
    return frame


def describe(frame: pd.DataFrame) -> None:
    columns = [c for c in ("soil_moisture_raw", "temperature", "humidity")
               if c in frame.columns]
    stats = frame[columns].describe().T.rename(columns={"50%": "median"})
    stats.to_csv(PROC / "descriptive_stats.csv", float_format="%.3f")
    print("\nDescriptive statistics")
    print(stats.round(2).to_string())


def normalise(frame: pd.DataFrame):
    scaled = pd.DataFrame({"timestamp": frame["timestamp"]})
    params = {}
    for channel in CHANNELS:
        if channel not in frame.columns:
            continue
        low, high = float(frame[channel].min()), float(frame[channel].max())
        span = high - low if high > low else 1.0
        scaled[f"{channel}_scaled"] = (frame[channel] - low) / span
        params[channel] = {"min": low, "max": high}

    with open(PROC / "scaler_params.json", "w", encoding="utf-8") as handle:
        json.dump(params, handle, indent=2)
    return scaled, params


# --------------------------------------------------------------------------- #
# 2. figures
# --------------------------------------------------------------------------- #
def plot_overview(frame: pd.DataFrame, scaled: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(frame["timestamp"], frame["soil_moisture_raw"], color="#9ecae1",
            linewidth=0.9, label="Raw reading")
    ax.plot(frame["timestamp"], frame["soil_moisture"], color="#08519c",
            linewidth=1.8, label="Denoised")
    ax.set_title("Soil moisture: raw versus denoised")
    ax.set_xlabel("Time")
    ax.set_ylabel("Soil moisture index (%)")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(IMG / "01_raw_vs_denoised.png", dpi=200)
    plt.close(fig)

    if "temperature" in frame.columns and "humidity" in frame.columns:
        fig, ax1 = plt.subplots(figsize=(9, 4))
        ax1.plot(frame["timestamp"], frame["temperature"], color="#d94801",
                 linewidth=1.5)
        ax1.set_xlabel("Time")
        ax1.set_ylabel("Temperature (C)", color="#d94801")
        ax1.tick_params(axis="y", labelcolor="#d94801")

        ax2 = ax1.twinx()
        ax2.plot(frame["timestamp"], frame["humidity"], color="#2171b5",
                 linewidth=1.5)
        ax2.set_ylabel("Relative humidity (%)", color="#2171b5")
        ax2.tick_params(axis="y", labelcolor="#2171b5")

        ax1.set_title("Temperature and relative humidity over time")
        ax1.grid(alpha=0.3)
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(IMG / "02_climate.png", dpi=200)
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4))
    for column in [c for c in scaled.columns if c.endswith("_scaled")]:
        ax.plot(scaled["timestamp"], scaled[column], linewidth=1.4,
                label=column.replace("_scaled", ""))
    ax.set_title("Min-max normalised channels (range 0-1)")
    ax.set_xlabel("Time")
    ax.set_ylabel("Normalised value")
    ax.legend(frameon=False, ncol=3)
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(IMG / "03_normalised.png", dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 3. linear regression
# --------------------------------------------------------------------------- #
def scores(actual: np.ndarray, predicted: np.ndarray):
    error = actual - predicted
    rmse = float(np.sqrt(np.mean(error ** 2)))
    mae = float(np.mean(np.abs(error)))
    total = float(np.sum((actual - actual.mean()) ** 2))
    r2 = 1 - float(np.sum(error ** 2)) / total if total else float("nan")
    return rmse, mae, r2


def run_regression(frame: pd.DataFrame) -> None:
    data = frame.set_index("timestamp").sort_index()

    design = pd.DataFrame(index=data.index)
    for lag in range(1, LAGS + 1):
        design[f"lag_{lag}"] = data["soil_moisture"].shift(lag)
    design["rolling_mean"] = data["soil_moisture"].rolling(6).mean()
    for channel in ("temperature", "humidity"):
        if channel in data.columns:
            design[channel] = data[channel]

    hour = data.index.hour + data.index.minute / 60.0
    design["hour_sin"] = np.sin(2 * np.pi * hour / 24.0)
    design["hour_cos"] = np.cos(2 * np.pi * hour / 24.0)
    design["target"] = data["soil_moisture"].shift(-HORIZON)
    design = design.dropna()

    X = design.drop(columns=["target"]).to_numpy(float)
    y = design["target"].to_numpy(float)
    split = int(len(design) * 0.8)
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    train = np.column_stack([np.ones(len(X_train)), X_train])
    coefficients, *_ = np.linalg.lstsq(train, y_train, rcond=None)
    test = np.column_stack([np.ones(len(X_test)), X_test])
    prediction = test @ coefficients

    rmse, mae, r2 = scores(y_test, prediction)
    print(f"\nRegression: train={len(X_train)} test={len(X_test)}")
    print(f"RMSE={rmse:.3f}  MAE={mae:.3f}  R2={r2:.3f}")

    with open(PROC / "metrics_regression.json", "w", encoding="utf-8") as handle:
        json.dump({"model": "linear_regression",
                   "horizon_hours": HORIZON * INTERVAL / 60,
                   "n_train": int(len(X_train)),
                   "n_test": int(len(X_test)),
                   "rmse": round(rmse, 3),
                   "mae": round(mae, 3),
                   "r2": round(r2, 3),
                   "features": list(design.drop(columns=["target"]).columns)},
                  handle, indent=2)

    timestamps = design.index[split:]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(timestamps, y_test, color="#08519c", linewidth=1.6,
            label="Measured")
    ax.plot(timestamps, prediction, color="#d94801", linewidth=1.6,
            linestyle="--", label="Predicted (12 h ahead)")
    ax.set_title(f"Linear regression forecast (RMSE = {rmse:.2f}, R2 = {r2:.2f})")
    ax.set_xlabel("Time")
    ax.set_ylabel("Soil moisture index (%)")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(IMG / "04_regression_forecast.png", dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 4. LSTM
# --------------------------------------------------------------------------- #
def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


class NumpyLSTM:
    """Single-layer LSTM with Adam optimiser, implemented in NumPy.

    Keeping this small lets the whole pipeline run without TensorFlow.
    """

    def __init__(self, hidden: int = HIDDEN, seed: int = SEED):
        rng = np.random.default_rng(seed)
        self.hidden = hidden
        size = 4 * hidden
        self.Wx = rng.normal(0, 0.1, (size, 1))
        self.Wh = rng.normal(0, 0.1, (size, hidden))
        self.b = np.zeros(size)
        self.Wy = rng.normal(0, 0.1, (1, hidden))
        self.by = np.zeros(1)
        self.params = [self.Wx, self.Wh, self.b, self.Wy, self.by]
        self.m = [np.zeros_like(p) for p in self.params]
        self.v = [np.zeros_like(p) for p in self.params]
        self.t = 0

    def forward(self, x):
        batch, steps, _ = x.shape
        h = np.zeros((batch, self.hidden))
        c = np.zeros((batch, self.hidden))
        cache = []
        for step in range(steps):
            xt = x[:, step, :]
            h_prev, c_prev = h, c
            z = xt @ self.Wx.T + h @ self.Wh.T + self.b
            i = sigmoid(z[:, :self.hidden])
            f = sigmoid(z[:, self.hidden:2 * self.hidden])
            o = sigmoid(z[:, 2 * self.hidden:3 * self.hidden])
            g = np.tanh(z[:, 3 * self.hidden:])
            c = f * c_prev + i * g
            h = o * np.tanh(c)
            cache.append((xt, h_prev, c_prev, i, f, o, g, c))
        y = h @ self.Wy.T + self.by
        return y, cache, h

    def backward(self, cache, h, y, target):
        batch = y.shape[0]
        dy = 2.0 * (y - target.reshape(-1, 1)) / batch
        dWx = np.zeros_like(self.Wx)
        dWh = np.zeros_like(self.Wh)
        db = np.zeros_like(self.b)
        dWy = dy.T @ h
        dby = dy.sum(axis=0)
        dh = dy @ self.Wy
        dc_next = np.zeros((batch, self.hidden))
        for xt, h_prev, c_prev, i, f, o, g, c in reversed(cache):
            do = dh * np.tanh(c)
            dc = dh * o * (1 - np.tanh(c) ** 2) + dc_next
            di = dc * g
            df = dc * c_prev
            dg = dc * i
            dc_next = dc * f
            da = np.concatenate([
                di * i * (1 - i),
                df * f * (1 - f),
                do * o * (1 - o),
                dg * (1 - g ** 2),
            ], axis=1)
            dWx += da.T @ xt
            dWh += da.T @ h_prev
            db += da.sum(axis=0)
            dh = da @ self.Wh
        return [dWx, dWh, db, dWy, dby]

    def adam(self, grads):
        self.t += 1
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        for index, (parameter, gradient) in enumerate(zip(self.params, grads)):
            self.m[index] = beta1 * self.m[index] + (1 - beta1) * gradient
            self.v[index] = beta2 * self.v[index] + (1 - beta2) * gradient ** 2
            m_hat = self.m[index] / (1 - beta1 ** self.t)
            v_hat = self.v[index] / (1 - beta2 ** self.t)
            parameter -= LEARNING_RATE * m_hat / (np.sqrt(v_hat) + eps)

    def fit(self, x, y, epochs=EPOCHS, verbose=False):
        for epoch in range(epochs):
            prediction, cache, h = self.forward(x)
            loss = float(np.mean((prediction - y.reshape(-1, 1)) ** 2))
            self.adam(self.backward(cache, h, prediction, y))
            if verbose and (epoch + 1) % 50 == 0:
                print(f"  LSTM epoch {epoch + 1}/{epochs} loss={loss:.6f}")

    def predict(self, x):
        return self.forward(x)[0]


def make_windows(series: np.ndarray, window: int):
    X, y = [], []
    for index in range(window, len(series)):
        X.append(series[index - window:index])
        y.append(series[index])
    return (np.array(X, dtype="float32").reshape(-1, window, 1),
            np.array(y, dtype="float32"))


def recursive_forecast(model, history: np.ndarray, steps: int) -> np.ndarray:
    window = history.copy()
    output = []
    for _ in range(steps):
        value = float(model.predict(window.reshape(1, -1, 1))[0, 0])
        output.append(value)
        window = np.append(window[1:], value)
    return np.array(output)


def run_lstm(scaled: pd.DataFrame, params: dict) -> None:
    series = scaled["soil_moisture_scaled"].to_numpy(dtype="float32")
    low = params["soil_moisture"]["min"]
    high = params["soil_moisture"]["max"]
    span = high - low if high > low else 1.0

    X, y = make_windows(series, WINDOW)
    split = int(len(X) * 0.8)
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    model = NumpyLSTM()
    model.fit(X_train, y_train, verbose=True)

    predicted = model.predict(X_test).ravel()
    rmse = float(np.sqrt(np.mean((y_test - predicted) ** 2))) * span
    mae = float(np.mean(np.abs(y_test - predicted))) * span

    origin = len(series) - HORIZON
    history = series[origin - WINDOW:origin]
    forecast = recursive_forecast(model, history, HORIZON)
    actual = series[origin:origin + HORIZON]
    horizon_rmse = float(np.sqrt(np.mean(((forecast - actual) * span) ** 2)))

    print(f"\nLSTM: one-step RMSE={rmse:.3f}  MAE={mae:.3f}  "
          f"12h RMSE={horizon_rmse:.3f}")

    with open(PROC / "metrics_lstm.json", "w", encoding="utf-8") as handle:
        json.dump({"model": "lstm",
                   "implementation": "numpy",
                   "hidden_units": HIDDEN,
                   "window_hours": WINDOW * INTERVAL / 60,
                   "horizon_hours": HORIZON * INTERVAL / 60,
                   "n_train": int(len(X_train)),
                   "n_test": int(len(X_test)),
                   "one_step_rmse": round(rmse, 3),
                   "one_step_mae": round(mae, 3),
                   "forecast_12h_rmse": round(horizon_rmse, 3)},
                  handle, indent=2)

    test_time = scaled["timestamp"].iloc[WINDOW + split:].reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(test_time, y_test * span + low, color="#08519c", linewidth=1.6,
            label="Measured")
    ax.plot(test_time, predicted * span + low, color="#238b45", linewidth=1.6,
            linestyle="--", label="LSTM one-step prediction")
    ax.set_title(f"LSTM one-step prediction (RMSE = {rmse:.2f})")
    ax.set_xlabel("Time")
    ax.set_ylabel("Soil moisture index (%)")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(IMG / "05_lstm_onestep.png", dpi=200)
    plt.close(fig)

    horizon_time = scaled["timestamp"].iloc[origin:origin + HORIZON]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(horizon_time, actual * span + low, color="#08519c", linewidth=1.8,
            marker="o", markersize=3, label="Measured")
    ax.plot(horizon_time, forecast * span + low, color="#d94801",
            linewidth=1.8, linestyle="--", marker="s", markersize=3,
            label="LSTM 12-hour forecast")
    ax.set_title(f"Recursive 12-hour forecast (RMSE = {horizon_rmse:.2f})")
    ax.set_xlabel("Time")
    ax.set_ylabel("Soil moisture index (%)")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(IMG / "06_lstm_12h_forecast.png", dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- #
def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true",
                        help="generate simulated data and analyse it")
    parser.add_argument("--input", default=None, help="raw CSV path")
    parser.add_argument("--skip-lstm", action="store_true",
                        help="do not run the LSTM stage")
    args = parser.parse_args(argv)

    if args.demo:
        path = make_demo()
    elif args.input:
        path = Path(args.input)
    elif PUBLIC.exists():
        path = PUBLIC
    elif RAW.exists():
        path = RAW
    elif SIM.exists():
        print("[warn] using simulated data - state this in the report")
        path = SIM
    else:
        sys.exit("No data found. Run with --demo or collect real data first.")

    frame = denoise(load_clean(path))
    describe(frame)

    columns = ["timestamp", "soil_moisture_raw", "soil_moisture"]
    columns += [c for c in ("temperature", "humidity") if c in frame.columns]
    frame[columns].to_csv(PROC / "soil_clean.csv", index=False,
                          float_format="%.3f")

    scaled, params = normalise(frame)
    scaled.to_csv(PROC / "soil_scaled.csv", index=False, float_format="%.6f")

    plot_overview(frame, scaled)
    run_regression(frame)

    if not args.skip_lstm:
        run_lstm(scaled, params)

    print(f"\nData:    {PROC}")
    print(f"Figures: {IMG}")


if __name__ == "__main__":
    main()
