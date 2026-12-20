"""Generate the schematic figures used in the report."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "docs" / "images"
IMG.mkdir(parents=True, exist_ok=True)


def box(ax, x, y, w, h, text, face="#eef3fb", edge="#2f5597", size=10):
    patch = FancyBboxPatch((x, y), w, h,
                           boxstyle="round,pad=0.4,rounding_size=1.2",
                           linewidth=1.2, facecolor=face, edgecolor=edge)
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=size, family="DejaVu Sans")


def wiring():
    fig, ax = plt.subplots(figsize=(12, 6.4))
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 64)
    ax.axis("off")

    box(ax, 4, 10, 30, 40,
        "Raspberry Pi 5\n\n3.3 V  (pin 1)\nGND   (pin 6)\nSDA   (pin 3)\nSCL   (pin 5)", size=10.5)
    box(ax, 45, 14, 30, 32,
        "ADS1115 (I2C)\n\nVDD\nGND\nSDA\nSCL\nADDR\nA0", size=10)
    box(ax, 86, 20, 30, 22,
        "FC-28 probe\n\nVCC\nGND\nAO\nDO (not used)", size=10)

    # power and ground rails
    ax.plot([19, 101], [54, 54], color="#c00000", linewidth=2.4)
    ax.plot([19, 19], [50, 54], color="#c00000", linewidth=2.4)
    ax.plot([60, 60], [46, 54], color="#c00000", linewidth=2.4)
    ax.plot([101, 101], [42, 54], color="#c00000", linewidth=2.4)
    ax.text(36, 56.5, "3.3 V rail", color="#c00000", fontsize=10)

    ax.plot([19, 101], [6, 6], color="#404040", linewidth=2.4)
    ax.plot([19, 19], [6, 10], color="#404040", linewidth=2.4)
    ax.plot([60, 60], [6, 14], color="#404040", linewidth=2.4)
    ax.plot([75, 75], [6, 14], color="#404040", linewidth=2.4)
    ax.plot([101, 101], [6, 20], color="#404040", linewidth=2.4)
    ax.text(36, 3.0, "GND rail", color="#404040", fontsize=10)

    # I2C
    ax.plot([34, 45], [38, 34], color="#2e7d32", linewidth=2.0)
    ax.plot([34, 45], [34, 28], color="#1565c0", linewidth=2.0)
    ax.text(38.5, 39.5, "SDA", color="#2e7d32", fontsize=9, rotation=-15)
    ax.text(38.5, 30.0, "SCL", color="#1565c0", fontsize=9, rotation=-15)

    # analog
    ax.plot([75, 86], [30, 30], color="#ef6c00", linewidth=2.4)
    ax.text(78.0, 31.6, "AO", color="#ef6c00", fontsize=9)

    ax.plot([75, 75], [22, 14], color="#404040", linewidth=1.5)
    ax.text(77.0, 18.0, "ADDR -> GND", color="#404040", fontsize=8.5)

    ax.text(60, 61, "Wiring diagram: Raspberry Pi 5 + ADS1115 + FC-28",
            ha="center", fontsize=15, fontweight="bold")
    fig.tight_layout()
    fig.savefig(IMG / "wiring_diagram.png", dpi=200)
    plt.close(fig)


def architecture():
    fig, ax = plt.subplots(figsize=(12, 5.8))
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 58)
    ax.axis("off")

    box(ax, 3, 30, 28, 16,
        "Public dataset\nAloe vera / ESP32\n14 days", face="#e2efda", edge="#548235", size=9.5)
    box(ax, 3, 4, 28, 14,
        "Acquisition code\nsample.py (simulator)\nhardware_logger.py (ADS1115)\nseparate hardware_log.csv",
        face="#fff2cc", edge="#bf9000", size=8.5)
    box(ax, 42, 30, 24, 16,
        "data/raw/\npublic_plant_log.csv\n672 samples", face="#deebf7", edge="#2f5597", size=9.5)
    box(ax, 76, 34, 38, 16,
        "analysis.py\nload -> denoise -> normalise\n-> regression + LSTM", face="#fce4d6", edge="#c55a11", size=9.5)
    box(ax, 76, 12, 38, 14,
        "metrics + figures\n(CSV, JSON, PNG)", face="#ede7f6", edge="#5b3fa0", size=9.5)
    box(ax, 42, 4, 24, 14,
        "report/\nPDF report", face="#f2f2f2", edge="#7f7f7f", size=9.5)

    def arrow(x1, y1, x2, y2, style="-|>"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2),
                                     arrowstyle=style, mutation_scale=16,
                                     linewidth=1.5, color="#404040"))

    arrow(31, 38, 42, 38)
    arrow(66, 38, 76, 42)
    arrow(95, 34, 95, 26)
    arrow(95, 12, 66, 11)
    arrow(31, 12, 42, 11)
    ax.text(34, 46, "30-min CSV", fontsize=9)
    ax.text(68, 47, "pandas/numpy", fontsize=9)
    ax.text(104, 23, "figures", fontsize=9, ha="center")
    ax.text(60, 20, "report inputs", fontsize=9)
    ax.text(17, 26, "public data", fontsize=9, ha="center")

    ax.text(60, 55, "Software architecture and data flow", ha="center",
            fontsize=15, fontweight="bold")
    fig.tight_layout()
    fig.savefig(IMG / "system_architecture.png", dpi=200)
    plt.close(fig)


def repository():
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.axis("off")
    tree = """ProjectSem3_2025/
|-- sample.py                 simulated logger (standard library)
|-- hardware_logger.py        ADS1115 logger for the real FC-28 probe
|-- analysis.py               cleaning, statistics, regression, LSTM
|-- data/
|   |-- raw/public_plant_log.csv   672 samples, 30-minute interval
|   |-- raw/mock_log.csv           337-sample simulated example
|   |-- raw/hardware_log.csv       short real-hardware validation
|   `-- processed/                 cleaned data, statistics, metrics
|-- docs/
|   |-- sprint_plan.xlsx           backlog, sprint plan, burndown
|   `-- images/                    figures used in this report
|-- report/                        final report PDF
|-- requirements.txt
|-- requirements-hardware.txt
`-- README.md"""
    ax.text(0.02, 0.97, "GitHub repository structure", fontsize=16,
            fontweight="bold", va="top")
    ax.text(0.04, 0.86, tree, fontsize=11, family="DejaVu Sans Mono",
            va="top", linespacing=1.45)
    fig.tight_layout()
    fig.savefig(IMG / "repository_structure.png", dpi=200)
    plt.close(fig)


def terminal():
    fig, ax = plt.subplots(figsize=(12, 4.2))
    ax.set_facecolor("#101418")
    fig.patch.set_facecolor("#101418")
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 40)
    ax.axis("off")
    lines = [
        "Plant monitor",
        "[23:03:38] Recorded successfully-Moisture Value: 65.3  Temp: 19.1C  Humidity: 56.4%",
        "Waiting 30 minutes for next reading...",
        "",
        "^C",
        "Program stopped manually. Data has been safely saved.",
    ]
    y = 33
    for line in lines:
        color = "#e6edf3" if not line.startswith("^C") else "#ff7b72"
        ax.text(5, y, line, color=color, fontsize=12,
                family="DejaVu Sans Mono", va="top")
        y -= 5.2
    fig.tight_layout()
    fig.savefig(IMG / "logger_output.png", dpi=200,
                facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    wiring()
    architecture()
    repository()
    terminal()
    print("diagrams written to", IMG)
