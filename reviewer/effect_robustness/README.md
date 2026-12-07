# R51-SR1: magnitude and robustness of intermediate-readout certificate loss

This module reproduces the 26 admitted electricity cohorts, their count and baseline-MW metrics, and four recorded readouts. It then computes the descriptive extensions specified in the frozen analysis protocol. The primary finding remains small in absolute threshold width and depends on portfolio composition. The complete findings are in `TECHNICAL_REPORT.md`; Arabic interpretation is in `ARABIC_FINDINGS.md`.

## Run

Python 3.10 or newer, standard library only, with no network connection required:

```sh
python code/run_all.py
```

The command checks compressed input hashes, runs the separately supplied exact endpoint-model replay, independently rebuilds bounds and domains from the admitted record labels, generates every descriptive table, and compares 19 CSV tables plus the exposure JSON with their preserved reference bytes. It writes `results/`, two execution logs, and `fresh_run_qa.json`. Expected tables are comparison targets; they are not substituted for calculated results.

## Scientific scope

A path is one cohort and one metric. The 52 paths represent 26 overlapping cohorts. The count and MW metrics share records. Certificate loss means that a threshold certified on the same side at the original readouts becomes unresolved at the intermediate readout. An opposite-side certificate is a separate event. A domain width is a length on the threshold scale, reported in percentage points; it is not a probability, decision-error rate, or amount of failed capacity.

The primary reference is the common certificate at original lags 0, 1, and 3 (`all3`). The endpoint-pair reference (`pair`, lags 1 and 3) is retained as a secondary analysis. The threshold rule is A if lower bound >= threshold, B if upper bound < threshold, otherwise U. All interval domains use `(lower, upper]`; threshold zero is checked separately and has zero length.

All calculations use exact fractions. Quantiles use descriptive type-7 linear interpolation. No sampling model, hypothesis test, confidence interval, fitted model, causal interpretation, or operational-loss estimate is supplied. The 50% portfolio target is illustrative. The existing 51.8% and 56% targets were retrospectively chosen illustrations; the 5-percentage-point grid is a mechanical display, not a policy-threshold distribution.

## Inputs and provenance

The two compressed EIA ledgers preserve the uncompressed admitted label files byte for byte. They contain plant/generator keys, frozen baseline weights, classification labels and record locators, but no clinical data or cloud account locators. Raw monthly workbooks are not included and are not re-extracted by this module. Source hashes distinguish arithmetic reproduction from source-ingestion validation.

`primary_cards.json.gz` contains the 156 EIA cards and only the fields used for reconciliation. Other source domains and unused metadata are excluded. The remaining gzip files are exact aggregate comparators. `provenance/public_input_manifest.json` records compressed and uncompressed hashes. `reference_replay/` contains the original standalone arithmetic implementation and only its required inputs and expected aggregates; its equations and enumeration code are unchanged.

The original analysis protocol was frozen before these new derived computations. `protocol/analysis_protocol_public.json` is a publication transcription with file locations normalized; it records the original protocol hash and freeze time. This was a retrospective pre-computation plan informed by the previously reported 11/52 and 0.03399 pp, not a prospective preregistration.

## Result tables

| File | Content |
|---|---|
| `path_magnitude.csv` | Four bounds, unknown mass, domain widths, conditional loss/common ratios, and numerator-scale equivalents for every original path and both references |
| `threshold_intervals.csv` | Every common, lost, and opposite domain component, exact endpoints, inclusion convention, and distance to 50% |
| `magnitude_summary.csv` | All-path and affected-only summaries, separate count/MW and combined equal-path descriptions |
| `lost_domain_union.csv` | Geometric union of lost intervals across paths; not an incidence rate |
| `threshold_grid.csv` | Prespecified mechanical grid and previously used illustrative targets, including zero findings |
| `stratified_summary.csv` | All horizons, baseline years, intermediate months, and prespecified time blocks |
| `horizon_group_complements.csv` | Each horizon group and its complement; descriptive comparisons without fitted-model claims |
| `identity_overlap_summary.csv` | Generator-key overlap between time blocks and horizon groups |
| `identity_purged_support.csv` | Cohort support before and after excluding all earlier-block generator keys from later cohorts |
| `identity_purged_paths.csv` | Exact bounds/domains for the resulting later subpopulation |
| `identity_purged_summary.csv` | Complete summaries of that altered subpopulation |
| `technology_support.csv` | All technology-specific and leave-one-technology-out support, with empty/zero-denominator exclusions |
| `technology_paths.csv` | Every defined altered-portfolio path, retaining all zero results |
| `technology_summary.csv` | All 18 recorded technology categories, including the missing-label category |
| `four_readout_groups.csv` | Aggregate trajectory sufficient statistics for the original and identity-purged portfolios; no plant/generator keys |
| `label_transitions.csv` | Actual admitted-label transitions by cohort, technology, and adjacent readout pair |
| `off_endpoint_excursions.csv` | All aggregate return/third-state excursions, without raw generator identities |
| `record_transition_reconciliation.csv` | Exact reconciliation of cohort exposure and transitions with the archived record audit |
| `model_loss_magnitude.csv` | Absolute and conditional magnitude of loss missed by the separately replayed endpoint model |
| `exposure_summary.json` | Repeated cohort-record exposure versus distinct generator identities, weight variation, and block support |

`_exact` fields are integer or rational strings. Endpoints and widths shown as `_pct`, `_pp`, or `_pct_or_pp` multiply the stored fraction by 100. In summary tables, incidence and concentration fields are percentages, while loss/domain-length fields are percentage points. `combined_equal_path` gives every cohort-metric path equal descriptive weight and is not a new composite index. Undefined conditional summaries are empty strings, not zeros. The original empty technology label is retained unchanged.

Numerator-scale equivalents multiply a threshold width by its fixed denominator. Their units are generator-count scale or baseline-MW scale. They describe the scale of the certification margin, not identified physical losses. Repeated-instance MW totals must not be read as distinct installed capacity.

## Practical interpretation

The evidence supports dated, threshold-specific reassessment for users whose declared target lies within or close to an observed lost interval. It does not establish an optimal update frequency, economic benefit, universal technology effect, or stable incidence across reporting periods. All negative, zero, and composition-sensitive findings remain in the outputs and report.
