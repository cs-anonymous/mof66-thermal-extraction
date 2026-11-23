# Full-text extraction prompt

Use the following instructions for each paper. Provide its DOI, a source list with actual paths, and the full text. Include the PDF or supporting information when available.

> Read the complete paper and available supporting information. Identify each unmodified Ce-UiO-66 sample made from CAN and H2BDC, including eligible reference samples. Keep separate records for variations in solvent ratio, reaction time, or other conditions. Use authors' sample labels. For a genuinely unnamed sample, use a stable section/table locator plus a short recipe identifier. Record explicit evidence that identifies the sample.
>
> Extract the inputs used for synthesis. Keep them tied to the correct sample and distinguish precursor preparation, main reaction, washing, activation, and characterization. In mixed-phase or uncertain cases keep the record with `scope: "uncertain"` and explain why. Do not extract the recipes of substituted linkers, mixed-metal analogues, or other products as unmodified Ce-UiO-66.
>
> Return exactly one JSON object using the contract below, even for a paper with zero eligible samples. Attach a verbatim quote and source to each reported measurement. Use the shortest passage or table row that identifies the value. Provide extra evidence when recipe and sample assignment are in different locations. Preserve reported numbers and units. Prefer a directly reported mass for CAN and H2BDC and note inconsistent alternatives. For CAN given as a solution return its concentration and volume. Record separately reported water for the water field. When water is documented only as part of an aqueous stock, put that fact in a note and leave water unreported.
> For a solvent added in multiple synthesis steps, keep each explicitly quantified volume with its own evidence under `sum`. Only combine amounts that are part of the same preparation and are not duplicated in a separate table or description.
>
> Use `room_temperature` for explicit room temperature or RT. Put relevant ranges or contradictory values in a note and use `ambiguous`. Use `not_used` only where the source establishes that a particular component was unused, such as a complete recipe specifying a sole solvent. Use `not_reported` for missing fields. Keep example answers and legacy CSV values out of the paper evidence.
>
> Keep thermal analysis separate from synthesis. For Td or DC reported by the paper, record the sample, value, and measurement definition. State the definition in `method` and cite its evidence. For graph-only references use `figure_only` with the sample, figure and curve label. After digitization and fit-window review, use `curve_onset` for project Td as described in [the TGA workflow](tga-workflow.md). Calculating DC requires its own specified definition or formula.

## JSON contract

An input file contains a paper object or a list of paper objects. Use UTF-8. Source paths are absolute or relative to the containing JSON file. Use `text` sources for TXT or Markdown and `pdf` for visual PDF evidence. Use lowercase DOI strings without the URL prefix. Each document includes `doi`, `sources`, and `samples`. Add an optional document `note` to explain a source gap or an empty result.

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
