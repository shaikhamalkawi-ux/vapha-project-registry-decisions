# R51-SR1 technical committee report: practical magnitude and transport sensitivity

**Assessment:** the admitted data establish a real, reproducible certificate-loss phenomenon, but its practical reach is narrow on the threshold scale and sensitive to portfolio composition and reporting period. The evidence does not support a stable decision-error rate, universal technology effect, optimal update schedule, or economic-loss claim. This candidate strengthening preserves R51-EP3 and reports the negative and zero findings alongside the positive cases.

## 1. Scope and reproducibility

The analysis uses 26 fixed EIA cohorts, 14,954 cohort-generator instances and both count and frozen baseline-MW metrics. Original readouts 0, 1 and 3 contribute 44,862 label rows; the withheld intermediate readout contributes 14,954 more. The four-readout total is 59,816 label rows. A cohort-metric combination is one path: 52 paths from 26 cohorts, not 52 independent samples. The same generator keys recur across horizons and dates.

The retrospective protocol was locked at 09:52:09 UTC on 7 December 2026, before the new derived calculations but after the published 11/52 and 0.03399 pp findings were known. It is a pre-computation plan, not a prospective preregistration. The original protocol SHA256 is `90ce0ca8948f405c404578ca6eebf84b4375f2094b21321ffa8a2fd721f49fc2`. The publication copy changes file locations only and retains that hash and the freeze time.

A separate exact-arithmetic implementation reconstructed all four bounds from admitted labels and baseline weights. It reconciled 156 original cards, all 52 intermediate interval pairs, the archived domain lengths, the 50% classifications, and all cohort transition counts. An independently supplied compact implementation also reproduced the formal endpoint-model geometry and coverage. All scientific arithmetic uses rational numbers; decimals are only displays. This validates arithmetic and reproducibility from admitted labels; it does not re-extract raw workbooks, verify first-publication times, or independently validate physical operation.

A fresh directory containing only the public module passed its complete run. All seven compressed input hashes matched; 19 regenerated CSVs and the exposure JSON were byte-identical to the preserved results. The public module is self-contained, uses the Python standard library, requires no network, and includes no clinical data or private cloud locators. See `provenance/fresh_directory_qa.json` and `provenance/arithmetic_qa.json`.

## 2. Meaning of the estimand

The primary reference (`all3`) is a threshold certified on the same side at every original readout, lags 0, 1 and 3. Loss means that lag 2 is unresolved at that threshold. An opposite-side certificate is counted separately. A positive certificate includes equality at the lower bound; a negative certificate requires the threshold to exceed the upper bound. All reported components therefore use `(lower, upper]`, with threshold zero checked separately.

Domain width is a length on the 0–100% threshold axis, in percentage points. The number of paths with any positive width, the width itself, and an actual decision at a user-selected threshold answer different questions. There is no estimated distribution of user thresholds. No domain percentage can be read as a probability of decision error.

## 3. Absolute and conditional magnitude

| Reference / metric | Paths | Affected | Mean over all paths (pp) | Mean among affected (pp) | Affected median (pp) | Maximum (pp) |
|---|---:|---:|---:|---:|---:|---:|
| Three original readouts, count | 26 | 4 | 0.029090 | 0.189085 | 0.192139 | 0.255102 |
| Three original readouts, MW | 26 | 7 | 0.038891 | 0.144452 | 0.142631 | 0.271621 |
| Three original readouts, equal-path combined | 52 | 11 | 0.033990 | 0.160682 | 0.148311 | 0.271621 |
| Endpoint pair, count | 26 | 7 | 0.051284 | 0.190483 | 0.184843 | 0.255102 |
| Endpoint pair, MW | 26 | 9 | 0.070384 | 0.203332 | 0.148311 | 0.524045 |
| Endpoint pair, equal-path combined | 52 | 16 | 0.060834 | 0.197711 | 0.172674 | 0.524045 |

The primary 11 affected paths belong to seven cohorts. The affected-only mean of 0.160682 pp is exactly the all-path mean of 0.033990 pp multiplied by 52/11; it is a conditional description of the same small domains, not additional effect evidence. The affected-only interquartile range is 0.112801–0.192399 pp, and the range is 0.079768–0.271621 pp. Quantiles are descriptive type-7 interpolations. The largest single path contributes 15.37% and the largest three contribute 41.79% of summed lost-domain length.

