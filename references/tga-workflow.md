# TGA curve extraction and onset fitting

## Pick the curve

Use TXT or Markdown to locate the sample, heating conditions, and TGA references. Open the matching PDF or supporting information. Render a crop of the panel with the complete axes, ticks, scale factors, and legend. Use the trace for the exact sample and experimental conditions. Record the PDF page, panel, legend label, and, when reported, atmosphere and heating rate. Check whether the y-axis is remaining mass or cumulative mass loss. Some papers use an inorganic residue as the mass reference and show values above 100.

Read the paper's assignment of the mass-loss stages. The intended stage is the final major mass loss associated with framework collapse. Earlier solvent release and small-group loss may have separate drops. A later instrumental drift or minor tail does not establish a new framework-loss stage. If two processes overlap or the material or curve identity is unclear, record the ambiguity and retain `figure_only` until reviewed.

## Digitize

Use the original numerical data when available. For a figure with a recoverable vector trace or a clear calibrated image, the resulting point CSV or JSON can go directly to the fitter. Chart-Agent is the optional image digitizer. The wrapper uses its existing curve-reflection runner and appends [the project prompt](tga-chart-prompt.txt).

```bash
python3 <skill-dir>/scripts/digitize_tga.py panel.png \\
  --chart-agent external/Chart-Agent --curve "Ce-BDC-1 (blue, Fig. 1b)" \\
  --output curve.json
```

Use a Python environment with Chart-Agent's dependencies and configured `PIPELINE_SERVER` and provider settings. Its original and redrawn figures remain in the run folder beside the output. Compare the returned points and redraw with the PDF, including the original axis ranges and legend. Inspect the region around the last framework-loss step closely. The plotting tool confirms geometry. Scale, curve identity, and obscured portions require independent review.

## Compute and review Td

For the onset definition supplied for this project, fit a line to the local baseline **before** the framework-loss step and a line to the **leading descending flank** of that same step. Use the temperature coordinate at their intersection. Choose the two fit windows from the reviewed curve in original axis units. Fit windows describe a local linear region and require at least three points each. Check that both fits and their extrapolated intersection agree with the visible trace. Refit plausible neighboring windows when there is a broad transition and record the sensitivity before reporting a value. If the historical worksheet used different tangent windows, keep that distinction in the comparison.

```bash
python3 <skill-dir>/scripts/tga_onset.py curve.json \\
  --baseline 235 275 --drop 315 345 --temperature-unit C \\
  --y-quantity remaining_mass --plot review.png
```

The numbers in this command illustrate the interface. Choose the windows for the actual curve. The optional PNG uses matplotlib. The fitter also accepts a CSV with two columns (x and y, with an optional header) or a JSON array of x/y point objects. It reports the window bounds, slopes, point counts, fit residuals, and Td in °C. The first visible decline and a DTG peak are different readouts.

## Export with the synthesis record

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

The curve path resolves relative to the extraction JSON. Normalization computes `td_c` and retains the fit in the audit JSON after the PDF review is recorded. Keep other definitions or approximate values in a note when comparing with this project definition. A curve digitization and a Td calculation alone provide insufficient information to establish DC.
