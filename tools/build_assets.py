# -*- coding: utf-8 -*-
"""Generate the Agile workbook and the report figures."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from project_data import (
    ACTUAL,
    DAILY_SCRUM,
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
FIG.mkdir(exist_ok=True)
DOCS.mkdir(exist_ok=True)

NAVY = "#1F3864"
BLUE = "#2E75B6"
ORANGE = "#C55A11"
GREEN = "#548235"
GRAY = "#7F7F7F"


def burndown_chart():
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(DAYS, ESTIMATED, "--o", color=BLUE, linewidth=1.8,
            markersize=4, label="Estimated remaining")
    ax.plot(DAYS, ACTUAL, "-s", color=ORANGE, linewidth=1.8,
            markersize=4, label="Actual remaining")
    ax.set_xlabel("Sprint day")
    ax.set_ylabel("Remaining work (hours)")
    ax.set_title("Sprint Burndown Chart")
    ax.set_xticks(DAYS)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(FIG / "burndown_chart.png", dpi=220)
    plt.close(fig)


def wiring_diagram():
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 7)
    ax.axis("off")

    # Raspberry Pi board
    ax.add_patch(Rectangle((0.4, 1.2), 4.6, 4.6, facecolor="#D9EAD3",
                           edgecolor="#38761D", linewidth=2))
    ax.text(2.7, 5.45, "Raspberry Pi 5", ha="center", va="center",
            fontsize=14, fontweight="bold", color="#274E13")
    ax.text(2.7, 1.65, "40-pin GPIO header", ha="center", va="center",
            fontsize=10, color="#274E13")

    # Header
    ax.add_patch(Rectangle((4.75, 1.45), 0.35, 4.1, facecolor="#333333",
                           edgecolor="black"))
    pins = {
        1: ("3.3V", 5.25, "red"),
        6: ("GND", 4.55, "black"),
        11: ("GPIO17", 3.85, "blue"),
    }
    for pin, (label, y, color) in pins.items():
        ax.add_patch(Rectangle((4.85, y - 0.08), 0.15, 0.16,
                               facecolor=color, edgecolor="black"))
        ax.text(4.65, y, "Pin %d (%s)" % (pin, label), ha="right",
                va="center", fontsize=9, color="#222222")

    # FC-28 module
    ax.add_patch(Rectangle((7.6, 2.0), 3.6, 3.2, facecolor="#CFE2F3",
                           edgecolor="#1155CC", linewidth=2))
    ax.text(9.4, 4.75, "FC-28 Soil Moisture Sensor", ha="center",
            va="center", fontsize=12, fontweight="bold", color="#0B5394")
    ax.text(9.4, 2.25, "LM393 comparator + probe", ha="center",
            va="center", fontsize=9, color="#0B5394")

    module_pins = {
        "VCC": (7.6, 4.35, "red"),
        "GND": (7.6, 3.75, "black"),
        "DO": (7.6, 3.15, "blue"),
        "AO": (7.6, 2.55, "gray"),
    }
    for label, (x, y, color) in module_pins.items():
        ax.add_patch(Rectangle((x - 0.12, y - 0.08), 0.24, 0.16,
                               facecolor=color, edgecolor="black"))
        ax.text(x + 0.20, y, label, ha="left", va="center",
                fontsize=9, fontweight="bold")

    # Wires
    ax.plot([5.0, 6.2, 6.2, 7.48], [5.25, 5.25, 4.35, 4.35],
            color="red", linewidth=2)
    ax.plot([5.0, 6.45, 6.45, 7.48], [4.55, 4.55, 3.75, 3.75],
            color="black", linewidth=2)
    ax.plot([5.0, 6.7, 6.7, 7.48], [3.85, 3.85, 3.15, 3.15],
            color="blue", linewidth=2)

    ax.text(6.0, 0.95,
            "Red = 3.3V     Black = GND     Blue = DO",
            ha="center", va="center", fontsize=9, color="#333333")

    # AO note
    ax.plot([7.48, 7.05], [2.55, 2.55], color="gray",
            linewidth=1.5, linestyle="--")
    ax.text(6.95, 2.35, "AO not connected\n(no ADC on Pi 5)",
            ha="right", va="top", fontsize=8, color=GRAY)

    ax.text(6.0, 0.55,
            "VCC -> 3.3V, GND -> GND, DO -> GPIO17 (physical pin 11)",
            ha="center", va="center", fontsize=10, fontweight="bold",
            color="#333333")

    fig.tight_layout()
    fig.savefig(FIG / "wiring_diagram.png", dpi=220)
    plt.close(fig)


def model_comparison():
    labels = [
        "Persistence\n(30 min)",
        "LSTM\n(30 min)",
        "Linear regression\n(12 h)",
        "LSTM recursive\n(12 h)",
    ]
    values = [
        pp(METRICS["base_rmse"]),
        pp(METRICS["lstm_rmse"]),
        METRICS["lr_rmse_pp"],
        pp(METRICS["lstm12_rmse"]),
    ]
    colors = [GRAY, GREEN, BLUE, ORANGE]

    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    bars = ax.bar(labels, values, color=colors, width=0.6)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.02,
                "%.2f" % value, ha="center", va="bottom", fontsize=10)
    ax.set_ylabel("RMSE (percentage points)")
    ax.set_title("Model Comparison: RMSE")
    ax.set_ylim(0, max(values) * 1.25)
    ax.grid(True, axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "model_comparison.png", dpi=220)
    plt.close(fig)


HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
DONE_FILL = PatternFill("solid", fgColor="E2EFDA")


def write_table(ws, headers, rows, widths):
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center",
                                   wrap_text=True)
        cell.border = BORDER

    for row in rows:
        ws.append(row)

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row,
                            max_col=len(headers)):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER

    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 30


def agile_workbook():
    wb = Workbook()

    # Product Backlog
    ws = wb.active
    ws.title = "Product Backlog"
    headers = ["ID", "User Story", "Priority", "Story Points",
               "Acceptance Criteria", "Status"]
    rows = [
        (s["id"], s["story"], s["priority"], s["points"],
         s["acceptance"], s["status"])
        for s in USER_STORIES
    ]
    write_table(ws, headers, rows, [10, 62, 10, 12, 55, 10])
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=6):
        if row[5].value == "Done":
            for cell in row:
                cell.fill = DONE_FILL

    # Sprint Backlog
    ws = wb.create_sheet("Sprint Backlog")
    headers = ["Task ID", "User Story", "Task", "Estimated Hours",
               "Actual Hours", "Status"]
    rows = SPRINT_TASKS
    write_table(ws, headers, rows, [10, 12, 58, 15, 13, 10])
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=6):
        if row[5].value == "Done":
            for cell in row:
                cell.fill = DONE_FILL
    total_row = ws.max_row + 1
    ws.cell(row=total_row, column=3, value="Total").font = Font(bold=True)
    ws.cell(row=total_row, column=4,
            value="=SUM(D2:D%d)" % (total_row - 1)).font = Font(bold=True)
    ws.cell(row=total_row, column=5,
            value="=SUM(E2:E%d)" % (total_row - 1)).font = Font(bold=True)

    # Burndown
    ws = wb.create_sheet("Burndown")
    headers = ["Day", "Date", "Estimated Remaining (h)",
               "Actual Remaining (h)"]
    rows = [
        (d, DATES[d], ESTIMATED[d], ACTUAL[d])
        for d in DAYS
    ]
    write_table(ws, headers, rows, [8, 14, 22, 20])
    chart = LineChart()
    chart.title = "Sprint Burndown Chart"
    chart.style = 12
    chart.y_axis.title = "Remaining work (hours)"
    chart.x_axis.title = "Sprint day"
    data = Reference(ws, min_col=3, max_col=4, min_row=1,
                     max_row=len(rows) + 1)
    cats = Reference(ws, min_col=1, min_row=2, max_row=len(rows) + 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.height = 9
    chart.width = 17
    ws.add_chart(chart, "F2")

    # Daily Scrum
    ws = wb.create_sheet("Daily Scrum")
    headers = ["Date", "Done Yesterday", "Plan Today", "Blockers"]
    write_table(ws, headers, DAILY_SCRUM, [14, 55, 55, 38])

    # Sprint Review
    ws = wb.create_sheet("Sprint Review")
    headers = ["Item", "Description"]
    rows = [
        ("Sprint Goal",
         "Deliver a reproducible data pipeline, two prediction models "
         "and a complete report within one two-week sprint."),
        ("Delivered Increment",
         "Data generator, preprocessing pipeline, descriptive analysis, "
         "linear regression, LSTM, figures, Agile workbook and report."),
        ("What Went Well",
         "Modular scripts, fixed random seed, time-of-day features and "
         "a clear chronological evaluation protocol."),
        ("What Could Improve",
         "Collect a longer real dataset with an ADC, add temperature and "
         "air-humidity features, and start report drafting earlier."),
        ("Retrospective Action",
         "Add an ADS1115/MCP3008 ADC and a direct multi-step LSTM in the "
         "next iteration."),
    ]
    write_table(ws, headers, rows, [24, 95])

    for sheet in wb.worksheets:
        sheet.sheet_view.showGridLines = True

    out = DOCS / "Agile_Project_Management.xlsx"
    wb.save(out)
    print("Wrote", out)


def main():
    burndown_chart()
    wiring_diagram()
    model_comparison()
    agile_workbook()
    print("Assets generated in", FIG, "and", DOCS)


if __name__ == "__main__":
    main()