Across the original paths, the mean common-certificate domain is 97.243582 pp. Pooled lost-domain length is 0.034954% of pooled common-domain length. The latter is a ratio of geometric lengths, not a frequency of mistakes. The 12 lost components are disjoint here, so their union and summed widths are both 1.767505 pp; they remain distinct concepts.

### Complete primary lost-domain list

The table includes every component, including both components of the December-2024 H12 MW path. Parentheses exclude the lower endpoint; brackets include the upper endpoint. Exact fractions are retained in `threshold_intervals.csv`.

| Cohort | Metric | Prior certified side | Lost threshold interval (%) | Width (pp) | Distance infimum from 50% (pp) |
|---|---|---|---|---:|---:|
| 2023-12_H12 | MW | A | (58.366517, 58.453774] | 0.087257 | 8.366517 |
| 2024-12_H12 | MW | A | (63.646987, 63.745470] | 0.098483 | 13.646987 |
| 2024-12_H12 | MW | B | (65.192089, 65.266541] | 0.074451 | 15.192089 |
| 2025-06_H12 | count | B | (62.690058, 62.807018] | 0.116959 | 12.690058 |
| 2025-06_H12 | MW | B | (65.367567, 65.510198] | 0.142631 | 15.367567 |
| 2025-06_H6 | count | A | (55.517241, 55.689655] | 0.172414 | 5.517241 |
| 2025-06_H6 | MW | A | (57.232363, 57.312131] | 0.079768 | 7.232363 |
| 2025-09_H3 | count | A | (48.979592, 49.234694] | 0.255102 | 0.765306 |
| 2025-09_H3 | MW | A | (50.046333, 50.154977] | 0.108644 | 0.046333 |
| 2025-12_H6 | MW | B | (56.068142, 56.216452] | 0.148311 | 6.068142 |
| 2026-03_H3 | count | B | (44.915254, 45.127119] | 0.211864 | 4.872881 |
| 2026-03_H3 | MW | B | (51.681544, 51.953165] | 0.271621 | 1.681544 |

All 48 original common certificates at the illustrative 50% target remain certified: no loss and no opposite-side change. The closest lost component starts only 0.046333 pp above 50%, but proximity is not a loss at that target. On the predeclared mechanical grid 0%, 5%, …, 100%, loss occurs only at 45%, on one path. The prior 51.8% illustration also hits one lost interval; the prior 56% illustration does not under the three-readout reference. The grid is not a distribution of policy thresholds and cannot replace the exact domain calculation. No externally established electricity-policy rule at 50% was admitted.

The denominator-scaled width is one generator-count unit on each of the four affected count paths. The seven affected MW paths have equivalents 55.0, 110.1, 103.0, 33.7, 34.0, 73.0 and 103.0 baseline-MW units. These values are changes in the certification-margin scale. They do not identify failed generators, lost generating capacity, energy shortfalls, or money. Summing them would also mix repeated cohorts and horizons.

The separately replayed endpoint model misses 50.4319% of observed primary lost-domain length. Its absolute missed width is only 0.017142 pp averaged over all 52 paths, or 0.178277 pp over the five paths with positive missed width. Both the large relative share and small absolute width must accompany any coverage claim.

## 4. Temporal and horizon sensitivity

The protocol split uses the original final readout, before January 2026 versus January 2026 onward. It was not selected by maximizing the loss difference. The resulting comparison is descriptive and retrospective.

| Group | Cohorts | Paths | Affected | All-path mean (pp) | Affected-only mean (pp) |
|---|---:|---:|---:|---:|---:|
| Original H3 | 10 | 20 | 4 | 0.042362 | 0.211808 |
| Original H6 | 9 | 18 | 3 | 0.022250 | 0.133497 |
| Original H12 | 7 | 14 | 4 | 0.037127 | 0.129946 |
| Final readout before 2026 | 17 | 34 | 1 | 0.002566 | 0.087257 |
| Final readout from 2026 | 9 | 18 | 10 | 0.093347 | 0.168025 |
| Later, all earlier keys excluded | 9 | 18 | 5 | 0.076280 | 0.274608 |

