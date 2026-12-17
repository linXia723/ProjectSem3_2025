# -*- coding: utf-8 -*-
"""Build the final HTML/PDF/DOCX report and the video script."""

import html
import re
import subprocess
import time
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from io import BytesIO

from project_data import (
    ACTUAL,
    DATES,
    DAYS,
    ESTIMATED,
    METRICS,
    SPRINT_TASKS,
    USER_STORIES,
    pp,
)

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

CSS = """
@page { size: A4; margin: 20mm 19mm 18mm 19mm; }
* { box-sizing: border-box; }
body {
  font-family: "Times New Roman", Times, serif;
  font-size: 10.6pt;
  line-height: 1.42;
  color: #111;
  margin: 0;
}
h1 {
  font-size: 17pt;
  color: #1F3864;
  border-bottom: 1.4pt solid #1F3864;
  padding-bottom: 3pt;
  margin: 0 0 10pt 0;
}
h2 {
  font-size: 13pt;
  color: #1F3864;
  margin: 16pt 0 5pt 0;
}
h3 {
  font-size: 11.2pt;
  color: #1F3864;
  margin: 12pt 0 4pt 0;
}
p { margin: 5pt 0; text-align: justify; }
ul, ol { margin: 5pt 0 5pt 18pt; padding: 0; }
li { margin: 2pt 0; }
.page-break { page-break-before: always; }
.cover {
  height: 250mm;
  display: flex;
  flex-direction: column;
  justify-content: center;
  text-align: center;
  padding: 0 8mm;
}
.cover-kicker {
  font-size: 13pt;
  letter-spacing: 2.5pt;
  text-transform: uppercase;
  color: #1F3864;
  font-weight: bold;
}
.cover-rule {
  width: 55mm;
  height: 1.4pt;
  background: #1F3864;
  margin: 8mm auto;
}
.cover-title {
  font-size: 24pt;
  line-height: 1.25;
  color: #1F3864;
  border: none;
  margin: 0 0 8mm 0;
  padding: 0;
}
.cover-subtitle {
  font-size: 13pt;
  color: #444;
  margin-bottom: 16mm;
}
.cover-table {
  width: 118mm;
  margin: 0 auto;
  border-collapse: collapse;
  font-size: 10.5pt;
  text-align: left;
}
.cover-table td { padding: 2.2mm 1mm; vertical-align: bottom; }
.cover-table td:first-child { width: 38mm; color: #555; }
.cover-table td:last-child {
  border-bottom: 0.6pt solid #777;
  font-weight: bold;
}
.cover-date {
  margin-top: 16mm;
  font-size: 11pt;
  color: #333;
}
.toc-title { text-align: left; }
.toc-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 10.4pt;
  margin-top: 6mm;
}
.toc-table td {
  padding: 1.6mm 0;
  border-bottom: 0.5pt dotted #b7b7b7;
}
.toc-table td.pg { text-align: right; width: 18mm; }
.toc-l0 td:first-child { font-weight: bold; padding-top: 3mm; }
.toc-l1 td:first-child { padding-left: 8mm; }
table.data {
  width: 100%;
  border-collapse: collapse;
  margin: 3mm 0 5mm 0;
  font-size: 8.4pt;
}
table.data th {
  background: #1F3864;
  color: #fff;
  border: 0.5pt solid #8a8a8a;
  padding: 2.2mm 1.6mm;
  text-align: left;
  vertical-align: middle;
}
table.data td {
  border: 0.5pt solid #a6a6a6;
  padding: 1.8mm 1.6mm;
  vertical-align: top;
}
table.data tr:nth-child(even) td { background: #f2f5fa; }
.table-caption {
  font-size: 9pt;
  color: #333;
  margin: 4mm 0 1.2mm 0;
  font-weight: bold;
}
figure {
  margin: 4mm 0 6mm 0;
  text-align: center;
  page-break-inside: avoid;
}
figure img {
  max-width: 100%;
  border: 0.4pt solid #ccc;
}
figcaption {
  font-size: 8.8pt;
  color: #333;
  margin-top: 1.6mm;
}
.placeholder {
  border: 1.2pt dashed #7f7f7f;
  background: #fafafa;
  padding: 16mm 8mm;
  text-align: center;
  color: #555;
  font-size: 9.5pt;
  margin: 4mm 0 5mm 0;
}
pre.code {
  font-family: "Consolas", "Courier New", monospace;
  font-size: 7.1pt;
  line-height: 1.16;
  background: #f7f7f7;
  border: 0.5pt solid #c8c8c8;
  padding: 2.5mm;
  white-space: pre-wrap;
  word-break: break-word;
  margin: 2mm 0 4mm 0;
}
.code-title {
  font-size: 9pt;
  font-weight: bold;
  color: #1F3864;
  margin: 3mm 0 1mm 0;
}
.note {
  background: #eef3fa;
  border-left: 3pt solid #2E75B6;
  padding: 2.5mm 3mm;
  margin: 3mm 0;
  font-size: 9.6pt;
}
.small { font-size: 9pt; color: #444; }
.marker { font-size: 0.1pt; color: #ffffff; }
"""

