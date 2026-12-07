# Documentary review and earlier temporal transfer

This module extends the R51-EP3 evidence in two bounded ways:

1. A reproducible **NASA schedule document-review card** tied to a verified six-month project-level reporting rule.
2. A **retrospective EIA temporal-transfer case** for the December 2022 cohort with planned operation in January–June 2023, read in June, July and September 2023.

The NASA case translates existing evidence into review actions. The EIA case adds previously untested cohort/readout combinations within the same source. Neither establishes institutional adoption, legal compliance, independent sampling or physical outcomes.

## Reproduce

Python 3.9 or later, standard library only. No network or third-party packages are required for the default replay.

```sh
python code/build_institutional_case.py
python code/run_temporal_transfer.py
```

The first command reads `inputs/gao_2026_source_fields.csv`, generates 18 review cards and a named document-request queue, and checks 54 labels against the admitted parent case. The second replays the included, losslessly encoded fields extracted from four EIA workbooks and generates all cohort results.

To independently repeat the workbook extraction, obtain the four exact files listed in `protocol/temporal_transfer_protocol.json`, place them in one directory, and run:

```sh
python code/run_temporal_transfer.py --raw-dir /path/to/exact/workbooks
```

The command verifies each original SHA-256 hash and ZIP CRC before parsing. It will refuse different bytes, including a subsequently revised archive file. The raw workbooks are not required for the default source-field replay; exact official URLs, byte counts, retrieval metadata, hashes and schema audits are included.

## NASA card

The source is GAO-26-108556 (23 July 2026), Tables 7–9 and 11. All five relevant physical pages were inspected as 150 dpi images. The source packet contains 18 comparable projects; Commercial Crew Boeing and SpaceX are excluded because GAO reports no equivalent baseline for them.

The event is a current committed milestone at least six calendar months later than a specified original or approved comparison date. Source qualifications take precedence over bare numeric dates. Cancellation, pause/stop-work actions, or an ongoing schedule review produce a documentary hold. Roman's committed May 2027 launch-readiness date is kept separate from its August 2026 launch target. Cost-only qualifications do not invalidate an otherwise supported schedule comparison.

| Treatment | Review flags | Below the specified comparison | Documentary holds |
|---|---:|---:|---:|
| Original dates, numeric only | 5 | 13 | 0 |
| Approved comparison anchors, numeric only | 4 | 14 | 0 |
| Source qualifications retained, either anchor | 4 | 8 | 6 |

The four review flags are LBFD, NISAR, Orion and Roman. SEP changes from a numeric positive to a hold. EPFD, Gateway, HLS, ML2 and SLS Block 1B change from numeric negatives to holds. The six holds account for $17,975.3 million (41.49%) of original life-cycle cost and $11,842.4 million (41.22%) of original development cost. These are fixed record weights, not estimated losses or verified event costs.

