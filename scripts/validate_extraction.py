#!/usr/bin/env python3
"""Validate MOF extraction JSON and locate its cited text."""

import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path

from tga_onset import calculate_curve

MASS = {"ug": Decimal(".001"), "mg": Decimal(1), "g": Decimal(1000)}
AMOUNT = {"umol": Decimal(".001"), "mmol": Decimal(1), "mol": Decimal(1000)}
VOLUME = {"uL": Decimal(".001"), "mL": Decimal(1), "L": Decimal(1000)}
CONCENTRATION = {"mM": Decimal(".001"), "mmol/L": Decimal(".001"),
                 "M": Decimal(1), "mol/L": Decimal(1)}
TIME = {"s": Decimal(1), "min": Decimal(60), "h": Decimal(3600), "d": Decimal(86400)}
INGREDIENTS = {"can", "h2bdc", "hcooh", "water", "dmf"}
THERMAL = {"td", "dc"}
UNITS = {
    "can": MASS | AMOUNT,
    "h2bdc": MASS | AMOUNT,
    "hcooh": VOLUME,
    "water": VOLUME,
    "dmf": VOLUME | MASS | AMOUNT,
    "reaction_temperature": {"C", "K", "F"},
    "reaction_time": TIME,
    "td": {"C", "K", "F"},
    "dc": {"%", "fraction"},
}
DOI = re.compile(r"10\.\d{4,9}/[^\s]+")
ROOM_TEMPERATURE = re.compile(r"\b(?:room[\s-]+temperature|ambient[\s-]+temperature|rt)\b", re.I)
NUMBER = re.compile(r"(?<![\w.])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?")


def decimal_value(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError("expected a decimal number")
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError("expected a decimal number") from error
    if not result.is_finite():
        raise ValueError("expected a finite number")
    return result


def clean_text(value):
    return " ".join(unicodedata.normalize("NFKC", value).replace("\u00ad", "").split())


def sample_key(doi, name):
    return doi.casefold().strip(), clean_text(name).casefold()


def required_text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonempty text")
    return value.strip()


def object_keys(value, required, optional=()):
    if not isinstance(value, dict):
        raise ValueError("expected an object")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"missing keys {sorted(missing)}, unexpected keys {sorted(extra)}")


def positive_int(value):
    if type(value) is not int or value < 1:
        raise ValueError("expected a positive integer")
    return value


def unit_value(entry, units):
    unit = required_text(entry["unit"])
    if unit not in units:
        raise ValueError(f"unsupported unit {unit!r}")
    return decimal_value(entry["value"]), unit


