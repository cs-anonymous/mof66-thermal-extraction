# Mode 2 · Original workbook parameters to CSV

Extract these seven inputs from the preparation of each requested sample. Record the paper's actual recipe and sample assignment using the [fixed-field extraction contract](extraction-prompt.md). Put `not_reported` in the contract's required `td` and `dc` fields when extracting the recipe alone. Existing, verified thermal outcomes can be joined separately using the sample and curve mapping. Keep a one-row-per-sample CSV even when a sample has several TGA runs.

| Recipe parameter | CSV column | Unit |
| --- | --- | --- |
| Ceric ammonium nitrate (CAN) | `can_amount_mg` | mg |
| Terephthalic acid (H2BDC) | `h2bdc_amount_mg` | mg |
| Formic acid (HCOOH) | `hcooh_volume_ml` | mL |
| Separately added water | `water_volume_ml` | mL |
| DMF | `dmf_volume_ml` | mL |
| Reaction temperature | `reaction_temperature_c` | °C |
| Reaction time | `reaction_time_min` | min |

- Identify the exact chemical species. A different cerium salt provides no CAN amount, and a terephthalate salt or a functionalized linker provides no H2BDC amount. Keep these samples in scope. Keep reaction solvent separate from workup solvent and separate water from aqueous stock volume and hydrate water.
- Match the temperature and time to the framework-forming step. If there is no defensible single setting, keep the original sequence or range in the audit and leave the affected cell blank. For a volume field with only a mass, molar amount, or ratio, retain the number and unit in the audit when a supported volume cannot be derived. Record evidence and the conversion basis wherever derived values are used.
- Export a blank for unknown or ambiguous values. Use zero only for a documented zero amount or explicit non-use supported by the recipe. Record the distinction and any source gaps in the companion audit. Use the full synthesis mode when additional ingredients, forms, settings, or stages are needed in the output.

```bash
python3 <skill-dir>/scripts/validate_extraction.py extracted/*.json
python3 <skill-dir>/scripts/normalize_extraction.py extracted/*.json \
  --csv workbook_parameters.csv --audit workbook_parameters_audit.json
```

The CSV uses the current workbook-compatible header, including `sample_id`, the seven inputs, `td_c`, `dc_percent`, `doi`, `provenance_status`, and `source_group`. Thermal target columns remain blank for recipe-only inputs. To carry over sample IDs, pass `--sample-map` with a verified `doi,sample_name,sample_id` mapping. For a batch that includes unresolved DOI records, the mapping can instead use `paper_id,sample_name,sample_id` with canonical DOIs for known papers and the local `paper_id` for the others. For a local paper the CSV leaves DOI blank and uses `source_unverified` for provenance.

By default, explicit room temperature is converted to 30 °C for workbook compatibility. Use `--room-temperature-c` to set a different documented assumption, or `--keep-room-temperature` to preserve the raw value in the audit and leave the CSV cell blank. Use `--dmf-density-g-ml` only with a documented density and conditions appropriate for the reported DMF. Use the mode 3 JSON to retain raw formulations without projecting them into a workbook column.