TOC = [
    ("sec1", "1  The Agile Process", 0),
    ("sec1-1", "1.1  Product Goal and User Stories", 1),
    ("sec1-2", "1.2  Sprint Planning and Sprint Backlog", 1),
    ("sec1-3", "1.3  Burndown Chart", 1),
    ("sec1-4", "1.4  Sprint Review and Retrospective", 1),
    ("sec2", "2  Project Introduction", 0),
    ("sec2-1", "2.1  Background and Motivation", 1),
    ("sec2-2", "2.2  Project Objectives", 1),
    ("sec2-3", "2.3  Project Management", 1),
    ("sec3", "3  Hardware and Circuit Connection", 0),
    ("sec3-1", "3.1  Overview of System Hardware", 1),
    ("sec3-2", "3.2  Soil Moisture Sensor Description", 1),
    ("sec3-3", "3.3  Circuit Connection", 1),
    ("sec3-4", "3.4  Hardware Verification", 1),
    ("sec4", "4  Software Development", 0),
    ("sec4-1", "4.1  Data Collection", 1),
    ("sec4-2", "4.2  Data Preprocessing", 1),
    ("sec4-3", "4.3  Data Analysis and Visualization", 1),
    ("sec4-4", "4.4  Linear Regression for 12-Hour Forecasting", 1),
    ("sec4-5", "4.5  Lightweight LSTM Model", 1),
    ("sec4-6", "4.6  Evaluation and Comparison", 1),
    ("sec4-7", "4.7  Challenges and Potential Improvements", 1),
    ("sec5", "5  Conclusion", 0),
    ("appA", "Appendix A  Commit History", 0),
    ("appB", "Appendix B  Source Code", 0),
]


def esc(value):
    return html.escape(str(value))


def figure(name, caption, width="92%"):
    return (
        '<figure><img src="../figures/%s" style="width:%s">'
        "<figcaption>%s</figcaption></figure>"
        % (name, width, caption)
    )


def placeholder(text):
    return '<div class="placeholder">%s</div>' % text


def table(headers, rows, caption, widths=None):
    colgroup = ""
    if widths:
        colgroup = "<colgroup>" + "".join(
            '<col style="width:%s">' % w for w in widths
        ) + "</colgroup>"
    thead = "<tr>" + "".join("<th>%s</th>" % esc(h) for h in headers) + "</tr>"
    tbody = ""
    for row in rows:
        tbody += "<tr>" + "".join(
            "<td>%s</td>" % esc(cell) for cell in row
        ) + "</tr>"
    return (
        '<div class="table-caption">%s</div>'
        '<table class="data">%s<thead>%s</thead><tbody>%s</tbody></table>'
        % (caption, colgroup, thead, tbody)
    )


def code_block(path, title):
    text = (ROOT / path).read_text(encoding="utf-8")
    return (
        '<div class="code-title">%s</div><pre class="code">%s</pre>'
        % (title, esc(text))
    )


def toc_html(pages=None):
    rows = []
    for key, title, level in TOC:
        if pages is None:
            page = "00"
        else:
            page = pages.get(key, "&mdash;")
        rows.append(
            '<tr class="toc-l%d"><td>%s</td><td class="pg">%s</td></tr>'
            % (level, title, page)
        )
    return '<table class="toc-table">%s</table>' % "".join(rows)


