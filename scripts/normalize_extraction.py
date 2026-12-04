#!/usr/bin/env python3
"""Convert validated MOF extractions to CSV and an evidence audit JSON."""

import argparse
import csv
import json
import sys
from decimal import Decimal, localcontext
from pathlib import Path

from tga_onset import calculate_curve
from validate_extraction import (
    AMOUNT, CONCENTRATION, DOI, MASS, TIME, VOLUME, decimal_value, load_extractions,
    required_text, sample_key,
)

MOLAR_MASS = {"can": Decimal("548.22"), "h2bdc": Decimal("166.13"), "dmf": Decimal("73.09")}
COLUMNS = {
    "can": "can_amount_mg",
    "h2bdc": "h2bdc_amount_mg",
    "hcooh": "hcooh_volume_ml",
    "water": "water_volume_ml",
    "dmf": "dmf_volume_ml",
    "reaction_temperature": "reaction_temperature_c",
    "reaction_time": "reaction_time_min",
    "td": "td_c",
    "dc": "dc_percent",
}
HEADER = ["sample_id", *COLUMNS.values(), "doi", "provenance_status", "source_group"]
MICRO = Decimal("0.000001")


def format_decimal(value):
    with localcontext() as context:
        context.prec = max(context.prec, value.adjusted() + 8)
        rounded = value.quantize(MICRO)
    if not rounded:
        return "0"
    return format(rounded, "f").rstrip("0").rstrip(".")


def read_sample_map(path):
    if path is None:
        return {}
    result = {}
    ids = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        headers = set(reader.fieldnames or [])
        if headers == {"doi", "sample_name", "sample_id"}:
            paper_column = "doi"
        elif headers == {"paper_id", "sample_name", "sample_id"}:
            paper_column = "paper_id"
        else:
            raise ValueError("sample map requires doi or paper_id, sample_name, and sample_id")
        for row in reader:
            if None in row:
                raise ValueError(f"sample map line {reader.line_num} has extra cells")
            paper_id = required_text(row[paper_column])
            name = required_text(row["sample_name"])
            sample_id = required_text(row["sample_id"])
            key = sample_key(paper_id, name)
            if (paper_column == "doi" and not DOI.fullmatch(paper_id.lower())) or key in result or sample_id in ids:
                raise ValueError(f"sample map line {reader.line_num} has an invalid or duplicate identifier")
            result[key] = sample_id
            ids.add(sample_id)
    return result


def unreviewed_pdf(evidence, sources):
    return any(sources[item["source"]]["kind"] == "pdf" and "reviewed_by" not in item
               for item in evidence)


def convert(field, entry, room_c, dmf_density):
    status = entry["status"]
    if status in {"not_reported", "ambiguous", "figure_only"}:
        return None, status
    if status == "not_used":
        return Decimal(0), "explicitly not used"
    if status == "sum":
        ml = sum(
            decimal_value(component["value"]) * VOLUME[component["unit"]]
            for component in entry["components"]
        )
        return ml, "sum of separately reported volume additions converted to mL"
    if status == "room_temperature":
        if room_c is None:
            return None, "room temperature retained without a numeric assumption"
        return room_c, f"room temperature assumed to be {room_c} C"
    if status == "stock_solution":
        volume = entry["volume"]
        concentration = entry["concentration"]
        ml = decimal_value(volume["value"]) * VOLUME[volume["unit"]]
        mol_per_l = decimal_value(concentration["value"]) * CONCENTRATION[concentration["unit"]]
        mass = ml * mol_per_l * MOLAR_MASS["can"]
        return mass, f"mL of stock × mol/L × {MOLAR_MASS['can']} mg/mmol of CAN"
    if status == "stock_mass_fraction":
        mass = entry["mass"]
        return decimal_value(mass["value"]) * MASS[mass["unit"]] * decimal_value(entry["fraction"]), "stock mass in mg × CAN mass fraction"

    value, unit = decimal_value(entry["value"]), entry["unit"]
    if field in {"reaction_temperature", "td"}:
        if unit == "K":
            return value - Decimal("273.15"), "K to C"
        if unit == "F":
            return (value - 32) * 5 / 9, "F to C"
        return value, "reported in C"
    if field == "reaction_time":
        return value * TIME[unit] / 60, f"{unit} to min"
    if field == "dc":
        if status == "calculated":
            return (value * 100 if unit == "fraction" else value), entry["method"]
        return (value * 100, "fraction to percent") if unit == "fraction" else (value, "reported in percent")
    if unit in VOLUME:
        return value * VOLUME[unit], f"{unit} to mL"
    if unit in MASS:
        mg, rule = value * MASS[unit], f"{unit} to mg"
    else:
        mg = value * AMOUNT[unit] * MOLAR_MASS[field]
        rule = f"{unit} to mmol × {MOLAR_MASS[field]} mg/mmol"
    if field == "dmf":
        if dmf_density is None:
            return None, "DMF density required for reporting mL"
        return mg / (1000 * dmf_density), f"{rule}, then DMF density {dmf_density} g/mL"
    return mg, rule


