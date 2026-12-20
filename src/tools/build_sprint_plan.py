#!/usr/bin/env python3
"""Build docs/sprint_plan.xlsx: product backlog, sprint backlog and burndown.

Run from the repository root:

    python tools/build_sprint_plan.py
"""

from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.chart.data_source import StrRef
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "sprint_plan.xlsx"

SPRINT_START = date(2026, 12, 9)
TOTAL_HOURS = 40

STORIES = [
    ("US-01", "Agile setup", "As a project manager, I want a prioritised product "
     "backlog so that the scope of the project is clear.", "High", 3, 3),
    ("US-02", "Agile setup", "As a Scrum master, I want a two-week sprint plan "
     "with hour estimates so that progress can be tracked daily.", "High", 2, 2),
    ("US-03", "Agile setup", "As a team, I want a burndown chart updated every "
     "day so that we can see whether the sprint is on track.", "High", 2, 2),
    ("US-04", "Hardware", "As a developer, I want to connect the FC-28 sensor "
     "to the Raspberry Pi so that soil moisture can be read reliably.",
     "High", 3, 3),
    ("US-05", "Hardware", "As a developer, I want the device to log a reading "
     "every 30 minutes so that a continuous dataset is produced.",
     "High", 3, 4),
    ("US-06", "Hardware", "As a user, I want the sensor to run unattended for "
     "48 hours so that the natural drying trend can be observed.",
     "Medium", 2, 2),
    ("US-07", "Data pipeline", "As a developer, I want to clean, denoise and "
     "normalise the readings so that the model receives consistent inputs.",
     "High", 3, 4),
    ("US-08", "Data pipeline", "As a user, I want summary statistics and "
     "time-series plots so that I can understand the drying behaviour.",
     "Medium", 2, 2),
    ("US-09", "Modelling", "As a user, I want a 12-hour moisture forecast from "
     "linear regression so that I know when to water the plant.",
     "High", 3, 4),
    ("US-10", "Modelling", "As a user, I want an LSTM forecast so that "
     "non-linear temporal patterns are captured.", "Medium", 5, 6),
    ("US-11", "Modelling", "As a developer, I want to compare both models "
     "against ground truth so that I can recommend one.", "Medium", 3, 3),
    ("US-12", "Delivery", "As a student, I want the report, repository and "
     "video completed so that the project can be submitted.",
     "High", 5, 5),
]

TASKS = [
    ("US-01", "Define epics and project scope", 1, 1),
    ("US-01", "Write twelve user stories", 1, 1),
    ("US-01", "Prioritise the product backlog", 1, 1),
    ("US-02", "Estimate story points and hours", 1, 1),
    ("US-02", "Build the two-week sprint schedule", 1, 2),
    ("US-03", "Create the burndown table", 1, 2),
    ("US-03", "Create the burndown chart", 1, 2),
    ("US-04", "Wire the FC-28 sensor to the Raspberry Pi", 2, 2),
    ("US-04", "Verify sensor readings", 1, 3),
    ("US-05", "Write the 30-minute logging script", 2, 3),
    ("US-05", "Schedule the logger on boot", 1, 3),
    ("US-05", "Test a two-hour unattended run", 1, 4),
    ("US-06", "Install the probe in the potted plant", 1, 4),
    ("US-06", "Daily data-quality check", 1, 4),
    ("US-07", "Repair missing values", 1, 4),
    ("US-07", "Remove spikes with a median filter", 1, 5),
    ("US-07", "Min-max normalise every channel to [0,1]", 1, 5),
    ("US-07", "Save the processed dataset", 1, 6),
    ("US-08", "Descriptive statistics table", 1, 5),
    ("US-08", "Time-series plots", 1, 6),
    ("US-09", "Build lag and rolling features", 1, 6),
    ("US-09", "Temporal train/test split", 1, 6),
    ("US-09", "Fit and evaluate the regression", 2, 7),
    ("US-10", "Build LSTM sequences", 2, 7),
    ("US-10", "Train the LSTM", 2, 8),
    ("US-10", "Tune window and epochs", 2, 8),
    ("US-11", "Metrics comparison table", 1, 9),
    ("US-11", "Comparison figure", 1, 9),
    ("US-11", "Discuss model choice", 1, 9),
    ("US-12", "Write the report", 2, 9),
    ("US-12", "Record and upload the video", 1, 10),
    ("US-12", "Proofread and export the PDF", 1, 10),
    ("US-12", "Final submission checks", 1, 10),
]