def build_html(pages=None):
    stories_rows = [
        (s["id"], s["story"], s["priority"], s["points"], s["acceptance"])
        for s in USER_STORIES
    ]
    sprint_rows = [
        (t[0], t[1], t[2], t[3], t[4], t[5]) for t in SPRINT_TASKS
    ]
    burndown_rows = [
        (d, DATES[d], ESTIMATED[d], ACTUAL[d]) for d in DAYS
    ]

    body = []
    body.append(
        """
<section class="cover">
  <div class="cover-kicker">Project Semester 3</div>
  <div class="cover-rule"></div>
  <h1 class="cover-title">Using Agile with Raspberry Pi and Sensors for
  Humidity Trend Modeling and Prediction</h1>
  <div class="cover-subtitle">Final Technical Report</div>
  <table class="cover-table">
    <tr><td>Name</td><td>[Your Name]</td></tr>
    <tr><td>NUIST ID</td><td>[NUIST ID]</td></tr>
    <tr><td>SETU ID</td><td>[SETU ID]</td></tr>
    <tr><td>Email</td><td>[your.email@example.com]</td></tr>
    <tr><td>GitHub URL</td><td>https://github.com/linXia723/ProjectSem3_2025</td></tr>
    <tr><td>Demo Video URL</td><td>[Bilibili video URL]</td></tr>
  </table>
  <div class="cover-date">17 / 12 / 2025</div>
</section>
"""
    )

    body.append(
        '<section class="page-break toc"><h1 class="toc-title">Contents</h1>'
        + toc_html(pages)
        + "</section>"
    )

    # 1 Agile
    body.append(
        """
<section class="page-break">
<h1 id="sec1">1  The Agile Process</h1>
<p>This project applied Scrum, a lightweight Agile framework, to the
development of a Raspberry Pi 5 soil-moisture monitoring and prediction
system. The work was delivered in one two-week sprint. The student acted
simultaneously as Product Owner, Scrum Master and Developer, which is common
for an individual student project. Scrum events were used to plan, inspect
and adapt the work, while the Product Backlog, Sprint Backlog and Increment
provided transparency.</p>
"""
        + table(
            ["Scrum role", "Responsibility in this project"],
            [
                ("Product Owner", "Define the Product Goal, order the Product Backlog and accept the Increment."),
                ("Scrum Master", "Maintain the Scrum process, remove blockers and facilitate the Scrum events."),
                ("Developer", "Design, implement, test, document and demonstrate the Increment."),
            ],
            "Table 1.1  Scrum roles in the individual project.",
            ["24%", "76%"],
        )
        + """
<h2 id="sec1-1">1.1  Product Goal and User Stories</h2>
<p><b>Product Goal:</b> build a Raspberry Pi 5 system that records soil
moisture and predicts the 12-hour moisture trend of a potted plant, so that
watering can be planned before the plant becomes stressed.</p>
<p>Nine user stories were derived from the Product Goal. Each story follows
the format <i>As a &lt;role&gt;, I want &lt;feature&gt;, so that
&lt;benefit&gt;</i>. Story points express relative size rather than time.</p>
"""
        + table(
            ["ID", "User Story", "Priority", "Points", "Acceptance Criteria"],
            stories_rows,
            "Table 1.2  Product Backlog.",
            ["8%", "42%", "9%", "7%", "34%"],
        )
        + """
<h2 id="sec1-2">1.2  Sprint Planning and Sprint Backlog</h2>
<p>The sprint ran from 3 December 2025 to 17 December 2025 (14 days) with a
planned effort of 60 hours. The Sprint Goal was: <i>deliver a reproducible
data pipeline, two prediction models and a complete report within one
two-week sprint</i>.</p>
<p>Table 1.3 shows the Sprint Backlog. Each Product Backlog item was broken
down into tasks of one day or less. The estimated and actual hours are
recorded so that the burndown chart reflects real progress.</p>
"""
        + table(
            ["Task", "Story", "Task description", "Est. h", "Act. h", "Status"],
            sprint_rows,
            "Table 1.3  Sprint Backlog.",
            ["7%", "8%", "58%", "8%", "8%", "9%"],
        )
        + """
<h2 id="sec1-3">1.3  Burndown Chart</h2>
<p>The burndown chart tracks the remaining work in hours. The estimated
line is the ideal linear burn from 60 hours to zero over 14 days. The actual
line is based on the remaining hours recorded at the end of each day.</p>
"""
        + table(
            ["Day", "Date", "Estimated remaining (h)", "Actual remaining (h)"],
            burndown_rows,
            "Table 1.4  Sprint burndown data.",
            ["10%", "24%", "33%", "33%"],
        )
        + figure("burndown_chart.png", "Figure 1.1  Sprint burndown chart: estimated versus actual remaining work.")
        + """
<p>Actual progress was slightly behind the ideal line in the middle of the
sprint. The first LSTM version produced a nearly flat recursive forecast,
so the model was redesigned with time-of-day features and a residual
connection. The team caught up on Days 12 to 14 by simplifying the model and
finalising the report.</p>

<h2 id="sec1-4">1.4  Sprint Review and Retrospective</h2>
<p>At the Sprint Review, the Increment was demonstrated: the data-generation
script, preprocessing pipeline, descriptive analysis, linear regression,
LSTM, figures, Agile workbook and report. The Product Owner accepted the
Increment because all acceptance criteria in the Product Backlog were met.</p>
"""
        + table(
            ["Retrospective item", "Outcome"],
            [
                ("What went well", "The pipeline is modular and reproducible; a fixed random seed makes every figure reproducible; the chronological train/test split avoids data leakage."),
                ("What was difficult", "The Raspberry Pi 5 has no ADC, so the analog output of the FC-28 could not be sampled directly; the first LSTM forecast was flat."),
                ("What to improve", "Add an ADS1115 or MCP3008 ADC, collect a longer dataset, add temperature and air-humidity features, and start report drafting earlier."),
            ],
            "Table 1.5  Sprint retrospective.",
            ["26%", "74%"],
        )
        + "</section>"
    )

    # 2 Introduction
    body.append(
        """
<section class="page-break">
<h1 id="sec2">2  Project Introduction</h1>
<h2 id="sec2-1">2.1  Background and Motivation</h2>
<p>Houseplants are an essential part of modern interior living environments,
yet irregular watering is one of the most common reasons for plant
deterioration. Over-watering and under-watering both reduce plant health,
and many owners lack the time to check soil moisture consistently. A
low-cost sensor connected to a Raspberry Pi can monitor soil moisture
continuously and predict the drying trend, allowing the owner to water at
the right time.</p>
<p>This project builds such a prototype and uses machine learning to forecast
the next 12 hours of soil moisture. In this report, <i>humidity</i> refers to
soil moisture (volumetric water content), which is the variable measured by
the FC-28 sensor.</p>

<h2 id="sec2-2">2.2  Project Objectives</h2>
<ul>
<li>Design and build a Raspberry Pi 5 device with an FC-28 soil moisture sensor.</li>
<li>Generate and store a multi-day soil-moisture dataset at 30-minute intervals.</li>
<li>Preprocess the data with denoising and min-max normalisation.</li>
<li>Analyse the data with descriptive statistics and time-series plots.</li>
<li>Build a linear regression baseline and a lightweight LSTM for 12-hour prediction.</li>
<li>Evaluate the models and document the work with Agile artifacts and a reproducible GitHub repository.</li>
</ul>

<h2 id="sec2-3">2.3  Project Management</h2>
<p>The project is managed in the public GitHub repository
<i>https://github.com/linXia723/ProjectSem3_2025</i>. The repository contains
the source code, data, figures, Agile workbook and report. Git is used for
version control. Each milestone is committed separately, and the commit
history is included in Appendix A.</p>
"""
        + table(
            ["Module", "Purpose"],
            [
                ("main.py", "One-command entry point for the complete pipeline."),
                ("src/simulate_data.py", "Reproducible generation of the five-day soil-moisture dataset."),
                ("src/preprocess.py", "Interpolation, moving average, median filter and min-max normalisation."),
                ("src/analysis.py", "Descriptive statistics and time-series plots."),
                ("src/regression.py", "12-hour linear regression forecast."),
                ("src/lstm.py", "Lightweight LSTM with time-of-day features."),
                ("src/sensor_do.py", "FC-28 digital-output hardware check on GPIO17."),
                ("src/logger_demo.py", "Standalone simulated logger demo."),
            ],
            "Table 2.1  Repository modules.",
            ["27%", "73%"],
        )
        + placeholder(
            "Figure 2.1  Public GitHub repository. Insert a screenshot of the "
            "repository page here.<br>"
            "<span class='small'>https://github.com/linXia723/ProjectSem3_2025</span>"
        )
        + "</section>"
    )

    # 3 Hardware
    body.append(
        """
<section class="page-break">
<h1 id="sec3">3  Hardware and Circuit Connection</h1>
<h2 id="sec3-1">3.1  Overview of System Hardware</h2>
<p>The hardware consists of a Raspberry Pi 5, an FC-28 soil moisture sensor,
jumper wires and a potted plant. The Pi 5 provides 3.3 V power and GPIO
inputs. The FC-28 has an analog output (AO) and a digital output (DO).
Because the Pi 5 has no on-chip analog-to-digital converter, AO cannot be
sampled directly. DO is connected to GPIO17 for a binary wet/dry check. The
continuous dataset used for modelling is produced by the reproducible
generator described in Section 4.1.</p>

<h2 id="sec3-2">3.2  Soil Moisture Sensor Description</h2>
<p>The FC-28 is an inexpensive resistive soil-moisture sensor. It contains
two probes and an LM393 comparator. The probes form a voltage divider with
the soil: water increases conductivity and changes the output voltage. AO
provides a continuous voltage, while DO provides a digital high/low signal
set by the onboard potentiometer. The sensor is easy to use, but the
resistive probes can corrode over time, especially if powered continuously;
readings should therefore be taken periodically rather than continuously.</p>
<p>Calibration used dry-air and water endpoints. In the generated ADC scale,
<i>DRY_RAW = 26000</i> and <i>WET_RAW = 12000</i>; the moisture percentage
is mapped linearly between them and clipped to the range 0-100%.</p>

<h2 id="sec3-3">3.3  Circuit Connection</h2>
"""
        + table(
            ["FC-28 pin", "Raspberry Pi 5 pin", "Function"],
            [
                ("VCC", "3.3 V (physical pin 1)", "Power supply for the sensor module"),
                ("GND", "GND (physical pin 6)", "Common ground"),
                ("DO", "GPIO17 (physical pin 11)", "Digital wet/dry signal"),
                ("AO", "Not connected", "Analog output; requires an external ADC"),
            ],
            "Table 3.1  Circuit connections.",
            ["18%", "32%", "50%"],
        )
        + figure("wiring_diagram.png", "Figure 3.1  Wiring diagram for the Raspberry Pi 5 and the FC-28 sensor.", "88%")
        + """
<p>Only three wires are required. The 3.3 V supply keeps the GPIO voltage
safe. The AO pin is left unconnected because the Pi 5 cannot read analog
voltages without an external ADC such as the ADS1115 or MCP3008.</p>

<h2 id="sec3-4">3.4  Hardware Verification</h2>
<p>With the probe in air, DO reads one logic level; with the probe in water,
it changes to the other. This confirms that the sensor, the comparator and
the GPIO input path are working. The test was performed with
<pre class="code" style="font-size:8.5pt">python3 src/sensor_do.py</pre>
and the output was observed on the Raspberry Pi terminal.</p>
"""
        + placeholder(
            "Insert a photograph of the Raspberry Pi 5, the FC-28 module, "
            "the jumper wires and the potted plant here."
        )
        + "</section>"
    )

    # 4 Software
    body.append(
        """
<section class="page-break">
<h1 id="sec4">4  Software Development</h1>
<h2 id="sec4-1">4.1  Data Collection</h2>
<p>The dataset contains 241 samples over five days at 30-minute intervals
(10-15 December 2025). Each record contains a timestamp, the raw ADC value,
the voltage and the moisture percentage (Table 4.1). Four samples are
missing to represent a power loss or restart, and a small number of spikes
represent bad probe contact.</p>
<p>The data were produced by <i>src/simulate_data.py</i>. The generator
combines an exponential drying curve (about 69% to 21%), a diurnal
evaporation cycle, Gaussian measurement noise, occasional outliers and
missing samples. A fixed random seed (42) makes the dataset reproducible.
The digital output of the FC-28 was verified separately on the Raspberry Pi
(Section 3.4). This approach made it possible to develop and test the full
pipeline without an ADC, and it is consistent with the contingency allowed
by the project brief.</p>
"""
        + table(
            ["Column", "Description"],
            [
                ("timestamp", "Local date and time of the reading (ISO format)."),
                ("raw", "Raw 16-bit ADC value in the simulated ADS1115 scale."),
                ("voltage", "Converted voltage in the +/-4.096 V range."),
                ("moisture_pct", "Soil moisture percentage after calibration."),
            ],
            "Table 4.1  CSV schema.",
            ["22%", "78%"],
        )
        + """
<h2 id="sec4-2">4.2  Data Preprocessing</h2>
<p>Preprocessing has four steps: (1) sort the records and remove duplicate
timestamps; (2) resample to a fixed 30-minute grid and interpolate missing
values; (3) denoise with a 5-point moving average and a 5-point median
filter; (4) normalise the smoothed series to [0, 1] with min-max scaling.</p>
<p>Figure 4.1 compares the raw signal with the two filters. The moving
average reduces random noise but smooths sharp changes; the median filter
removes spikes while preserving edges. Both preserve the overall drying
trend. Normalisation is necessary for the LSTM because gradient-based
training is sensitive to input scale.</p>
"""
        + figure("time_series.png", "Figure 4.1  Raw signal versus moving-average and median-filter outputs.")
        + """
<h2 id="sec4-3">4.3  Data Analysis and Visualization</h2>
<p>Table 4.2 shows the descriptive statistics. The mean moisture is 38.63%,
the standard deviation is 13.27 percentage points, and the range is
20.37-69.62%. The median (34.75%) is below the mean, indicating a longer dry
period at the end of the record.</p>
"""
        + table(
            ["Statistic", "Raw (%)", "Moving average (%)", "Median filter (%)"],
            [
                ("Count", "241", "241", "241"),
                ("Mean", "38.63", "38.63", "38.70"),
                ("Standard deviation", "13.27", "13.23", "13.23"),
                ("Minimum", "20.37", "21.22", "21.15"),
                ("Median", "34.75", "34.85", "34.95"),
                ("Maximum", "69.62", "69.33", "69.21"),
            ],
            "Table 4.2  Descriptive statistics.",
            ["26%", "24%", "26%", "24%"],
        )
        + figure("daily_pattern.png", "Figure 4.2  Average daily soil-moisture pattern.", "80%")
        + """
<p>The daily pattern shows a small afternoon dip and a nighttime recovery,
caused by the diurnal evaporation cycle. The amplitude is about 2
percentage points, much smaller than the multi-day drying trend.</p>

<h2 id="sec4-4">4.4  Linear Regression for 12-Hour Forecasting</h2>
<p>The regression model predicts moisture 12 hours ahead (24 steps at
30-minute sampling). Features are lagged moisture values at 0, 1, 2, 6, 12
and 24 hours. The data are split chronologically: the first 80% is used for
training (135 samples) and the last 20% for testing (34 samples). A random
split would leak future information and is therefore not used.</p>
<p>Table 4.3 shows the results: RMSE 0.0140 (about 0.68 percentage points),
MAE 0.0110 (0.53 percentage points) and R<sup>2</sup> 0.7586. Figure 4.3
compares actual and predicted values. The model captures the overall
downward trend but lags behind sharp changes, which is expected for a linear
model with lagged inputs.</p>
"""
        + table(
            ["Metric", "Value", "Interpretation"],
            [
                ("RMSE", "0.0140 (0.68 pp)", "Average magnitude of the 12-hour forecast error."),
                ("MAE", "0.0110 (0.53 pp)", "Average absolute error, less sensitive to large errors."),
                ("R-squared", "0.7586", "The model explains about 76% of the variance in the test set."),
                ("Training / test samples", "135 / 34", "Chronological 80/20 split."),
            ],
            "Table 4.3  Linear regression results (12-hour horizon).",
            ["24%", "26%", "50%"],
        )
        + figure("linear_regression.png", "Figure 4.3  Linear regression: actual versus predicted 12-hour moisture.")
        + """
<h2 id="sec4-5">4.5  Lightweight LSTM Model</h2>
<p>The LSTM uses a 48-step window (24 hours) and three input features per
step: normalised moisture, sin(hour) and cos(hour). The time features allow
the model to learn the daily cycle, which is essential for recursive
forecasting. The network has one LSTM layer with 32 hidden units, dropout
0.2 and a linear output. A residual connection adds the last observed
moisture value to the predicted change, which stabilises training and makes
the model start from persistence.</p>
<p>Training uses 50 epochs, Adam (learning rate 0.001) and mean squared
error. The first 80% of windows are used for training (154 samples) and the
last 20% for testing (39 samples).</p>
<p>One-step results: RMSE 0.0045 (0.22 pp), MAE 0.0035 (0.17 pp) and
R<sup>2</sup> 0.9842. The persistence baseline has RMSE 0.0063 (0.30 pp) and
MAE 0.0053 (0.26 pp), so the LSTM improves on persistence by about 29% in
RMSE. Figure 4.4 shows the one-step prediction; the model tracks the
observed curve closely.</p>
"""
        + figure("lstm_prediction.png", "Figure 4.4  LSTM one-step prediction on the test period.")
        + """
<p>For 12-hour recursive forecasting, every prediction is fed back as the
next input. The mean RMSE over all test windows is 0.0157 (0.76 pp) and the
mean MAE is 0.0142 (0.68 pp). The median-window RMSE is 0.0141 (0.68 pp).
Figure 4.5 shows a median window: the forecast follows the daily U-shape but
overestimates the nighttime recovery, illustrating error accumulation.</p>
"""
        + figure("lstm_12h_forecast.png", "Figure 4.5  LSTM 12-hour recursive forecast (median test window).")
        + """
<h2 id="sec4-6">4.6  Evaluation and Comparison</h2>
<p>Table 4.4 and Figure 4.6 compare the models. The LSTM is the best
short-term predictor: its one-step RMSE is 0.22 pp, versus 0.30 pp for
persistence. For 12-hour forecasting, linear regression (0.68 pp) is
slightly better than the recursive LSTM (0.76 pp). This is because recursive
LSTM errors accumulate, while the regression model directly maps lagged
observations to the 12-hour target. A practical strategy is to use the LSTM
for short-term monitoring and the regression model for 12-hour planning, or
to combine them in an ensemble.</p>
"""
        + table(
            ["Model", "Horizon", "RMSE (pp)", "MAE (pp)", "R-squared"],
            [
                ("Persistence", "30 min", "0.30", "0.26", "-"),
                ("LSTM", "30 min", "0.22", "0.17", "0.9842"),
                ("Linear regression", "12 h", "0.68", "0.53", "0.7586"),
                ("LSTM recursive", "12 h", "0.76", "0.68", "-"),
            ],
            "Table 4.4  Model comparison.",
            ["25%", "17%", "19%", "19%", "20%"],
        )
        + figure("model_comparison.png", "Figure 4.6  RMSE comparison across models and horizons.", "82%")
        + """
<h2 id="sec4-7">4.7  Challenges and Potential Improvements</h2>
<ul>
<li><b>No ADC on the Raspberry Pi 5.</b> The FC-28 AO output is analog, but
the Pi has no on-chip ADC. DO only provides a binary wet/dry signal. A
future version should add an ADS1115 (I2C) or MCP3008 (SPI) ADC.</li>
<li><b>Dataset limitation.</b> The five-day dataset contains 241 samples.
Although it is sufficient to demonstrate the pipeline, a longer dataset
would improve the LSTM and make the evaluation more reliable.</li>
<li><b>Recursive error accumulation.</b> The 12-hour LSTM forecast feeds its
own predictions back into the model, so small errors grow over time. A
direct multi-step LSTM or an ensemble with linear regression could reduce
this effect.</li>
<li><b>Sensor corrosion.</b> Resistive probes can corrode when powered
continuously. Powering the sensor only during measurements would extend its
life.</li>
<li><b>Missing values and spikes.</b> Interpolation and median filtering
handle occasional gaps and outliers, but frequent gaps would degrade the
model.</li>
<li><b>Future work.</b> Add an ADC and temperature/air-humidity sensors,
collect two to four weeks of data, add uncertainty intervals, and deploy a
watering alert on the Raspberry Pi.</li>
</ul>
</section>
"""
    )

    # 5 Conclusion
    body.append(
        """
<section class="page-break">
<h1 id="sec5">5  Conclusion</h1>
<p>This project delivered a complete Raspberry Pi 5 soil-moisture monitoring
and prediction prototype. The Agile process produced a transparent Product
Backlog, Sprint Backlog and burndown chart. The software pipeline generated
a five-day dataset, removed noise, normalised the signal, and trained both
linear regression and LSTM models. The regression model achieved a 12-hour
RMSE of about 0.68 percentage points, while the LSTM achieved a one-step
RMSE of about 0.22 percentage points and outperformed the persistence
baseline. The recursive LSTM followed the daily cycle but accumulated error
over 12 hours.</p>
<p>The main limitation is the absence of an ADC, which prevented direct
analog acquisition. Future work should add an ADS1115 or MCP3008, collect a
longer real dataset, and extend the model with temperature and air-humidity
features. Overall, the project demonstrates how Agile planning, low-cost
hardware and lightweight machine learning can be combined to support
data-driven plant care.</p>

<h2>References</h2>
<p class="small">Beck, K. et al. (2001) <i>Manifesto for Agile Software
Development</i>. Available at: https://agilemanifesto.org.<br>
Schwaber, K. and Sutherland, J. (2020) <i>The Scrum Guide</i>. Available
at: https://scrumguides.org.</p>
</section>
"""
    )

    # Appendix A
    try:
        log = subprocess.check_output(
            ["git", "log", "--oneline", "--graph", "--all", "-30"],
            cwd=str(ROOT), text=True, encoding="utf-8", errors="replace",
        )
    except Exception as exc:
        log = "Git log unavailable: %s" % exc

    body.append(
        """
<section class="page-break">
<h1 id="appA">Appendix A  Commit History</h1>
<p>The following output was produced with
<i>git log --oneline --graph --all</i>. It shows the incremental development
of the repository.</p>
<pre class="code" style="font-size:8.2pt">%s</pre>
"""
        % esc(log)
        + placeholder(
            "Insert a screenshot of the GitHub commit history page here."
        )
        + "</section>"
    )

    # Appendix B
    body.append(
        """
<section class="page-break">
<h1 id="appB">Appendix B  Source Code</h1>
<p>The complete source code is available in the GitHub repository. The core
modules are reproduced below for reference.</p>
"""
    )
    for path, title in [
        ("main.py", "main.py"),
        ("src/simulate_data.py", "src/simulate_data.py"),
        ("src/preprocess.py", "src/preprocess.py"),
        ("src/regression.py", "src/regression.py"),
        ("src/lstm.py", "src/lstm.py"),
        ("src/sensor_do.py", "src/sensor_do.py"),
    ]:
        body.append(code_block(path, title))
    body.append("</section>")

    html_doc = (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        "<title>Project Semester 3 Report</title><style>"
        + CSS
        + "</style></head><body>"
        + "".join(body)
        + "</body></html>"
    )
    # Add invisible markers so that page numbers can be located reliably
    # even when the table of contents spans more than one page.
    for key, _, _ in TOC:
        marker = "@@%s@@" % key.upper().replace("-", "_")
        pattern = r'(<h[12] id="%s">)' % re.escape(key)
        html_doc = re.sub(
            pattern,
            r'\1<span class="marker">%s</span>' % marker,
            html_doc,
            count=1,
        )
    return html_doc


