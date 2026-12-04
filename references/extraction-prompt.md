# Fixed-field extraction contract

Use the following instructions for each paper. Provide its DOI, requested material and field scope, a source list with actual paths, and the full text. Include the PDF, supporting information, and any existing curve logs or point arrays when available.

> Identify each experimentally studied sample within the requested material scope. For UiO-66 or Ce-BDC, use the title and abstract to find leads, then match the TGA legend and caption to the experimental sample. Keep separate records for different preparations. Use authors' sample labels and include the material name when needed to distinguish them. For an unnamed sample, use a stable section or table locator plus a recipe identifier. Record explicit evidence that identifies the sample.
>
> Link Td to the measured sample and distinguish final framework collapse from solvent loss and other events. For a Td–DC task, match existing points by DOI and sample, then follow the [TGA workflow](tga-workflow.md) for the Td mass check and DC calculation. Record missing or ambiguous readouts with the source and reason. For a Td–CAN task, look for a positive, quantifiable CAN dose in the same sample's recipe after confirming Td. Distinguish the synthesis from washing, activation, characterization, and unrelated recipes. Use `scope: "uncertain"` for unresolved sample identity.
>
> Return exactly one JSON object using the contract below, even for a paper with zero eligible samples. Attach a verbatim quote and source to each reported measurement. Use the shortest passage or table row that identifies the value. Provide extra evidence when recipe and sample assignment are in different locations. Preserve reported numbers and units. Prefer a directly reported mass for CAN and H2BDC and note inconsistent alternatives. For CAN given as a solution return its concentration and volume. Fill other synthesis fields only when supported, including H2BDC only when that reagent is used. Record separately reported water for the water field. When water is documented only as part of an aqueous stock, put that fact in a note and leave water unreported.
> For a solvent added in multiple synthesis steps, keep each explicitly quantified volume with its own evidence under `sum`. Only combine amounts that are part of the same preparation and are not duplicated in a separate table or description.
>
> Use `room_temperature` for explicit room temperature or RT. Put relevant ranges or contradictory values in a note and use `ambiguous`. Use `not_used` only where the source establishes that a particular component was unused, such as a complete recipe specifying a sole solvent. Use `not_reported` for missing fields. Keep example answers and legacy CSV values out of the paper evidence.
>
> Keep thermal analysis separate from synthesis. For a published thermal value, record its definition in `method`. For graph-only evidence use `figure_only` with the sample, figure and curve label. Use `curve_onset` for a fitted Td and `calculated` for a reviewed curve-derived DC. A Td below 70% remaining mass stays pending until the source figure supports it. Keep numeric candidates and the reasons for exclusion or an unresolved 70% check in the paired audit. Cite the reviewed source panel for each calculated value.

## JSON contract

An input file contains a paper object or a list of paper objects. Use UTF-8. Source paths are absolute or relative to the containing JSON file. Use `text` sources for TXT or Markdown and `pdf` for visual PDF evidence. Use lowercase DOI strings without the URL prefix. Each document includes `doi`, `sources`, and `samples`. If the DOI is unresolved, set `doi` to null and supply a stable `paper_id` from the archive or source filename. Add an optional document `note` to explain a source gap or an empty result.

Each sample has `sample_name`, `scope` (`in_scope` or `uncertain`), `sample_evidence`, and `fields`. Include `note` for uncertain samples. The `fields` object contains exactly these keys.

| Field | Raw units or forms |
| --- | --- |
| `can`, `h2bdc` | `mg`, `g`, `ug`, `mol`, `mmol`, `umol`. CAN also supports a stock solution. |
| `hcooh`, `water` | `L`, `mL`, `uL` |
| `dmf` | Volume, mass, or amount of substance using the units above |
| `reaction_temperature`, `td` | `C`, `K`, `F`. Explicit RT is supported for synthesis. |
| `reaction_time` | `s`, `min`, `h`, `d` |
| `dc` | `%` or `fraction` with a documented definition |

Every field has `status`. Use one of the forms below. The fragments use fictional short evidence and illustrate the structure. Copy quotes from the actual source.

```json
{"status":"reported","value":24,"unit":"h","evidence":[{"source":"main","line":12,"quote":"stirred for 24 h at RT"}]}
```
```json
{"status":"room_temperature","evidence":[{"source":"main","line":12,"quote":"stirred for 24 h at RT"}]}
```
```json
{"status":"stock_solution","volume":{"value":2.4,"unit":"mL"},"concentration":{"value":0.533,"unit":"M"},"evidence":[{"source":"main","line":17,"quote":"2.4 mL of aqueous CAN solution (0.533 M)"}]}
```

The allowed status and extra keys are as follows.

| Status | Additional keys |
| --- | --- |
| `reported` | `value`, `unit`, `evidence`. For Td and DC also include `method`. |
| `stock_solution` | CAN only. `volume` and `concentration` each contain `value` and `unit`. Concentration units are `M`, `mM`, `mol/L` or `mmol/L`. Include `evidence`. |
| `stock_mass_fraction` | CAN only. Use `mass` with `value` and `unit`, explicit `fraction` as a number (for example 0.296 for 0.296 g/g), and `evidence`. |
| `sum` | HCOOH, water or DMF only. `components` contains at least two volume additions, each with `value`, `unit` and `evidence`. |
| `room_temperature` | Reaction temperature only. Include `evidence`. |
| `not_used` | CAN, H2BDC, HCOOH, water or DMF only. Include `evidence`. |
| `not_reported` | Optional `evidence` and `note`. |
| `ambiguous` | Include `evidence` and `note`. |
| `figure_only` | Td/DC only. Include `evidence` and `note` with the figure and relevant curve information. |
| `curve_onset` | Td only. Include `curve` (digitized file, fit windows, and axis metadata) and PDF `evidence`. See the [TGA workflow](tga-workflow.md). |
| `calculated` | DC only. Use `value`, `unit`, `method`, and PDF `evidence`. Keep the two readouts, mass model, and source-point paths in the companion audit. |

Each `evidence` and `sample_evidence` is a list. Text evidence has `source` and `quote`, plus optional one-based `line` of the first quoted text and optional `locator` (e.g. Table 1). For a multi-row Markdown table, cite its header and sample row separately if needed. PDF visual evidence has `source`, one-based `page` in the PDF file, and `locator` (e.g. Figure 2e, curve UiO-66(Ce)-H). After someone independently checks a PDF locator, record their identifier in `reviewed_by`. Leave a numeric value out of the CSV while its visual evidence awaits review.

```json
{
  "doi": "10.0000/example",
  "sources": {
    "main": {"kind": "text", "path": "paper.txt"},
    "si": {"kind": "pdf", "path": "supplement.pdf"}
  },
  "samples": []
}
```

## Audit rules

- Read the quotes against the original table headers and sample labels. Recipe temperatures cannot be sourced from a heating ramp or washing/drying condition.
- Check whether an RT conversion, stock-solvent assumption, or density conversion explains a discrepancy before revising any reference data. The normalization companion JSON shows which rule was used for every value.
- When comparing systems, hold out whole DOI groups and use verified original evidence to score sample coverage, field accuracy, and unsupported values. Preserve incompatible thermal definitions in the audit.
- For Td–DC, retain one audit record per requested sample, including unprocessed samples. Include DOI, sample, legend, point path, whether points were reused, the remaining mass at Td and 70% review result, the two DC readouts and formula, and the reason for each held or excluded field. The generic normalizer converts values. For the final paired table include only confirmed curve DC and Td whose mass check passed or whose low ordinate was supported by source review.