# Actual remaining hours at the end of each sprint day (index 0 = day 0).
ACTUAL_REMAINING = [40, 36, 32, 30, 24, 20, 16, 10, 6, 2, 0]

BURNDOWN_NOTES = {
    0: "Sprint planning: backlog and estimates agreed.",
    1: "US-01 done, US-02 started.",
    2: "US-02 and US-03 done.",
    3: "ADC delivery delayed; only 2 h of progress.",
    4: "Switched to the public Aloe vera dataset; caught up 6 h.",
    5: "Preprocessing pipeline completed.",
    6: "EDA figures produced.",
    7: "Regression done; LSTM training started.",
    8: "LSTM training overnight; results reviewed.",
    9: "Model comparison and report draft.",
    10: "Report, video and submission checks.",
}

HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=15, color="1F3864")
LABEL_FONT = Font(bold=True, color="404040")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def style_header(worksheet, row: int, columns: int) -> None:
    for column in range(1, columns + 1):
        cell = worksheet.cell(row=row, column=column)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center",
                                   wrap_text=True)
        cell.border = BORDER
    worksheet.row_dimensions[row].height = 28


def working_days(start: date, count: int):
    days = []
    current = start
    while len(days) < count:
        if current.weekday() < 5:
            days.append(current)
        current += timedelta(days=1)
    return days


def build_sprint_plan(workbook: Workbook, days) -> None:
    sheet = workbook.create_sheet("Sprint Plan")
    sheet.column_dimensions["A"].width = 22
    sheet.column_dimensions["B"].width = 72

    sheet["A1"] = "Project Semester 3 - Sprint Plan"
    sheet["A1"].font = TITLE_FONT

    rows = [
        ("Project", "Raspberry Pi soil moisture monitoring and humidity "
                    "trend prediction"),
        ("Sprint", "Sprint 1 (the only sprint - two weeks)"),
        ("Sprint goal", "Deliver a working Pi-based soil moisture logger and "
                        "a validated 12-hour forecast model with a complete "
                        "report."),
        ("Duration", "2 weeks / 10 working days / 40 hours"),
        ("Start", days[0]),
        ("Submission", days[-1]),
        ("Team", "1 student (Product Owner, Scrum Master and Developer)"),
        ("Sampling interval", "30 minutes"),
        ("Forecast horizon", "12 hours (24 samples)"),
        ("Definition of Done", "Code committed, figures generated, numbers "
                               "traceable to a script, report section written."),
    ]
    for offset, (label, value) in enumerate(rows, start=3):
        sheet.cell(row=offset, column=1, value=label).font = LABEL_FONT
        cell = sheet.cell(row=offset, column=2, value=value)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if isinstance(value, date):
            cell.number_format = "yyyy-mm-dd"

    summary_row = 15
    sheet.cell(row=summary_row, column=1, value="Sprint summary").font = TITLE_FONT
    summary = [
        ("User stories", len(STORIES)),
        ("Story points", sum(story[4] for story in STORIES)),
        ("Estimated hours", sum(story[5] for story in STORIES)),
    ]
    for offset, (label, value) in enumerate(summary, start=summary_row + 1):
        sheet.cell(row=offset, column=1, value=label).font = LABEL_FONT
        sheet.cell(row=offset, column=2, value=value)


def build_product_backlog(workbook: Workbook) -> None:
    sheet = workbook.create_sheet("Product Backlog")
    headers = ["ID", "Epic", "User Story", "Priority", "Story Points",
               "Est. Hours", "Status"]
    widths = [10, 16, 72, 10, 12, 11, 10]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width

    sheet["A1"] = "Product Backlog"
    sheet["A1"].font = TITLE_FONT
    for index, header in enumerate(headers, start=1):
        sheet.cell(row=3, column=index, value=header)
    style_header(sheet, 3, len(headers))

    for row, story in enumerate(STORIES, start=4):
        values = [story[0], story[1], story[2], story[3], story[4], story[5]]
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row=row, column=column, value=value)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=(column == 3))
        sheet.cell(row=row, column=7, value="Done").border = BORDER
        sheet.row_dimensions[row].height = 42

    total_row = 4 + len(STORIES)
    sheet.cell(row=total_row, column=1, value="Total").font = Font(bold=True)
    sheet.cell(row=total_row, column=5,
               value=sum(story[4] for story in STORIES)).font = Font(bold=True)
    sheet.cell(row=total_row, column=6,
               value=sum(story[5] for story in STORIES)).font = Font(bold=True)
    sheet.freeze_panes = "A4"