The early and later blocks contain 1,621 and 1,577 unique generator keys and share 855 (54.22% of later keys). The later identity-purged subpopulation removes all earlier keys, leaving 2,288 of 5,508 later cohort-record instances and 722 distinct keys. All nine cohorts retain nonzero count and MW support, with 134–413 retained records per cohort. The retained repeated-instance MW total is 207,163.3 MW; this is not unique installed capacity. Five of its 18 paths still have loss, but the altered denominators and shared reporting months make this evidence of persistence in a changed subpopulation, not independent national validation. All 15 common certificates at 50% in this subpopulation remain certified.

The large early/later difference is a negative result for a stable-incidence interpretation. Among the ten intermediate months, only February 2025, February 2026, and August 2026 exhibit primary loss (respectively 1/6, 5/6, 5/6 paths). The other seven months have zero. Several cohorts share each monthly source, and the August-2026 loss involves repeated appearances of a single 103-MW battery key. These are not independent monthly failures.

All three horizon groups exhibit loss, but they share many units. H3/H6 share 1,870 keys, H3/H12 1,670 and H6/H12 1,814. The H3 and H6 groups contain 1,973 and 2,037 unique keys respectively; their 1,870 overlap already precludes an independent holdout interpretation. The complete group/complement summaries, all baseline-year strata and all monthly strata remain in the released tables; no positive-only subset is used.

## 5. Portfolio composition: positive and negative results

Every one of the 18 recorded baseline technology categories is included, including the missing-label category. Technology-specific portfolios retain all admitted records of that category within each cohort. Leave-one-technology-out portfolios remove that category and retain the other records with fixed weights and labels. Empty/zero denominators are explicitly recorded and excluded only from the corresponding undefined metric. These are different estimands, not causal technology interventions.

| Technology | Technology-only paths | Affected | Mean width (pp) | Without technology: affected / 52 | Without technology mean (pp) | Without technology: loss at 50% |
|---|---:|---:|---:|---:|---:|---:|
| (missing label) | 4 | 0 | 0.000000 | 11 | 0.033990 | 0 |
| All Other | 14 | 0 | 0.000000 | 11 | 0.034007 | 0 |
| Batteries | 52 | 15 | 0.239389 | 0 | 0.000000 | 0 |
| Conventional Hydroelectric | 50 | 0 | 0.000000 | 11 | 0.034252 | 0 |
| Geothermal | 4 | 0 | 0.000000 | 11 | 0.033998 | 0 |
| Landfill Gas | 40 | 0 | 0.000000 | 11 | 0.034002 | 0 |
| Natural Gas Fired Combined Cycle | 50 | 0 | 0.000000 | 11 | 0.034823 | 0 |
| Natural Gas Fired Combustion Turbine | 52 | 0 | 0.000000 | 11 | 0.035353 | 0 |
| Natural Gas Internal Combustion Engine | 52 | 0 | 0.000000 | 11 | 0.035116 | 0 |
| Natural Gas Steam Turbine | 34 | 0 | 0.000000 | 13 | 0.034307 | 0 |
| Nuclear | 12 | 0 | 0.000000 | 11 | 0.034021 | 0 |
| Offshore Wind Turbine | 40 | 0 | 0.000000 | 11 | 0.034435 | 0 |
| Onshore Wind Turbine | 52 | 0 | 0.000000 | 11 | 0.053006 | 0 |
| Other Natural Gas | 6 | 0 | 0.000000 | 11 | 0.033991 | 0 |
| Other Waste Biomass | 52 | 0 | 0.000000 | 13 | 0.043656 | 1 |
| Petroleum Liquids | 52 | 0 | 0.000000 | 11 | 0.034179 | 0 |
| Solar Photovoltaic | 52 | 4 | 0.017780 | 11 | 0.093858 | 0 |
| Wood/Wood Waste Biomass | 28 | 0 | 0.000000 | 11 | 0.033992 | 0 |

Removing batteries eliminates three-readout loss in all 52 paths. This is a substantial limitation on technology-general claims. Battery-only portfolios have 15/52 affected paths (seven count and eight MW); solar-only portfolios have 4/52 (two count and two MW); all other 16 recorded categories have zero. Solar-only loss can coexist with zero loss in the entire non-battery portfolio because certificate domains depend on aggregation and the other records' margins. The table does not justify saying that batteries alone causally generate every lost certificate.

