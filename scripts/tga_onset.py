#!/usr/bin/env python3
"""Fit a TGA decomposition onset from two reviewed temperature windows."""

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from statistics import fmean

METHOD = "Intersection of the pre-step baseline and the descending flank of the final framework-loss step"


def number(value):
    if isinstance(value, bool):
        raise ValueError("boolean coordinate")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"invalid numeric value {value!r}") from error
    if not math.isfinite(result):
        raise ValueError("nonfinite curve value")
    return result


def load_points(path):
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = [row for row in csv.reader(stream) if row and any(c.strip() for c in row)]
        if rows and [cell.strip().lower() for cell in rows[0]] == ["x", "y"]:
            rows.pop(0)
        if any(len(row) != 2 for row in rows):
            raise ValueError("curve CSV requires two columns, x and y")
        pairs = rows
    else:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            if data.get("answer_parse_error"):
                raise ValueError("Chart-Agent answer failed to parse")
            data = data.get("answer", data.get("points"))
        if not isinstance(data, list) or any(not isinstance(p, dict) or not {"x", "y"} <= p.keys() for p in data):
            raise ValueError("expected an array of x/y objects or a Chart-Agent answer")
        pairs = [(p["x"], p["y"]) for p in data]
    points = [(number(x), number(y)) for x, y in pairs]
    if len(points) < 6 or any(a[0] >= b[0] for a, b in zip(points, points[1:])):
        raise ValueError("need at least six points with strictly ascending, unique temperatures")
    return points


def fit_window(points, window):
    pairs = [(x, y) for x, y in points if window[0] <= x <= window[1]]
    if len(pairs) < 3:
        raise ValueError(f"temperature window {window} has fewer than three points")
    x_mean = fmean(x for x, _ in pairs)
    y_mean = fmean(y for _, y in pairs)
    slope = sum((x - x_mean) * (y - y_mean) for x, y in pairs) / sum((x - x_mean)**2 for x, _ in pairs)
    error = math.sqrt(fmean((y - y_mean - slope * (x - x_mean))**2 for x, y in pairs))
    return {"count": len(pairs), "x_mean": x_mean, "y_mean": y_mean, "slope": slope, "rmse_y": error}


def normalize_temp(value, unit):
    if unit == "C":
        return value
    if unit == "K":
        return value - 273.15
    if unit == "F":
        return (value - 32) * 5 / 9
    raise ValueError("temperature unit must be C, K or F")


def calculate(points, baseline, drop, temperature_unit, y_quantity):
    windows = []
    for window in (baseline, drop):
        if not isinstance(window, (list, tuple)) or len(window) != 2:
            raise ValueError("each window needs a lower and an upper temperature")
        windows.append([number(x) for x in window])
    baseline, drop = windows
    if not points[0][0] <= baseline[0] < baseline[1] <= drop[0] < drop[1] <= points[-1][0]:
        raise ValueError("use ordered baseline and drop windows within the measured curve")
    if normalize_temp(points[0][0], temperature_unit) < -273.15:
        raise ValueError("temperature is below absolute zero")
    if y_quantity not in {"remaining_mass", "mass_loss"}:
        raise ValueError("y quantity must be remaining_mass or mass_loss")

    base_fit = fit_window(points, baseline)
    drop_fit = fit_window(points, drop)
    direction = -1 if y_quantity == "mass_loss" else 1
    base_slope, drop_slope = base_fit["slope"], drop_fit["slope"]
    if drop_slope * direction >= min(base_slope * direction, 0):
        raise ValueError("loss-step slope must show faster mass loss than the baseline")
    anchor = drop_fit["x_mean"]
    baseline_at_anchor = base_fit["y_mean"] + base_slope * (anchor - base_fit["x_mean"])
    onset = anchor + (baseline_at_anchor - drop_fit["y_mean"]) / (drop_slope - base_slope)
    if not baseline[0] <= onset < drop[1]:
        raise ValueError("intersection falls outside the bracketed loss step")
    return {
        "method": METHOD,
        "td_c": normalize_temp(onset, temperature_unit),
        "onset_axis_temperature": onset,
        "temperature_unit": temperature_unit,
        "y_quantity": y_quantity,
        "baseline": {"window": baseline, **base_fit},
        "drop": {"window": drop, **drop_fit},
    }


def calculate_curve(spec):
    return calculate(
        load_points(Path(spec["path"])), spec["baseline"], spec["drop"],
        spec["temperature_unit"], spec["y_quantity"],
    )


def plot_review(points, result, output):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    figure, axes = plt.subplots(figsize=(7.2, 4.5), layout="constrained")
    axes.plot(*zip(*points), color="#344660", marker=".", markersize=2, label="Digitized curve")
    onset = result["onset_axis_temperature"]
    for key, label, color in (
        ("baseline", "Pre-step baseline", "#287858"), ("drop", "Descending flank", "#b54b28"),
    ):
        fit = result[key]
        lo, hi = fit["window"]
        xs = [min(lo, onset), max(hi, onset)]
        ys = [fit["y_mean"] + fit["slope"] * (x - fit["x_mean"]) for x in xs]
        axes.plot(xs, ys, color=color, linestyle="--", label=label)
        axes.axvspan(lo, hi, color=color, alpha=0.11)
    axes.axvline(onset, color="#626262", linestyle=":", label=f"Td {result['td_c']:.1f} °C")
    axes.set_xlabel(f"Temperature ({result['temperature_unit']})")
    axes.set_ylabel("Remaining mass" if result["y_quantity"] == "remaining_mass" else "Mass loss")
    axes.legend()
    figure.savefig(output, dpi=170)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("curve", type=Path)
    parser.add_argument("--baseline", nargs=2, type=float, required=True)
    parser.add_argument("--drop", nargs=2, type=float, required=True)
    parser.add_argument("--temperature-unit", choices=("C", "K", "F"), required=True)
    parser.add_argument("--y-quantity", choices=("remaining_mass", "mass_loss"), required=True)
    parser.add_argument("--plot", type=Path, help="optional review PNG, requires matplotlib")
    args = parser.parse_args()
    try:
        points = load_points(args.curve)
        result = calculate(points, args.baseline, args.drop, args.temperature_unit, args.y_quantity)
        if args.plot:
            if args.plot.resolve() == args.curve.resolve():
                raise ValueError("review plot and input must be different paths")
            plot_review(points, result, args.plot)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, ArithmeticError, ImportError) as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
