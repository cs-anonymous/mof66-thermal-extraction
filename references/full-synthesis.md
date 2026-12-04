# Mode 3 · Full synthesis to JSON

For each requested sample, follow its preparation from named starting materials through final workup and any sample-specific treatment. Read the matched procedure, sample codes, tables, and supporting information. Resolve explicitly cited recipes when the source is available and record which steps were inherited and which were modified. Record commercial origin, missing sources, and unresolved sample-to-recipe assignments in the output. Follow exact sample labels even when different recipes share a framework name.

Capture every reported synthesis parameter and its stated quantity, including the seven workbook parameters when applicable. Include all metal precursors, linkers, solvents, modulators, additives, templates, bases, acids and gases. Identify the reported species, salt, hydrate, solution, or mixture and its role. Record the steps in order, including preparation or pretreatment of precursors, additions, reaction stages, washing, exchange, drying, activation, and structural post-synthesis changes. Record stated method, sequence, temperature, time, pressure, pH, vessel capacity, atmosphere, stirring, microwave, flow, milling, yield, and any other preparation-specific conditions under meaningful parameter names. Keep characterization conditions separate from preparation.

Preserve amounts, equivalent ratios including their reference species, ranges, concentrations, purities, stock amounts, and units as reported. Keep stock solvent and water of hydration identifiable. Give separately reported quantities separate entries. When the paper names an input without stating the amount, keep the input and an empty `quantities` array. Keep qualitative conditions such as “room temperature” or “overnight” in `reported`. Include a numeric `value` and `unit` when a scalar was stated, and optional `normalized` with `value`, `unit`, and `basis` for supported conversions. A reported range, ratio, or ambiguous value can remain in `reported` with its original context and no scalar. Preserve conflicting values and their sources in the recipe's notes.

## Output contract

Write one UTF-8 JSON object with a `papers` array. Each paper has `paper_id`, `doi` (null if unresolved), `sources`, `samples`, and `recipes`. All IDs are stable within the dataset. Use the source map and evidence locations in the [fixed-field contract](extraction-prompt.md#json-contract). Include short exact quotes for textual evidence and page plus locator for figures or tables. Link a cited external procedure in the source map when it was inspected.

- Each sample has `sample_id`, `sample_name`, `material` with known framework, metals and linkers, `origin` (e.g. `synthesized`, `commercial`, `unresolved`), measured `state`, `recipe_ids` in preparation order, and `evidence`. Optional `thermal_record_ids` links existing TGA measurements. A shared base recipe and a sample-specific modification can have separate IDs.
- Each recipe has `recipe_id`, `status` (`reported`, `partial`, or `unresolved`), `method`, ordered `steps`, and `evidence`. Add `notes` for gaps or conflicts. Where a recipe is missing, an empty `recipe_ids` array with a sample note records the gap.
- Each step has `stage`, `operation`, `inputs`, `conditions`, and `evidence`. Put product quantities such as yield in `conditions` with a descriptive parameter name. Each input has `name`, `role`, `quantities`, and `evidence`. Add `formula`, `form`, and `stock_solvent` when supported. The `conditions` and `quantities` arrays use entries with `parameter`, `reported`, and `evidence`, plus optional numeric fields described above. Parameter names and stages are open to the published procedure.

Illustration of a single step with a stock solution and a qualitative reaction condition. The source and quote illustrate the format.

```json
{
  "stage": "reaction",
  "operation": "add stock and stir",
  "inputs": [{
    "name": "ceric ammonium nitrate",
    "formula": "(NH4)2Ce(NO3)6",
    "role": "metal precursor",
    "form": "stock solution",
    "stock_solvent": "water",
    "quantities": [
      {"parameter": "stock volume", "reported": "2.0 mL", "value": 2.0, "unit": "mL",
       "evidence": [{"source": "main", "line": 12, "quote": "2.0 mL of aqueous 0.50 M CAN"}]},
      {"parameter": "stock concentration", "reported": "0.50 M", "value": 0.50, "unit": "M",
       "evidence": [{"source": "main", "line": 12, "quote": "2.0 mL of aqueous 0.50 M CAN"}]}
    ],
    "evidence": [{"source": "main", "line": 12, "quote": "2.0 mL of aqueous 0.50 M CAN"}]
  }],
  "conditions": [{
    "parameter": "reaction temperature", "reported": "room temperature",
    "evidence": [{"source": "main", "line": 13, "quote": "stirred at room temperature"}]
  }],
  "evidence": [{"source": "main", "line": 12, "quote": "2.0 mL of aqueous 0.50 M CAN"}]
}
```

Check JSON syntax with `python3 -m json.tool full_synthesis.json > /dev/null`. Check that sample references resolve to recipe IDs, evidence references resolve to sources, all quantities retain their evidence, and requested samples with incomplete evidence remain represented. Use the fixed-field validator only for its own workbook contract.
