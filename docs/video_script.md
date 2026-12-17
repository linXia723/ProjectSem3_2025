# Demonstration Video Script (under 10 minutes)

## 0:00-0:45  Introduction
Hello. This is my Project Semester 3 project: using Agile with a Raspberry
Pi 5 and a soil moisture sensor to model and predict humidity trends. The
project has three parts: the Agile process, the hardware setup, and the
machine-learning pipeline.

## 0:45-2:00  Hardware and circuit
This is the Raspberry Pi 5 and the FC-28 soil moisture sensor. The sensor has
an analog output and a digital output. The Pi 5 does not have an on-chip ADC,
so I connected the digital output to GPIO17 to verify the sensor. Here you
can see the reading change when the probe is placed in water. The wiring
diagram is included in the report.

## 2:00-3:30  Data and preprocessing
The pipeline generates a five-day dataset at 30-minute intervals. Here is
the raw moisture curve. It shows a clear drying trend with a small daily
cycle and some noise. The preprocessing step interpolates missing values,
applies a moving average and a median filter, and normalises the signal to
the range zero to one.

## 3:30-5:30  Analysis and linear regression
These are the descriptive statistics and the daily pattern. The moisture
falls from about 69 percent to about 21 percent over five days. The linear
regression model uses lagged moisture values to predict 12 hours ahead. On
the test set, the RMSE is about 0.68 percentage points and R-squared is
about 0.76. This is a strong baseline for a simple model.

## 5:30-7:30  LSTM and comparison
The LSTM uses a 24-hour window and time-of-day features. It predicts the
next value and then feeds the prediction back for the 12-hour forecast. The
one-step RMSE is about 0.22 percentage points, which is better than the
persistence baseline. The recursive 12-hour forecast follows the daily
cycle, but the error grows to about 0.76 percentage points. The comparison
table summarises the results.

## 7:30-9:00  Agile process and repository
The Agile workbook contains the product backlog, sprint backlog, daily
Scrum log and burndown chart. The burndown chart shows estimated versus
actual remaining hours. All code, data, figures and the report are in the
GitHub repository. The commit history documents the incremental development.
Thank you for watching.