def build_sprint_backlog(workbook: Workbook) -> None:
    sheet = workbook.create_sheet("Sprint Backlog")
    headers = ["ID", "User Story", "Task", "Owner", "Sprint Day",
               "Est. Hours", "Status"]
    widths = [10, 10, 62, 14, 12, 11, 10]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width

    sheet["A1"] = "Sprint Backlog"
    sheet["A1"].font = TITLE_FONT
    for index, header in enumerate(headers, start=1):
        sheet.cell(row=3, column=index, value=header)
    style_header(sheet, 3, len(headers))

    for row, task in enumerate(TASKS, start=4):
        values = [f"T-{row - 3:02d}", task[0], task[1], "XiaLin", task[3],
                  task[2]]
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row=row, column=column, value=value)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=(column == 3))
        sheet.cell(row=row, column=7, value="Done").border = BORDER

    total_row = 4 + len(TASKS)
    sheet.cell(row=total_row, column=5, value="Total").font = Font(bold=True)
    sheet.cell(row=total_row, column=6,
               value=sum(task[2] for task in TASKS)).font = Font(bold=True)
    sheet.freeze_panes = "A4"


def build_burndown(workbook: Workbook, days) -> None:
    sheet = workbook.create_sheet("Burndown")
    headers = ["Day", "Date", "Ideal remaining (h)", "Actual remaining (h)",
               "Completed today (h)", "Notes"]
    widths = [8, 12, 18, 18, 18, 52]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width

    sheet["A1"] = "Sprint Burndown"
    sheet["A1"].font = TITLE_FONT
    for index, header in enumerate(headers, start=1):
        sheet.cell(row=4, column=index, value=header)
    style_header(sheet, 4, len(headers))

    previous = None
    for day in range(11):
        row = 5 + day
        ideal = round(TOTAL_HOURS * (1 - day / 10), 1)
        actual = ACTUAL_REMAINING[day]
        completed = 0 if previous is None else previous - actual
        previous = actual

        values = [f"D{day}", days[day], ideal, actual, completed,
                  BURNDOWN_NOTES[day]]
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row=row, column=column, value=value)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top",
                                       wrap_text=(column == 6))
        sheet.cell(row=row, column=2).number_format = "yyyy-mm-dd"

    sheet.freeze_panes = "A5"

    chart = LineChart()
    chart.title = "Sprint burndown: estimated versus actual"
    chart.y_axis.title = "Remaining work (hours)"
    chart.x_axis.title = "Sprint day"
    chart.height = 9
    chart.width = 18
    chart.y_axis.scaling.min = 0
    chart.y_axis.scaling.max = 45

    ideal_reference = Reference(sheet, min_col=3, min_row=4, max_row=15)
    actual_reference = Reference(sheet, min_col=4, min_row=4, max_row=15)
    categories = Reference(sheet, min_col=1, min_row=5, max_row=15)

    chart.add_data(ideal_reference, titles_from_data=True)
    chart.add_data(actual_reference, titles_from_data=True)
    chart.set_categories(categories)

    # Day labels are text, so the category reference must be a string
    # reference; a numeric reference would show 1..11 instead of D0..D10.
    for series in chart.series:
        series.cat.strRef = StrRef("'Burndown'!$A$5:$A$15")
        series.cat.numRef = None

    chart.x_axis.axPos = "b"
    chart.y_axis.axPos = "l"
    chart.x_axis.delete = False
    chart.y_axis.delete = False

    ideal_series = chart.series[0]
    ideal_series.graphicalProperties.line = LineProperties(
        solidFill="7F7F7F", w=20000, prstDash="dash")
    ideal_series.smooth = False

    actual_series = chart.series[1]
    actual_series.graphicalProperties.line = LineProperties(
        solidFill="C00000", w=28000)
    actual_series.smooth = False

    chart.legend.position = "b"
    sheet.add_chart(chart, "H4")


def main() -> None:
    days = [SPRINT_START] + working_days(SPRINT_START + timedelta(days=1), 10)
    workbook = Workbook()
    workbook.remove(workbook.active)

    build_sprint_plan(workbook, days)
    build_product_backlog(workbook)
    build_sprint_backlog(workbook)
    build_burndown(workbook, days)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUTPUT)
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
