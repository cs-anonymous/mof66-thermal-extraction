# TGA curve reuse and Td–DC calculation

## Screen papers for Td leads

Search the main text, captions, figures, and supporting information for TG/TGA/DTG, decomposition or collapse temperatures, thermal stability, and mass-loss plots or tables. Use title and abstract for material leads and check the actual measured samples and curve legends against the requested scope. Separate a usable target curve, a numeric author report, a plot or SI reference that requires follow-up, and literature mentions or other measurements. Retain a paper decision even when it yields zero curves. Record unavailable sources or unreadable panels and support resuming against the same paper and curve IDs.

## Pick the curve

Use the title and abstract to identify candidate papers. Confirm the identity of the actual measured sample with the experimental description, caption, and TGA legend. For UiO-66 and Ce-BDC studies, a text mention, CAN recipe, or figure for a different sample cannot establish the material identity. Record the DOI, sample, PDF page, panel, legend label, atmosphere, and heating rate when available. Check both axes, including units, scale factors, offsets, and the mass reference. Some papers normalize the final inorganic residue to 100%.

Read the paper's assignment of the mass-loss stages. The intended stage is the final major mass loss associated with framework collapse. Earlier solvent release and small-group loss may have separate drops. A later instrumental drift or minor tail does not establish a new framework-loss stage. If two processes overlap or the material or curve identity is unclear, record the ambiguity and retain `figure_only` until reviewed.

## Reuse and digitize

Look up the exact DOI and sample in prior extraction logs, audits, fit JSON, and linked point CSV or JSON. Check where the point array starts and ends. Td fit windows can be usable when the initial mass or final plateau is outside the archived range. Reuse calibrated points and fit windows. Fill missing readouts from original numerical data, an explicitly labelled value in the same figure, or only the missing segment when digitization is in scope. For a new digitization retain the initial mass, pre-step region, descent, and stable residue. Chart-Agent can digitize a clear calibrated image. The wrapper appends the [project prompt](tga-chart-prompt.txt).

```bash
python3 <skill-dir>/scripts/digitize_tga.py panel.png \
  --chart-agent external/Chart-Agent --curve "Ce-BDC-1 (blue, Fig. 1b)" \
  --output curve.json
```

Use a Python environment with Chart-Agent's dependencies and configured `PIPELINE_SERVER` and provider settings. Its original and redrawn figures remain in the run folder beside the output. Compare the returned points and redraw with the PDF, including the original axis ranges and legend. Inspect the region around the last framework-loss step closely. The plotting tool confirms geometry. Scale, curve identity, and obscured portions require independent review.

## Compute and review Td

For the onset definition supplied for this project, fit a line to the local baseline **before** the framework-loss step and a line to the **leading descending flank** of that same step. Use the temperature coordinate at their intersection. Choose the two fit windows from the reviewed curve in original axis units. Fit windows describe a local linear region and require at least three points each. Check that both fits and their extrapolated intersection agree with the visible trace. Refit plausible neighboring windows when there is a broad transition and record the sensitivity before reporting a value. If the historical worksheet used different tangent windows, keep that distinction in the comparison.

```bash
python3 <skill-dir>/scripts/tga_onset.py curve.json \
  --baseline 235 275 --drop 315 345 --temperature-unit C \
  --y-quantity remaining_mass --plot review.png
```

The numbers in this command illustrate the interface. Choose the windows for the actual curve. The optional PNG uses matplotlib. The fitter also accepts a CSV with two columns (x and y, with an optional header) or a JSON array of x/y point objects. It reports the window bounds, slopes, point counts, fit residuals, and Td in °C. The first visible decline and a DTG peak are different readouts.

## Review Td against 70% of the initial mass

Evaluate the observed mass trace at the fitted Td by interpolating between its adjacent calibrated points. Use the fitted temperature in the original x-axis units. Divide the remaining mass by the verified starting mass and multiply by 100. For cumulative mass loss, recover remaining mass in the same units and starting baseline first. For residue-normalized or absolute mass axes, recover the true starting mass from the figure or data. An archive can start after desolvation, so confirm the initial mass independently of the first stored coordinate. Record the raw ordinate, initial mass reference and its source, normalized percentage, and review status. An author-reported Td without a matching usable curve leaves the mass check unresolved.

- **Below 70%** requires original-figure review. Confirm the sample, TG channel, units, normalization, and assigned loss step. Correct a misplaced fit or wrong curve. Retain a low-mass Td only with explicit evidence for the target framework-collapse onset. Exclude an unsupported result from the valid export and preserve the reason.
- **At least 70%** passes the mass threshold. Verify the sample and loss step as usual.
- **Unknown starting mass or missing bracketing points** calls for an unresolved mass status with the missing requirement. The result remains unverified under this check.

## Calculate DC from the same curve

