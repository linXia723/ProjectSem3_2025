#!/usr/bin/env python3
"""Render the burndown table from the workbook as a PNG for the report."""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "docs" / "sprint_plan.xlsx"
OUTPUT = ROOT / "docs" / "images" / "burndown.png"


def main() -> None:
    if not WORKBOOK.exists():
        sys.exit("Run tools/build_sprint_plan.py first.")

    sheet = load_workbook(WORKBOOK, data_only=True)["Burndown"]
    days, ideal, actual = [], [], []
    for row in range(5, 16):
        days.append(sheet.cell(row=row, column=1).value)
        ideal.append(sheet.cell(row=row, column=3).value)
        actual.append(sheet.cell(row=row, column=4).value)

    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(days, ideal, color="#7f7f7f", linewidth=1.6, linestyle="--",
            marker="o", markersize=4, label="Estimated (ideal)")
    ax.plot(days, actual, color="#c00000", linewidth=2.2, marker="s",
            markersize=4, label="Actual")
    ax.set_title("Sprint burndown: estimated versus actual remaining work")
    ax.set_xlabel("Sprint day")
    ax.set_ylabel("Remaining work (hours)")
    ax.set_ylim(0, 44)
    ax.grid(alpha=0.3)
    ax.legend(frameon=False)
    fig.tight_layout()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT, dpi=200)
    plt.close(fig)
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
