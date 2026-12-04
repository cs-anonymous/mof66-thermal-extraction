#!/usr/bin/env python3
"""Calculate Td remaining mass and DC from reviewed TGA readouts."""

import argparse
import json
import sys
from bisect import bisect_left
from pathlib import Path
from statistics import median

from tga_onset import load_points, number


def interpolate(points, temperature):
    index = bisect_left(points, (temperature, float("-inf")))
    if index < len(points) and points[index][0] == temperature:
        return points[index][1]
    if index in (0, len(points)):
        return None
    left_x, left_y = points[index - 1]
    right_x, right_y = points[index]
    return left_y + (right_y - left_y) * (temperature - left_x) / (right_x - left_x)


def calculate(args, points):
    if args.initial_mass is not None and args.initial_mass <= 0:
        raise ValueError("initial mass must be positive")
    raw_at_td = interpolate(points, args.td_axis)
    if args.y_quantity == "mass_loss":
        if args.initial_mass is None:
            raise ValueError("cumulative mass loss requires a verified initial mass in the same units")
        points = [(x, args.initial_mass - y) for x, y in points]

    at_td = interpolate(points, args.td_axis)
    result = {
        "curve": str(args.curve),
        "td_axis_temperature": args.td_axis,
        "y_quantity": args.y_quantity,
        "observed_y_at_td": raw_at_td,
        "initial_mass": args.initial_mass,
        "remaining_mass_at_td": at_td,
        "remaining_mass_at_td_percent": None,
        "td_mass_status": "missing_curve_at_td" if at_td is None else "initial_mass_unverified",
        "dc_status": "not_calculated",
        "dc_percent": None,
    }
    if at_td is not None and args.initial_mass is not None:
        percent = 100 * at_td / args.initial_mass
        result["remaining_mass_at_td_percent"] = percent
        if not 0 <= percent <= 100:
            result["td_mass_status"] = "check_mass_axis"
        else:
            result["td_mass_status"] = "below_70_review" if percent < 70 else "at_least_70"

    if args.pre_step_temperature is None:
        return result

    ideal_framework, ideal_residue = args.ideal_masses
    if not ideal_framework > ideal_residue > 0:
        raise ValueError("ideal masses must satisfy framework > residue > 0")
    y1 = args.pre_step_mass
    if y1 is None:
        y1 = interpolate(points, args.pre_step_temperature)
    result.update(y1_temperature=args.pre_step_temperature, y1_mass=y1, ideal_masses=args.ideal_masses,
                  y1_method="documented_pre_step" if args.pre_step_mass is not None else "curve_interpolation")
    if args.plateau:
        start, end = args.plateau
        if not args.pre_step_temperature < start < end:
            raise ValueError("the plateau interval must follow the pre-step readout")
        tail = [y for x, y in points if start <= x <= end]
        y2 = median(tail) if len(tail) >= 3 and points[0][0] <= start and end <= points[-1][0] else None
        result.update(y2_method="plateau_median", y2_window=args.plateau, y2_point_count=len(tail),
                      y2_mass_range=[min(tail), max(tail)] if tail else None)
    else:
        y2 = args.residue_mass
        result["y2_method"] = "documented_residue"
    result["y2_mass"] = y2
    if y1 is None or y2 is None:
        result["dc_status"] = "missing_pre_step_or_plateau"
        return result
    if not y1 > y2 > 0:
        result["dc_status"] = "invalid_mass_readouts"
        return result
    theoretical_loss = ideal_framework / ideal_residue - 1
    measured_loss = y1 / y2 - 1
    dc = 100 * (theoretical_loss - measured_loss) / theoretical_loss
    result["dc_percent"] = dc
    result["dc_status"] = "calculated" if 0 <= dc <= 100 else "out_of_range_review"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("curve", type=Path)
    parser.add_argument("--td-axis", type=number, required=True, help="Td in the point file's x-axis units")
    parser.add_argument("--y-quantity", required=True, choices=("remaining_mass", "mass_loss"))
    parser.add_argument("--initial-mass", type=number, help="verified initial mass in the file's y-axis units")
    parser.add_argument("--pre-step-temperature", type=number)
    parser.add_argument("--pre-step-mass", type=number, help="source-documented pre-step remaining mass")
    parser.add_argument("--ideal-masses", nargs=2, type=number, metavar=("FRAMEWORK", "RESIDUE"))
    residue = parser.add_mutually_exclusive_group()
    residue.add_argument("--plateau", nargs=2, type=number, metavar=("START", "END"))
    residue.add_argument("--residue-mass", type=number, help="source-documented final remaining mass")
    args = parser.parse_args()
    dc_inputs = (args.pre_step_temperature is not None, args.ideal_masses is not None,
                 args.plateau is not None or args.residue_mass is not None)
    if (any(dc_inputs) or args.pre_step_mass is not None) and not all(dc_inputs):
        parser.error("DC requires pre-step temperature, ideal masses, and a plateau or documented residue")
    try:
        print(json.dumps(calculate(args, load_points(args.curve)), indent=2, allow_nan=False))
    except (OSError, ValueError, ArithmeticError) as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