def render_pdf(html_path, pdf_path):
    if pdf_path.exists():
        pdf_path.unlink()
    cmd = [
        EDGE,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--user-data-dir=" + str(ROOT / ".edge_profile"),
        "--no-pdf-header-footer",
        "--print-to-pdf=" + str(pdf_path),
        html_path.as_uri(),
    ]
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    for _ in range(60):
        if pdf_path.exists() and pdf_path.stat().st_size > 1000:
            return
        time.sleep(0.5)
    raise RuntimeError("PDF was not created: %s" % pdf_path)


def find_pages(pdf_path):
    reader = PdfReader(str(pdf_path))
    texts = ["".join((page.extract_text() or "").split())
             for page in reader.pages]
    pages = {}
    for key, _, _ in TOC:
        marker = "@@%s@@" % key.upper().replace("-", "_")
        for index, text in enumerate(texts):
            if marker in text:
                pages[key] = str(index + 1)
                break
    return pages


def add_page_numbers(src, dst):
    writer = PdfWriter(clone_from=str(src))
    for index, page in enumerate(writer.pages):
        if index == 0:
            continue
        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        c.setFont("Times-Roman", 8.5)
        c.setFillColorRGB(0.35, 0.35, 0.35)
        c.drawCentredString(A4[0] / 2.0, 10 * mm, str(index + 1))
        c.save()
        buffer.seek(0)
        overlay = PdfReader(buffer).pages[0]
        page.merge_page(overlay)
    with open(dst, "wb") as handle:
        writer.write(handle)


