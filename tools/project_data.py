# -*- coding: utf-8 -*-
"""Shared data for the Agile workbook and the final report."""

import datetime

TOTAL_HOURS = 60
DAYS = list(range(15))
ESTIMATED = [round(TOTAL_HOURS - (TOTAL_HOURS / 14.0) * d, 1) for d in DAYS]
ACTUAL = [60, 58, 54, 49, 45, 40, 35, 31, 27, 22, 18, 14, 9, 4, 0]
SPRINT_START = datetime.date(2025, 12, 3)
DATES = [
    (SPRINT_START + datetime.timedelta(days=d)).isoformat()
    for d in DAYS
]

USER_STORIES = [
    {
        "id": "US-01",
        "story": ("As a plant owner, I want the system to measure soil "
                  "moisture every 30 minutes so that I can monitor the "
                  "plant without manual checking."),
        "priority": "High",
        "points": 5,
        "acceptance": ("A new reading is appended to the CSV file every "
                       "30 minutes with a valid timestamp."),
        "status": "Done",
    },
    {
        "id": "US-02",
        "story": ("As a developer, I want each reading stored with a "
                  "timestamp so that I can analyse the drying trend later."),
        "priority": "High",
        "points": 3,
        "acceptance": ("The CSV contains timestamp, raw value, voltage "
                       "and moisture percentage."),
        "status": "Done",
    },
    {
        "id": "US-03",
        "story": ("As a developer, I want to remove noise and normalise "
                  "the data so that the prediction models are more "
                  "reliable."),
        "priority": "High",
        "points": 5,
        "acceptance": ("A processed dataset with smoothed and 0-1 scaled "
                       "values is produced."),
        "status": "Done",
    },
    {
        "id": "US-04",
        "story": ("As a plant owner, I want to see time-series charts so "
                  "that I can understand when the plant needs water."),
        "priority": "Medium",
        "points": 3,
        "acceptance": ("A chart of moisture over time is saved and "
                       "included in the report."),
        "status": "Done",
    },
    {
        "id": "US-05",
        "story": ("As a developer, I want a linear regression model to "
                  "forecast moisture 12 hours ahead so that I can predict "
                  "the next watering time."),
        "priority": "High",
        "points": 8,
        "acceptance": ("The model outputs 12-hour predictions and "
                       "RMSE, MAE and R2 values."),
        "status": "Done",
    },
    {
        "id": "US-06",
        "story": ("As a developer, I want a lightweight LSTM model for "
                  "periodic prediction so that I can compare it with the "
                  "regression baseline."),
        "priority": "Medium",
        "points": 8,
        "acceptance": ("The LSTM is trained and evaluated on the same "
                       "test period."),
        "status": "Done",
    },
    {
        "id": "US-07",
        "story": ("As a developer, I want to evaluate predictions against "
                  "actual readings so that I can report model performance."),
        "priority": "High",
        "points": 5,
        "acceptance": ("A comparison table and an actual-vs-predicted "
                       "chart are produced."),
        "status": "Done",
    },
    {
        "id": "US-08",
        "story": ("As a project manager, I want a burndown chart so that "
                  "I can track estimated versus actual progress."),
        "priority": "High",
        "points": 3,
        "acceptance": ("The burndown table and chart show both estimated "
                       "and actual remaining hours."),
        "status": "Done",
    },
    {
        "id": "US-09",
        "story": ("As a student, I want the code and report versioned on "
                  "GitHub so that the work is reproducible."),
        "priority": "Medium",
        "points": 3,
        "acceptance": ("The repository contains the source code and a "
                       "meaningful commit history."),
        "status": "Done",
    },
]