The original null at 50% is also not composition-invariant. Removing Other Waste Biomass yields one count-path loss at 50%, in September-2025 H3. Its count denominator is 386, and the three original lower bounds are 1/2, 195/386 and 1/2, all sufficient for positive certification. The intermediate lower bound is 96/193, below 1/2, and its upper bound is 205/386, above 1/2. It is therefore unresolved at the target. This is the prespecified equality rule applied to an altered portfolio, not a contradiction of the original 48/48 result. None of the original or technology sensitivity paths has an opposite-side certificate under either reference.

## 6. Label changes, record exposure and verification boundary

There are 62 admitted label changes from lag 1 to 2 and 54 from lag 2 to 3. Every transition category, including unchanged records, is released by cohort and technology. The 12 off-endpoint instances consist of ten return excursions and two third-state excursions; they represent six distinct generator keys. Their repeated-instance baseline MW is 341.4, while the six distinct keys have 119.7 MW across their observed appearances. The 103-MW battery key appears in three different cohorts at the same intermediate reporting month.

Across the whole panel there are 2,343 distinct keys and 14,954 cohort-record instances. Fifty-six keys have different baseline weights at different admitted baseline dates. Summing repeated-instance MW produces 1,076,014.3; summing each distinct key's minimum or maximum recorded baseline weight produces 174,267.4 and 175,814.1. These are bookkeeping descriptions of the admitted panel, not estimates of unique national installed capacity. They show why exposure should not be silently pooled across overlapping cohorts.

The new arithmetic checks confirm the admitted labels and equations agree. They do not establish that the labels are physical ground truth, that a coded key never changes identity, that a reporting month is the first publication date, or that an institution actually made a decision on these thresholds. Those questions require separate evidence.

## 7. Recommendation and defensible manuscript claims

The main text should retain the original incidence and add the absolute scale, the affected-only conditional scale, the temporal concentration, and the battery-removal null. The supplement should publish the complete sensitivity table, the composition-dependent 50% exception, all zero months and categories, and the source/code provenance. The proposed LaTeX insertions do this without changing the original results.

For a user who has already declared an operational threshold and portfolio, a dated certificate can be reassessed when a relevant new readout arrives. Threshold distance and membership in a lost interval identify which historical conclusions the new evidence changes. The observed small domain widths make target proximity material. The retained 50% certificates show that collecting the withheld readout produced no target-specific loss in the original portfolios. Conversely, the nearby lost interval and altered-portfolio exception show why a null at one target cannot certify all other thresholds or compositions.

These findings support **threshold-local, portfolio-specific reassessment**, conditional on the declared decision rule. They do not justify mandatory monthly updates, an optimal retrieval policy, economic-value estimates, broad failure-rate statements, or transport outside the admitted registry conditions. Acquisition costs, decision stakes, user thresholds, institutional use, and physical outcomes have not been measured in this workstream. The institutional and historical-extension workstreams must retain their separate admission protocols and must not be blended into the 52-path denominator.

## 8. Deliverables and verification evidence

- `code/run_all.py`: one-command offline reproduction and exact output comparison.
- `inputs/`: seven gzip files, with compressed and uncompressed hashes in `provenance/public_input_manifest.json`.
- `reference_replay/`: unchanged compact exact endpoint-model implementation, required inputs and aggregate references.
- `expected_results/`: complete 19 CSVs and exposure JSON; running the module regenerates these in `results/`.
- `provenance/fresh_directory_qa.json`: the fresh-directory PASS and all 20 byte comparisons.
- `provenance/arithmetic_qa.json`: actual reconstructed-card/domain checks and exact source hashes.
- `protocol/analysis_protocol_public.json`: publication transcription of the frozen pre-computation plan.
- `proposed_main_inserts.tex`, `proposed_supplement_inserts.tex`: candidate academic text, including negative findings and complete technology table.

The primary label file's uncompressed SHA256 is `e1918a1c7b19d43966c50e30794e59d617120f5d732e1bacf8f55435d7790b9b`. The intermediate file's is `1535b6bc4bf53f92c73679f6783e16d5a11143aac03ddc57d66ad59223030133`. The compact replay QA hash is `41c5cc96a5e89597152f3e16554eae82c66f685f49187934d92a506616b0763a`. The original 40 pre-protocol input files were checked again after calculation and were unchanged. No source archive or R51-EP3 file was modified.