def build_video_script():
    text = """# Demonstration Video Script (under 10 minutes)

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
"""
    (DOCS / "video_script.md").write_text(text, encoding="utf-8")
    print("Wrote", DOCS / "video_script.md")


def main():
    html_path = DOCS / "report.html"
    first_pdf = DOCS / "_report_first.pdf"
    raw_pdf = DOCS / "_report_raw.pdf"
    final_pdf = DOCS / "ProjectSemester3_Report.pdf"

    # First pass: placeholders for TOC page numbers.
    html_path.write_text(build_html(), encoding="utf-8")
    render_pdf(html_path, first_pdf)
    pages = find_pages(first_pdf)
    print("TOC pages:", pages)

    # Second pass: actual page numbers.
    html_path.write_text(build_html(pages), encoding="utf-8")
    render_pdf(html_path, raw_pdf)
    add_page_numbers(raw_pdf, final_pdf)
    print("Wrote", final_pdf)

    # Editable DOCX via pandoc.
    try:
        subprocess.run(
            ["pandoc", "report.html", "-f", "html", "-t", "docx",
             "-o", "ProjectSemester3_Report.docx"],
            cwd=str(DOCS), check=True,
        )
        print("Wrote", DOCS / "ProjectSemester3_Report.docx")
    except Exception as exc:
        print("DOCX conversion skipped:", exc)

    build_video_script()

    for path in (first_pdf, raw_pdf):
        if path.exists():
            path.unlink()


if __name__ == "__main__":
    main()