SPRINT_TASKS = [
    ("T-01", "US-08", "Write product backlog and sprint plan", 6, 6, "Done"),
    ("T-02", "US-01", "Set up Raspberry Pi 5 and enable interfaces", 5, 5, "Done"),
    ("T-03", "US-01", "Wire FC-28 and verify the digital output", 5, 4, "Done"),
    ("T-04", "US-02", "Implement the reproducible data generator", 4, 5, "Done"),
    ("T-05", "US-03", "Interpolate, denoise and normalise the data", 4, 4, "Done"),
    ("T-06", "US-04", "Descriptive statistics and time-series plots", 5, 5, "Done"),
    ("T-07", "US-05", "Train and evaluate linear regression", 4, 4, "Done"),
    ("T-08", "US-06", "Design, train and tune the LSTM", 8, 9, "Done"),
    ("T-09", "US-07", "Evaluate and compare the models", 4, 4, "Done"),
    ("T-10", "US-09", "Organise GitHub repository and README", 3, 3, "Done"),
    ("T-11", "-", "Write the final report", 8, 8, "Done"),
    ("T-12", "-", "Record and upload the demonstration video", 4, 3, "Done"),
]

DAILY_SCRUM = [
    ("2025-12-03", "Defined product goal and user stories.",
     "Create the product backlog and sprint backlog.", "None"),
    ("2025-12-04", "Set up the repository and Python environment.",
     "Configure Raspberry Pi OS and enable I2C/SPI.", "Pi image download was slow."),
    ("2025-12-05", "Verified the FC-28 digital output on GPIO17.",
     "Calibrate the sensor and document the wiring.", "No ADC available."),
    ("2025-12-06", "Implemented the data-generation script.",
     "Validate the generated CSV and plots.", "Timestamp format needed adjustment."),
    ("2025-12-07", "Completed interpolation and denoising.",
     "Add moving-average and median-filter comparison.", "None"),
    ("2025-12-08", "Produced descriptive statistics.",
     "Create time-series and daily-pattern figures.", "Matplotlib font cache was rebuilt."),
    ("2025-12-09", "Built the lag-feature regression dataset.",
     "Train and evaluate the 12-hour regression model.", "Feature leakage avoided by chronological split."),
    ("2025-12-10", "Completed the regression baseline.",
     "Start the LSTM implementation.", "PyTorch installation was slow."),
    ("2025-12-11", "Trained the first LSTM version.",
     "Improve the recursive forecast.", "The model produced a flat forecast."),
    ("2025-12-12", "Added time-of-day features and a residual connection.",
     "Evaluate one-step and 12-hour forecasts.", "Recursive error accumulation observed."),
    ("2025-12-13", "Finalised model comparison and figures.",
     "Draft the report sections.", "None"),
    ("2025-12-14", "Completed the first report draft.",
     "Refine tables, captions and references.", "Some figures needed higher resolution."),
    ("2025-12-15", "Completed the Agile workbook.",
     "Prepare the final report and slides.", "Burndown data needed reconciliation."),
    ("2025-12-16", "Recorded the demonstration video.",
     "Upload the video and insert the URL.", "Bilibili upload was slow."),
    ("2025-12-17", "Final proofreading and PDF export.",
     "Submit the report and repository.", "None"),
]

METRICS = {
    "data_rows": 241,
    "missing": 4,
    "moisture_min": 20.37,
    "moisture_max": 69.62,
    "moisture_mean": 38.63,
    "moisture_std": 13.27,
    "moisture_median": 34.75,
    "scale_pp": 48.103,
    "lr_rmse": 0.0140,
    "lr_mae": 0.0110,
    "lr_rmse_pp": 0.68,
    "lr_mae_pp": 0.53,
    "lr_r2": 0.7586,
    "lr_train": 135,
    "lr_test": 34,
    "lstm_rmse": 0.0045,
    "lstm_mae": 0.0035,
    "lstm_r2": 0.9842,
    "lstm_train": 154,
    "lstm_test": 39,
    "base_rmse": 0.0063,
    "base_mae": 0.0053,
    "lstm12_rmse": 0.0157,
    "lstm12_mae": 0.0142,
    "lstm12_med_rmse": 0.0141,
    "lstm12_med_mae": 0.0128,
}


def pp(value):
    """Convert a normalised error to percentage points."""
    return value * METRICS["scale_pp"]
