# ProjectSem3_2025

Raspberry Pi soil-moisture monitoring and humidity-trend prediction.
Project Semester 3 coursework (NUIST / SETU).

## Overview

The project designs a Raspberry Pi 5 device with an FC-28 soil-moisture probe
and an ADS1115 analog-to-digital converter. The device logs soil moisture,
temperature and relative humidity, which are denoised, normalised and used to
fit two forecasting models:

* a linear regression model that predicts the moisture index 12 hours ahead;
* a lightweight LSTM that learns the short-term temporal pattern.

The software is managed with a single two-week Scrum sprint. The sprint
backlog, story points and burndown chart live in `docs/sprint_plan.xlsx`.

For the reported modelling experiment, a public plant-monitoring dataset is
used: 14 days of Aloe vera measurements collected by an ESP32-based system
(Fister Jr., 2023). The original five-second records were averaged into
30-minute samples. This dataset is used because dormitory power cuts prevented
a continuous 48-hour logging run on the project's own Raspberry Pi.

The repository also contains:

* `sample.py` — a standard-library simulator that writes `data/raw/mock_log.csv`;
* `hardware_logger.py` — an ADS1115 driver for short real-hardware validation,
  writing `data/raw/hardware_log.csv`;
* `tools/prepare_public_data.py` — downloads and prepares the public dataset.

## Public dataset

| Item | Value |
|---|---|
| Source | [firefly-cpp/smart-agriculture-datasets](https://github.com/firefly-cpp/smart-agriculture-datasets/tree/main/plant-monitoring-esp32) |
| File | `plant-monitoring-esp32/measures.csv` |
| Licence | CC BY-SA 4.0 |
| Citation | Fister Jr., I. (2023). *firefly-cpp/smart-agriculture-datasets: 1.0*. Zenodo. https://doi.org/10.5281/zenodo.10436752 |
| Period | 15 September 2022 to 28 September 2022 |
| Original sampling | approximately 5 seconds, 233,980 records |
| Resampled | 30-minute means, 672 samples |
| Variables | temperature, relative humidity, soil moisture, light |

The soil-moisture channel in the source file is an uncalibrated ADC reading.
`tools/prepare_public_data.py` rescales it linearly to a 0-100 relative index
using the minimum and maximum of the 30-minute series. The prepared data are
stored in `data/raw/public_plant_log.csv`; details are in
`data/raw/public_plant_log_metadata.json`.

## Hardware target

| Component | Purpose |
|---|---|
| Raspberry Pi 5 | data logger and controller |
| FC-28 soil moisture sensor | measures relative soil moisture |
| ADS1115 ADC | converts the FC-28 analog output for the Pi |
| Jumper wires, breadboard | wiring |
| Potted plant | experiment subject |

The Raspberry Pi has no analog input. The FC-28 `AO` pin must go through an
ADC. The `DO` pin only gives a wet/dry bit and is not sufficient for trend
modelling.

## Repository structure

```
.
├── sample.py                    simulated logger (standard library only)
├── hardware_logger.py           ADS1115 logger for the real FC-28 probe
├── analysis.py                  cleaning, EDA, regression, NumPy LSTM
├── data/
│   ├── raw/public_plant_log.csv       672 samples, 30-minute interval
│   ├── raw/public_plant_log_metadata.json
│   ├── raw/mock_log.csv               337-sample simulated example
│   ├── raw/hardware_log.csv           created when hardware_logger.py runs
│   └── processed/                     cleaned/scaled data, statistics, metrics
├── docs/
│   ├── sprint_plan.xlsx               product backlog, sprint backlog, burndown
│   └── images/                        figures used in the report
├── report/
│   ├── ProjectSemester3_Report.pdf
│   ├── ProjectSemester3_Report.docx
│   ├── ProjectSemester3_Demo_public.pptx
│   └── ProjectSemester3_Demo.mp4
├── tools/
│   ├── prepare_public_data.py
│   ├── build_sprint_plan.py
│   ├── plot_burndown.py
│   └── make_diagrams.py
├── requirements.txt
├── requirements-hardware.txt
└── README.md
```

## Setup

Windows (Python 3.12):

```powershell
py -3.12 -m pip install -r requirements.txt
```

Raspberry Pi OS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`sample.py` needs only the Python standard library. The other scripts require
the packages in `requirements.txt`; the real ADS1115 logger additionally needs
`smbus2` from `requirements-hardware.txt`.

## Usage

### 1. Prepare the public dataset

```bash
python tools/prepare_public_data.py
```

This downloads the source CSV from GitHub and writes
`data/raw/public_plant_log.csv` (672 rows). If the source file is already on
disk, pass it with `--source path/to/measures.csv`.

### 2. Run the analysis

```bash
python analysis.py               # uses data/raw/public_plant_log.csv
python analysis.py --demo        # regenerates the simulated dataset and analyses it
```

The script performs cleaning, denoising, min-max normalisation, descriptive
statistics, six figures, the linear regression forecast and the LSTM forecast.
The LSTM is implemented in NumPy, so TensorFlow is not required.

Outputs:

| Path | Content |
|---|---|
| `data/processed/soil_clean.csv` | cleaned series |
| `data/processed/soil_scaled.csv` | normalised channels |
| `data/processed/descriptive_stats.csv` | mean, std, min, median, max |
| `data/processed/metrics_*.json` | model errors |
| `docs/images/0*.png` | figures for the report |

### 3. Short hardware validation (optional)

If the ADS1115 converter is connected:

```bash
pip install -r requirements-hardware.txt
python3 hardware_logger.py --check           # verify wiring
python3 hardware_logger.py --once            # one row
python3 hardware_logger.py --interval 60     # short validation run
```

Real diagnostics go to `data/raw/hardware_log.csv` and remain separate from
the public modelling dataset.

### 4. Sprint plan and burndown figure

```bash
python tools/build_sprint_plan.py
python tools/plot_burndown.py
```

## Results

On the 672-sample public dataset:

| Model | Horizon | RMSE | MAE | R2 |
|---|---|---|---|---|
| Linear regression | 12 h | 11.018 index points | 8.658 index points | 0.111 |
| LSTM (one-step) | 30 min | 3.550 index points | 1.813 index points | - |
| LSTM (recursive) | 12 h | 25.850 index points | - | - |

The linear model gives the lower 12-hour error; the LSTM is much stronger for
one-step prediction but accumulates error in the recursive 12-hour forecast.
Figures are regenerated by `analysis.py`, so every number in the report can be
traced back to a command.

## Author

Lin Xia — NUIST ID 202583890024, SETU ID 20119467
Email: 18014911082@163.com
