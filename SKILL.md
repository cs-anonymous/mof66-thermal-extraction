---
name: mof66-thermal-extraction
description: Extract sample-level Ce-UiO-66 synthesis conditions and thermal stability evidence from full-text TXT, Markdown, PDFs, and supporting information. Use for CAN, H2BDC, solvent volumes, reaction conditions, Td, or defect content DC, especially when generating or auditing a MOF66 thermal stability CSV.
---

# Ce-UiO-66 Literature Extraction

1. Identify the paper DOI from its first page or authoritative metadata. Deduplicate by DOI, inventory the full text and supplements, and keep any DOI-free legacy rows outside the paper audit until you can identify their source.
2. Use complete TXT or structure-preserving Markdown for the initial read when available. For PDF-only papers, create a page-aware text copy and read the document in order. Open the PDF or supplement at the relevant pages when table rows are flattened, text is ambiguous, or plots and sample legends carry the values. Check that PDF and text belong to the same DOI.
3. Use [the extraction prompt and JSON contract](references/extraction-prompt.md). First establish a numeric project-compatible Td for the sample, using TGA when needed. If Td remains unresolved, record the source and blocker in the audit and defer CAN follow-up. Once Td is verified, verify that CAN dose is positive and quantifiable for the same sample. After confirming both, fill optional inputs in this order: reaction time, water volume, reaction temperature, DMF volume, H2BDC mass and formic acid volume. Include DC when the paper supports a compatible defect-content definition.
4. For a corpus, assign independent DOI groups to workers when parallel execution is available. Keep legacy values out of extraction prompts during audits and exclude the test DOI from real examples. For Td shown in a plot, follow [TGA curve extraction and onset fitting](references/tga-workflow.md). Run the validator and independently review sample identity, evidence, and fit windows. A reviewer must establish that the evidence supports the value for the named sample.
5. Convert validated records. Export the compatible CSV and retain the companion JSON with source citations, raw values, and conversion decisions. Supply a verified `doi,sample_name,sample_id` CSV when existing IDs must be carried forward. Compare legacy values after extraction. Report source gaps, excluded records, assumptions, and unresolved Td/DC definitions.

```bash
python3 <skill-dir>/scripts/validate_extraction.py extracted/*.json
python3 <skill-dir>/scripts/normalize_extraction.py extracted/*.json \
  --csv extracted.csv --audit extracted-audit.json
```

The MOF66 export maps explicit room temperature to 30 °C and records the assumption. Use `--room-temperature-c` to change it or `--keep-room-temperature` to leave the numeric field blank. For DMF measured by mass or moles, pass `--dmf-density-g-ml` only after choosing and documenting a density and its conditions. Reported mass takes priority over an inconsistent molar amount. A stock solution's volume stays separate from a separately reported volume of water.

Record the publication's thermal measurement definition where available. For this dataset, the project Td is the tangent-intersection onset of the final framework-collapse mass-loss step. Keep other thermal definitions identifiable in the audit. DC needs its own definition or formula.
