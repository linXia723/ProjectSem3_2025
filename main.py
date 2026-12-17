#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
One-command entry point for the whole project.

Usage:
    python main.py
    python main.py --days 7 --interval 30
    python main.py --skip-lstm

The script runs, in order:
    1. simulate_data.py  -> data/moisture.csv
    2. preprocess.py     -> data/processed.csv
    3. analysis.py       -> figures/*.png, descriptive statistics
    4. regression.py     -> figures/linear_regression.png, metrics
    5. lstm.py           -> models/lstm.pt, figures/lstm_*.png, metrics
"""

import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
PY = sys.executable


def run_step(script, *args):
    path = os.path.join(SRC, script)
    cmd = [PY, path] + list(args)
    print("\n" + "=" * 70, flush=True)
    print("RUN:", " ".join(cmd), flush=True)
    print("=" * 70, flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)
    print("DONE:", script, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=float, default=5,
                        help="number of simulated days")
    parser.add_argument("--interval", type=int, default=30,
                        help="sampling interval in minutes")
    parser.add_argument("--seed", type=int, default=42,
                        help="random seed")
    parser.add_argument("--skip-lstm", action="store_true",
                        help="skip the LSTM step")
    args = parser.parse_args()

    for folder in ("data", "figures", "models"):
        os.makedirs(os.path.join(ROOT, folder), exist_ok=True)

    run_step(
        "simulate_data.py",
        "--days", str(args.days),
        "--interval", str(args.interval),
        "--seed", str(args.seed),
        "--out", "data/moisture.csv",
    )
    run_step("preprocess.py")
    run_step("analysis.py")
    run_step("regression.py")

    if args.skip_lstm:
        print("\nSkipping LSTM (--skip-lstm).")
    else:
        try:
            import torch  # noqa: F401
        except ImportError:
            print("\nPyTorch is not installed; skipping LSTM.")
            print("Install it with: pip install torch")
        else:
            run_step("lstm.py")

    print("\nAll done.")
    for folder in ("data", "figures", "models"):
        print("\n[%s]" % folder)
        for name in sorted(os.listdir(os.path.join(ROOT, folder))):
            if name == "__pycache__":
                continue
            print("  ", name)


if __name__ == "__main__":
    main()