def normalize(papers, sample_map, room_c, dmf_density):
    rows, audit, issues = [], [], []
    used_ids = set()
    for paper in papers:
        doi, sources = paper["doi"], paper["sources"]
        paper_id = doi or paper["paper_id"]
        audited_samples = []
        for sample in paper["samples"]:
            name = sample["sample_name"]
            if sample["scope"] == "uncertain" or unreviewed_pdf(sample["sample_evidence"], sources):
                decision = ("sample scope uncertain" if sample["scope"] == "uncertain"
                            else "sample identification awaits PDF review")
                audited_samples.append({**sample, "exported": False, "export_reason": decision})
                continue
            sample_id = sample_map.get(sample_key(paper_id, name), f"{paper_id}#{name.strip()}")
            if sample_id in used_ids:
                raise ValueError(f"duplicate output sample_id {sample_id!r}")
            used_ids.add(sample_id)
            row = {
                "sample_id": sample_id,
                "doi": doi,
                "provenance_status": "doi_available" if doi else "source_unverified",
                "source_group": doi or f"local:{paper_id.casefold()}",
            }
            normalized = {}
            for field, column in COLUMNS.items():
                entry = sample["fields"][field]
                fit = None
                evidence = entry.get("evidence", [])
                if entry["status"] == "sum":
                    evidence = [item for part in entry["components"] for item in part["evidence"]]
                if unreviewed_pdf(evidence, sources):
                    value, rule = None, "PDF evidence awaits review"
                elif entry["status"] == "curve_onset":
                    fit = calculate_curve(entry["curve"])
                    value, rule = decimal_value(fit["td_c"]), fit["method"]
                else:
                    value, rule = convert(field, entry, room_c, dmf_density)
                if rule == "DMF density required for reporting mL":
                    issues.append(f"{paper_id} / {name}: {rule}")
                row[column] = None if value is None else format_decimal(value)
                normalized[column] = {"value": row[column], "rule": rule}
                if fit is not None:
                    normalized[column]["fit"] = fit
            rows.append(row)
            audited_samples.append({**sample, "sample_id": sample_id, "exported": True, "normalized": normalized})
        audit.append({**paper, "samples": audited_samples})
    return rows, audit, issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+")
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--sample-map", type=Path)
    room = parser.add_mutually_exclusive_group()
    room.add_argument("--room-temperature-c", default="30")
    room.add_argument("--keep-room-temperature", action="store_true")
    parser.add_argument("--dmf-density-g-ml")
    args = parser.parse_args()

    papers, errors, warnings = load_extractions(args.inputs)
    for message in warnings + errors:
        print(message, file=sys.stderr)
    if errors:
        return 1
    try:
        protected = {path.resolve() for path in args.inputs}
        protected.update(Path(s["path"]) for paper in papers for s in paper["sources"].values())
        protected.update(
            Path(sample["fields"]["td"]["curve"]["path"])
            for paper in papers for sample in paper["samples"]
            if sample["fields"]["td"]["status"] == "curve_onset"
        )
        if args.sample_map:
            protected.add(args.sample_map.resolve())
        outputs = {args.csv.resolve(), args.audit.resolve()}
        if len(outputs) != 2 or outputs & protected:
            raise ValueError("output paths must be distinct from each other and all inputs")
        room_c = None if args.keep_room_temperature else decimal_value(args.room_temperature_c)
        dmf_density = None if args.dmf_density_g_ml is None else decimal_value(args.dmf_density_g_ml)
        if room_c is not None and room_c < Decimal("-273.15"):
            raise ValueError("assumed room temperature is below absolute zero")
        if dmf_density is not None and dmf_density <= 0:
            raise ValueError("DMF density must be positive")
        rows, audit, issues = normalize(papers, read_sample_map(args.sample_map), room_c, dmf_density)
        for issue in issues:
            print(f"NOTE {issue}", file=sys.stderr)
        for path in (args.csv, args.audit):
            path.parent.mkdir(parents=True, exist_ok=True)
        args.audit.write_text(json.dumps({"papers": audit}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with args.csv.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=HEADER)
            writer.writeheader()
            writer.writerows(rows)
    except (ValueError, OSError, ArithmeticError) as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 1
    print(f"Exported {len(rows)} samples from {len(papers)} papers.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