@lru_cache(maxsize=32)
def read_source(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return lines, clean_text("\n".join(lines))


def validate_sources(sources, directory):
    if not isinstance(sources, dict) or not sources:
        raise ValueError("expected at least one source")
    resolved = {}
    for name, source in sources.items():
        required_text(name)
        object_keys(source, {"path", "kind"})
        path = (directory / required_text(source["path"])).resolve(strict=True)
        if not path.is_file():
            raise ValueError(f"{path} is not a file")
        kind = source["kind"]
        if kind == "text":
            read_source(path)
        elif kind == "pdf":
            with path.open("rb") as stream:
                if b"%PDF-" not in stream.read(1024):
                    raise ValueError(f"{path} has no PDF header")
        else:
            raise ValueError(f"unknown source kind {kind!r}")
        resolved[name] = {"kind": kind, "path": str(path)}
    return resolved


def validate_evidence(items, sources):
    if not isinstance(items, list) or not items:
        raise ValueError("expected at least one evidence item")
    quotes = []
    pending_pdf = False
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("expected an evidence object")
        source = sources.get(required_text(item.get("source")))
        if source is None:
            raise ValueError(f"unknown evidence source {item['source']!r}")
        if "locator" in item:
            required_text(item["locator"])
        if source["kind"] == "pdf":
            object_keys(item, {"source", "page", "locator"}, {"reviewed_by"})
            positive_int(item["page"])
            if "reviewed_by" in item:
                required_text(item["reviewed_by"])
            else:
                pending_pdf = True
            continue
        object_keys(item, {"source", "quote"}, {"line", "locator"})
        quote = clean_text(required_text(item["quote"]))
        if not quote:
            raise ValueError("empty normalized evidence quote")
        lines, searchable = read_source(Path(source["path"]))
        if "line" in item:
            start = positive_int(item["line"]) - 1
            if start >= len(lines) or not clean_text(lines[start]):
                raise ValueError(f"invalid quote start line in {source['path']}")
            # Include enough following lines for the quote, then require it to start
            # on the cited line instead of merely occurring elsewhere in the window.
            stop = start + 1
            length = len(clean_text(lines[start]))
            needed = length + len(quote)
            while stop < len(lines) and length < needed:
                length += len(clean_text(lines[stop])) + 1
                stop += 1
            first_line = clean_text(lines[start])
            searchable = clean_text("\n".join(lines[start:stop]))
            match = searchable.find(quote)
            if not 0 <= match < len(first_line):
                raise ValueError(f"quote does not start on the cited line in {source['path']}")
        elif quote not in searchable:
            raise ValueError(f"quote does not match {source['path']}")
        quotes.append(quote)
    return quotes, pending_pdf


def validate_field(field, entry, sources, directory):
    if not isinstance(entry, dict):
        raise ValueError("expected a field object")
    status = required_text(entry.get("status"))
    keys = {"status"}
    optional = {"note"}
    values = []
    if status == "reported" or (status == "calculated" and field == "dc"):
        keys.update(("value", "unit", "evidence"))
        value, unit = unit_value(entry, UNITS[field])
        if field in THERMAL:
            keys.add("method")
            required_text(entry.get("method"))
        if field == "dc" and not 0 <= value <= (100 if unit == "%" else 1):
            raise ValueError("defect content lies outside its unit's range")
        if field in {"reaction_temperature", "td"}:
            minimum = {"C": Decimal("-273.15"), "K": Decimal(0), "F": Decimal("-459.67")}
            if value < minimum[unit]:
                raise ValueError("temperature is below absolute zero")
        elif value < 0:
            raise ValueError("negative quantity")
        values = [value]
    elif status == "stock_solution" and field == "can":
        keys.update(("volume", "concentration", "evidence"))
        for name, units in (("volume", VOLUME), ("concentration", CONCENTRATION)):
            component = entry.get(name)
            object_keys(component, {"value", "unit"})
            value, _ = unit_value(component, units)
            if value <= 0:
                raise ValueError(f"{name} must be positive")
            values.append(value)
    elif status == "stock_mass_fraction" and field == "can":
        keys.update(("mass", "fraction", "evidence"))
        component = entry.get("mass")
        object_keys(component, {"value", "unit"})
        mass, _ = unit_value(component, MASS)
        fraction = decimal_value(entry.get("fraction"))
        if mass <= 0 or not 0 < fraction <= 1:
            raise ValueError("stock mass must be positive and mass fraction must be in (0, 1]")
        values = [mass, fraction]
    elif status == "sum" and field in {"hcooh", "water", "dmf"}:
        keys.add("components")
        components = entry.get("components")
        if not isinstance(components, list) or len(components) < 2:
            raise ValueError("expected at least two separately cited volume additions")
        issues = []
        for component in components:
            object_keys(component, {"value", "unit", "evidence"})
            if unit_value(component, VOLUME)[0] <= 0:
                raise ValueError("volume addition must be positive")
            issues.extend(validate_field(field, {"status": "reported", **component}, sources, directory))
        object_keys(entry, keys, optional)
        if "note" in entry:
            required_text(entry["note"])
        return list(dict.fromkeys(issues))
    elif status == "not_used" and field in INGREDIENTS:
        keys.add("evidence")
    elif status == "room_temperature" and field == "reaction_temperature":
        keys.add("evidence")
    elif status == "curve_onset" and field == "td":
        keys.update(("curve", "evidence"))
        spec = entry.get("curve")
        object_keys(spec, {"path", "baseline", "drop", "temperature_unit", "y_quantity"})
        spec["path"] = str((directory / required_text(spec["path"])).resolve(strict=True))
        calculate_curve(spec)
    elif status == "not_reported":
        optional.add("evidence")
    elif status == "ambiguous" or (status == "figure_only" and field in THERMAL):
        keys.update(("note", "evidence"))
    else:
        raise ValueError(f"invalid status {status!r} for {field}")
    object_keys(entry, keys, optional)
    if "note" in entry:
        required_text(entry["note"])
    if "evidence" not in entry:
        return []
    quotes, pending_pdf = validate_evidence(entry["evidence"], sources)
    has_pdf = any(sources[item["source"]]["kind"] == "pdf" for item in entry["evidence"])
    if status == "curve_onset" and not has_pdf:
        raise ValueError("curve onset needs a PDF panel and curve citation")
    if status == "calculated" and not has_pdf:
        raise ValueError("curve-derived DC needs a PDF panel and curve citation")
    if not has_pdf:
        numbers = {Decimal(match.replace(",", "")) for quote in quotes for match in NUMBER.findall(quote)}
        if any(value not in numbers for value in values):
            raise ValueError("reported number absent from the cited text")
        if status == "room_temperature" and not any(ROOM_TEMPERATURE.search(q) for q in quotes):
            raise ValueError("text evidence does not say room temperature")
    issues = ["PDF evidence awaits independent review"] if pending_pdf else []
    if status in {"ambiguous", "figure_only"}:
        issues.append(entry["note"])
    return issues


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load_extractions(paths):
    papers, errors, warnings = [], [], []
    paper_ids = set()
    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
        except (ValueError, OSError) as error:
            errors.append(f"{path}: {error}")
            continue
        for paper in data if isinstance(data, list) else [data]:
            try:
                object_keys(paper, {"doi", "sources", "samples"}, {"note", "paper_id"})
                doi = paper["doi"]
                if doi is None:
                    paper_id = required_text(paper.get("paper_id"))
                    if DOI.fullmatch(paper_id) or paper_id != paper["paper_id"]:
                        raise ValueError(f"invalid local paper ID {paper_id!r}")
                else:
                    paper_id = required_text(doi)
                    if doi != paper_id or doi != doi.lower() or not DOI.fullmatch(doi):
                        raise ValueError(f"invalid canonical DOI {doi!r}")
                    if "paper_id" in paper:
                        required_text(paper["paper_id"])
                if paper_id.casefold() in paper_ids:
                    raise ValueError(f"duplicate paper identifier {paper_id}")
                sources = validate_sources(paper["sources"], path.resolve().parent)
                if not isinstance(paper["samples"], list):
                    raise ValueError("samples must be a list")
                if "note" in paper:
                    required_text(paper["note"])
                paper_ids.add(paper_id.casefold())
            except (ValueError, OSError) as error:
                errors.append(f"{path}: {error}")
                continue
            names = set()
            for sample in paper["samples"]:
                label = paper_id
                try:
                    object_keys(sample, {"sample_name", "scope", "sample_evidence", "fields"}, {"note"})
                    label = f"{paper_id} / {required_text(sample['sample_name'])}"
                    key = sample_key(paper_id, sample["sample_name"])
                    if key in names:
                        raise ValueError("duplicate sample name in this paper")
                    names.add(key)
                    scope = required_text(sample["scope"])
                    if scope not in {"in_scope", "uncertain"}:
                        raise ValueError(f"invalid sample scope {scope!r}")
                    if "note" in sample or scope == "uncertain":
                        required_text(sample.get("note"))
                    if scope == "uncertain":
                        warnings.append(f"{label}: sample scope uncertain")
                    _, pending = validate_evidence(sample["sample_evidence"], sources)
                    if pending:
                        warnings.append(f"{label}: sample identification has unreviewed PDF evidence")
                    object_keys(sample["fields"], UNITS)
                except ValueError as error:
                    errors.append(f"{label}: {error}")
                    continue
                for field, entry in sample["fields"].items():
                    try:
                        issues = validate_field(field, entry, sources, path.resolve().parent)
                    except (KeyError, ValueError, TypeError, OSError, ArithmeticError) as error:
                        errors.append(f"{label} / {field}: {error}")
                    else:
                        warnings.extend(f"{label} / {field}: {issue}" for issue in issues)
            papers.append({**paper, "sources": sources})
    if not papers and not errors:
        errors.append("no paper objects found")
    return papers, errors, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+")
    args = parser.parse_args()
    papers, errors, warnings = load_extractions(args.inputs)
    for warning in warnings:
        print(f"NOTE {warning}", file=sys.stderr)
    for error in errors:
        print(f"ERROR {error}", file=sys.stderr)
    if errors:
        return 1
    print(f"Validated {len(papers)} papers, {sum(len(p['samples']) for p in papers)} samples.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