Use temperatures and readouts for the specific sample and TGA run. Read `y1` on the curve at the pre-collapse boundary after the relevant guest losses. Use a documented boundary or a justified shoulder from the source. Record the selected temperature and reason. `y1` may be at a different temperature from the tangent-intersection Td. Read `y2` on the post-decomposition stable plateau. Use a reviewed plateau window with its median and spread, or an explicit mass value from the same panel or experiment. Save both ordinate values in the same units and normalization. Verify the identity of the final residue and the applicable atmosphere and mass model. A drifting tail, overlapping loss, reused residual baseline from another sample, or a displaced mass axis needs review.

For a verified framework-to-residue model, use the masses of the ideal pre-collapse formula unit and its stoichiometric residue, in the same units. Air-run UiO-66(Ce) with CeO₂ supports `Ce₆O₆(BDC)₆ → 6 CeO₂` and an ideal ratio of about 1.86. Use `Zr₆O₆(BDC)₆ → 6 ZrO₂` for a compatible UiO-66(Zr) run with supported ZrO₂ residue. Confirm the specific phase, formula, and residue for other Ce-BDC, substituted, mixed-metal, composite, or inert-atmosphere samples.

- Theoretical loss relative to residue is `ΔW_theo = M_ideal_framework / M_ideal_residue − 1`.
- Measured loss relative to residue is `ΔW_measured = y1 / y2 − 1`.
- Curve-derived defect content is `DC (%) = 100 × (ΔW_theo − ΔW_measured) / ΔW_theo`.

Use the local calculator with reviewed readouts. The example uses positive remaining mass normalized to an initial value of 100 and approximate Ce model molar masses in g/mol.

```bash
python3 <skill-dir>/scripts/tga_mass_metrics.py curve.json \
  --td-axis 316 --y-quantity remaining_mass --initial-mass 100 \
  --pre-step-temperature 285 --plateau 420 460 --ideal-masses 1921.38 1032.68
```

Supply `--residue-mass` instead of the plateau window if the source explicitly gives a compatible residual readout. If the source explicitly gives the pre-step remaining mass, add `--pre-step-mass` alongside its temperature. Both overrides use remaining mass in the same units as the converted trace. The script calculates from the selected inputs and flags mass threshold, missing readouts, and values outside 0–100% DC. Review plateau flatness, sample identity, the mass model, and any result outside the physical range before exporting. Preserve the reason where DC is missing, off-scope, invalid, or conditional. Mark records still awaiting processing separately from reviewed gaps. Keep curve-derived DC distinguishable from an author's defect value or a legacy missing-linker percentage.

## Export and audit

For a digitized Td, set the sample's `fields.td` to the following form. Use an actual curve file and record `reviewed_by` after the panel, series and fit have been independently checked.

```json
{
  "status": "curve_onset",
  "curve": {
    "path": "curve.json",
    "baseline": [235, 275],
    "drop": [315, 345],
    "temperature_unit": "C",
    "y_quantity": "remaining_mass"
  },
  "evidence": [
    {"source": "pdf", "page": 3, "locator": "Fig. 1b, blue Ce-BDC-1 curve", "reviewed_by": "reviewer-id"}
  ]
}
```

The curve path resolves relative to the extraction JSON. If using the fixed-field tools, the normalizer computes `td_c` and retains the fit after the PDF review is recorded. The [fixed-field contract](extraction-prompt.md#json-contract) defines the reusable thermal fields. Use the curve review and audits below to decide which results enter the paired CSV.

Use existing archive field names where available. For a new run, save these review artifacts:

| File | Minimum contents |
| --- | --- |
| `paper_status.csv` | One row per screened paper, including `paper_id`, DOI when known, sources reviewed, lead type and locator, decision, and reason or next evidence needed. |
| `sample_audit.jsonl` | One record per candidate measurement, with `record_id`, paper and sample IDs, sample name, scope, source page/panel and legend, measurement conditions, point file and calibration, reused or newly digitized status, fit windows and results, observed remaining mass at Td and 70% decision, DC endpoint and model evidence, separate Td/DC statuses, pair status, and gaps or review notes. Link the original panel, calibration, and fit overlay when available. Preserve author-reported values with their definitions alongside the curve review. |
| `td_dc_pairs.csv` | One row per distinct verified curve with both results. Include `record_id`, paper/sample IDs, panel and trace, `td_c`, remaining mass at Td, `dc_pct`, and links or identifiers for the source and fit evidence. |

Use a common measurement ID or link to the primary record for alternate digitizations of the same panel and trace. Preserve alternate fits in the audit. Retain separate records for repeated measurements under different conditions. Keep Td-only, author-only, pending and excluded results traceable in the audit. If the user asks for standalone Td, export the verified subset of that audit. Reconcile paper, verified curve, and paired curve totals at the end.
