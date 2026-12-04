---
name: mof66-thermal-extraction
description: Extract MOF literature data in three selectable modes for UiO-66, Ce-BDC, or a specified material scope. Screen Td evidence and extract auditable TGA-derived Td and DC, export original thermal-workbook recipe fields including CAN and H2BDC to CSV, or extract full synthesis recipes and quantities to JSON.
---

# MOF Thermal Literature Extraction

## Select an extraction mode

Accept the number or name in the request, such as “方式 3”, “mode 2”, or `full-synthesis-json`. Run every explicitly requested mode. When omitted, infer the mode from the requested deliverable and use mode 1 for an otherwise unspecified MOF thermal extraction.

| Mode | Work and deliverables |
| --- | --- |
| **1 `td-dc`** | Screen papers for Td leads, then identify, review, and fit target TGA curves. Deliver `paper_status.csv`, `sample_audit.jsonl`, and `td_dc_pairs.csv` with evidence and reasons for unresolved results. Follow the [TGA workflow](references/tga-workflow.md). |
| **2 `workbook-csv`** | Extract CAN, H2BDC, formic acid, water, DMF, reaction temperature, and reaction time in the original workbook's CSV columns and units. Deliver `workbook_parameters.csv` with a normalization and evidence audit. Follow the [workbook workflow](references/workbook-parameters.md). |
| **3 `full-synthesis-json`** | Extract the full reported synthesis, including the workbook parameters, other ingredients, quantities, reaction and post-treatment stages, and sample provenance. Deliver `full_synthesis.json` using the [full synthesis contract](references/full-synthesis.md). |

## Match sources, samples, and recipes

Use the requested paper set and material scope, with UiO-66 and Ce-BDC as the default material scope. Inventory main text, supporting information, and available archives. Use canonical DOI or a stable source ID when DOI is unresolved. Preserve authors' sample labels. When starting with a TGA list, match DOI or source ID, sample label, and where needed the figure/legend or archived `record_id` to the exact recipe and measured state. A base recipe can yield several differently treated samples. A measured sample can have several TGA runs. Preserve those relationships and use the same verified sample IDs when combining modes.

Modes 2 and 3 can start from papers or from an existing list of samples. Include supported recipes regardless of the metal source. For an explicitly requested Td–CAN paired deliverable, require a verified numeric Td and a positive quantifiable CAN dose for the same preparation.

Example invocation: `$mof66-thermal-extraction 用方式 2 和 3，抽取归档 TGA 样品的合成参数。`