The official institutional connection is [51 U.S.C. §30104(d)(1)(B)](https://uscode.house.gov/us/usc/t51/s30104/): a designated official's reasonable cause to expect a milestone delay of six months or more relative to the applicable Baseline Report. The card is a document-review aid. It does **not** establish that a GAO original date or Table 9 replacement is the governing legal baseline, that a delay is newly notifiable, or that NASA failed to notify. Every card identifies the baseline and milestone documents needed before a statutory interpretation. No 50% portfolio threshold is attributed to NASA or the statute.

The development-cost branch remains on hold because the packet does not establish comparable current development-cost baselines. Replacement life-cycle costs must not be substituted for them.

## EIA temporal transfer

The protocol was frozen at 2026-12-07 09:58:15 UTC, after acquiring file bytes but before opening the new workbook rows. The choice is retrospective; it is not prospective preregistration. The frozen rules and complete lineage qualification are in `protocol/temporal_transfer_protocol.json` and `references/temporal_lineage.json`.

The cohort contains **471 generators and 28,555 MW**. The classifier and fixed-weight arithmetic are unchanged from the admitted primary workflow. Exact generator identifiers must match, technology must be present and consistent, and operation must be dated within the original window for a positive classification. Missing/ambiguous matches or invalid dates remain unresolved. The four standard workbook tabs are used; Puerto Rico-specific tabs are excluded consistently with the parent parser.

| Reading | Positive | Negative | Unresolved | Count bounds (%) | Baseline-MW bounds (%) |
|---|---:|---:|---:|---|---|
| June 2023 | 182 | 266 | 23 | [38.64, 43.52] | [53.17, 55.22] |
| July 2023 | 183 | 270 | 18 | [38.85, 42.68] | [53.18, 55.15] |
| September 2023 | 183 | 270 | 18 | [38.85, 42.68] | [53.18, 55.15] |

Across all three readings, the common threshold interval for count-below/capacity-at-or-above decisions is **(43.524416136%, 53.168271756%]**. The left endpoint is excluded and the right endpoint included. This is the intersection of the three threshold intervals, not a claim that their complete intervals coincide. The existing illustrative 50% threshold lies inside it.

The shared-label capacity-minus-count bounds are [10.501775357, 15.718191251] percentage points in June and [11.280641783, 15.516733268] in July and September. Exact rational endpoints and constructive endpoint checks are retained in the outputs. Five unresolved records become negative and one negative becomes positive between June and July. Labels are unchanged between July and September.

The original panel's 44,862-row ledger and 22-workbook replay manifest contain no 2023 monthly readout. Forecasting descriptions use that same panel. However, December 2022 had already been used in annual comparisons, and **136 of the 471 generator identifiers (28.87%) overlap** with the original 2,343-generator panel. The case remains separate from the original 26 cohorts and 54 paths. No retraining, pooling, favorable-threshold search or post-result subgroup analysis is performed. It does not test an unobserved second-month reading, first-publication timing, source independence or actual delivery.

## Files and data conventions

- `inputs/gao_2026_source_fields.csv`: 18 attributed project rows with original and approved dates, weights, qualifications and source pages.
- `inputs/gao_parent_h6_labels.csv`: 54 admitted reference labels used only for parity verification.
- `inputs/temporal_source_fields.json.gz`: lossless gzip-compressed parser fields from all four standard tabs of each workbook, with sheet headers, row numbers and original hashes. This is an extracted field representation, not the raw XLSX container. Gzip uses mtime=0; compressed and uncompressed SHA-256 hashes are retained in the manifest and `references/source_fields_storage.json`. The standard-library reader decompresses it automatically.
- `inputs/reference_panel_keys.csv`: the 2,343 distinct public generator keys used only to disclose overlap.
- `protocol/`: two frozen scope specifications.
- `code/source_parser.py`: unchanged extraction/classification functions, with focal-only CLI and private artifact identifiers removed.
- `outputs/institutional_review_cards.json`: complete project cards suitable for a local HTML interface; the CSV offers the same row-level facts.
- `outputs/institutional_document_requests.csv`: named requests and their documentary purpose. “Not included” describes this case packet, not agency nonexistence.
- `outputs/temporal_ledger.csv`: all 1,413 classifications, original weights, source rows, reasons and matching details.
- `outputs/temporal_bounds.csv`, `temporal_joint_contrasts.csv`, `temporal_transitions.csv`: six marginal cards, three sharp metric contrasts and three complete 3×3 transition tables.
- `references/`: source register, parser provenance and bounded lineage evidence.

Exact quantities use rational strings such as `75911/5`. Decimal percentages are display fields; computations use `fractions.Fraction`. EIA machine labels are `P` (positive), `N` (negative), and `U` (unresolved); their counts correspond to manuscript notation P, Q and M. NASA labels are P, Q and U, following the admitted parent coding. The cohort size N is not a negative-state count in manuscript notation.

## Source attribution and rights

Source: US Government Accountability Office, GAO-26-108556 (23 July 2026), Tables 7–9 and 11; GAO analysis of NASA data. Source: US Energy Information Administration, Preliminary Monthly Electric Generator Inventory, December 2022 and June, July and September 2023 vintages, retrieved 7 December 2026.

EIA permits use and distribution of its government information products with source/date acknowledgment. GAO identifies its report as a US government work, while noting possible separate rights in contributed material. This module includes attributed data fields and no agency logos or source photographs. Project code is provided for inspection and computational reproduction; this package does not assign a software license. See the primary rights and source links in `references/source_register.md`.

Validation comprises executable consistency checks and AI-assisted source inspection. It is not an independent human audit or operational deployment evaluation.
