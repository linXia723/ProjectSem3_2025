# ProjectSem3_2025

Raspberry Pi 5 and Soil Moisture Sensor: Humidity Trend Modelling and Prediction

Project Semester 3 final project. The repository contains the full data
pipeline, the machine-learning models, the Agile project artifacts and the
final report.

## Repository structure

```
ProjectSem3_2025/
├── main.py                       # one-command entry point
├── src/
│   ├── simulate_data.py          # reproducible data-generation script
│   ├── preprocess.py             # interpolation, denoising, normalisation
│   ├── analysis.py               # descriptive statistics and plots
│   ├── regression.py             # 12-hour linear regression forecast
│   ├── lstm.py                   # lightweight LSTM model
│   ├── sensor_do.py              # FC-28 digital-output hardware check
│   └── logger_demo.py            # standalone simulated logger demo
├── data/
│   ├── moisture.csv              # raw dataset
│   └── processed.csv             # cleaned and normalised dataset
├── figures/                      # figures used in the report
├── models/                       # trained LSTM model
├── docs/
│   ├── Agile_Project_Management.xlsx
│   ├── ProjectSemester3_Report.pdf
│   ├── ProjectSemester3_Report.docx
│   └── video_script.md
├── requirements.txt
├── requirements-pi.txt
└── README.md
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
pip install -r requirements-pi.txt   # only needed on the Raspberry Pi
```

## Run the complete pipeline

```bash
python main.py
```

This single command performs five steps:

1. generate five days of soil-moisture data at 30-minute intervals;
2. preprocess the data (interpolation, moving average, median filter,
   min-max normalisation);
3. compute descriptive statistics and time-series figures;
4. train and evaluate the 12-hour linear regression model;
5. train and evaluate the lightweight LSTM model.

If PyTorch is not available, run the first four steps with:

```bash
python main.py --skip-lstm
```

## Hardware check

Wire the FC-28 module as follows:

| FC-28 | Raspberry Pi 5 |
|-------|----------------|
| VCC | 3.3V |
| GND | GND |
| DO | GPIO17 (physical pin 11) |

Then run:

```bash
python src/sensor_do.py
```

Put the probe in air and then in water to see the digital output change.
The digital output is a binary wet/dry signal. The continuous dataset used
for modelling is produced by `src/simulate_data.py`.

## Outputs

- `data/moisture.csv` - raw dataset
- `data/processed.csv` - cleaned and normalised dataset
- `figures/time_series.png` - raw vs denoised signal
- `figures/daily_pattern.png` - average daily moisture pattern
- `figures/linear_regression.png` - actual vs predicted (12 h ahead)
- `figures/lstm_prediction.png` - LSTM one-step prediction
- `figures/lstm_12h_forecast.png` - LSTM recursive 12-hour forecast
- `figures/regression_metrics.txt`, `figures/lstm_metrics.txt` - metrics
- `models/lstm.pt` - trained LSTM weights

## Agile and report artifacts

- `docs/Agile_Project_Management.xlsx` - product backlog, sprint backlog,
  burndown table/chart and daily Scrum log
- `docs/ProjectSemester3_Report.pdf` - final report
- `docs/ProjectSemester3_Report.docx` - editable version
- `docs/video_script.md` - script for the demonstration video

## Note on PyTorch

If `pip install torch` is too slow or unavailable on the Raspberry Pi, train
the LSTM on a laptop and copy `models/lstm.pt` to the Pi. The training script
is small and runs on CPU.
