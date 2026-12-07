# DOE policy-target reporting audit (R54)

This extension applies the project-registry evidence audit to a **published government target**: the U.S. Department of Energy's metric to complete 90% of capital asset projects at original scope and within 110% of CD-2 total project cost.

The core source set is all five consecutive quarterly reports from FY2024 Q4 through FY2025 Q4. The 76 project-quarter rows represent 27 distinct PARS II project IDs. The study was designed retrospectively after inspecting candidate sources; it is not preregistered, prospective, or an evaluation of agency staff.

## What is compared

1. **Published reporting convention:** count `Yes` and `Yes (F)` as success, and reproduce the exact numerator, denominator and rounded percentage in each report.
2. **Unqualified-statement evidence rule:** `Yes` is positive, unqualified `No`, `No-Cost` and `No-Scope` are negative, and every `(F)` label is unresolved. An absent baseline ID is unresolved in the current-report view.
3. **Fixed-cohort follow-up:** freeze each of the five report rosters, follow it through the remaining reports, and retain the real 90% target. The primary current-report view and a separately labeled last-observed archive view are both provided.

`(F)` is the source's forecast flag. The FY2025 Q1–Q3 metric is itself headed **Forecast**. These comparisons do not allege that DOE's forecast-inclusive statistic is erroneous. They answer whether the same target is supported without relying on forecast-qualified statements. An unqualified agency label is not independent verification of actual cost, scope, or delivery.

## Main results

| Report | Official calculation | Unqualified statements: positive / negative / unresolved | Exact evidence range | At 90% |
|---|---:|---:|---:|---|
| FY2024 Q4 | 17/17 | 15 / 0 / 2 | 15/17 to 1 | Unresolved |
| FY2025 Q1 | 12/13 | 5 / 1 / 7 | 5/13 to 12/13 | Unresolved |
| FY2025 Q2 | 11/14 | 10 / 2 / 2 | 5/7 to 6/7 | Below |
| FY2025 Q3 | 12/14 | 11 / 2 / 1 | 11/14 to 6/7 | Below |
| FY2025 Q4 | 14/18 | 14 / 4 / 0 | 7/9 to 7/9 | Below |

The two FY2024 Q4 forecast-qualified records, PARS 1151 and 1135, first have unqualified positive labels in the examined FY2025 Q2 report. With the original 15 labels held fixed, one positive resolution would suffice at 90%, while two negative resolutions would establish below. In the actual intervening Q1 report, two other original positive labels become forecast-qualified, so the ideal conditional budget is not an unconditional operational guarantee.

The last-observed archive view retains old statements only when the current report omits the ID; a new forecast qualification supersedes an old unqualified statement. It records the vintage of every retained statement and assumes no unobserved supersession for absent records. On the FY2024 Q4 fixed cohort, this view reaches 17/17 at FY2025 Q2, while the current report alone contains only nine of the original 17 IDs. Historical retention creates no new physical verification.

The FY2025 Q1 fixed cohort still has one unresolved ID at FY2025 Q4. PARS 1191 changes from `Yes (F)` to `No-Scope (F)` and then disappears from the core reports. Its unresolved status is preserved. Targeted later-source follow-up is documented separately and does not silently change the core five-report audit.

## Reproduce

From this directory:

```sh
python replay.py
```

Python 3.10 or later; standard library only. This verifies preserved PDF hashes, frozen input hashes, eight output CSVs and the QA JSON against reference outputs. It uses exact fractions and enumerates all completions for the reported cards. It does not by itself re-extract the PDF tables.

For complete raw-PDF table re-extraction:

```sh
python -m pip install -r requirements-extraction.txt
python code/extract_sources.py --check
python replay.py
python tests/verify_independent.py
python sources/followup/verify_followup_sources.py --check
```

The source PDFs are included, so replay requires no network or private account. The extractor checks the real target text and source forecast legend and reconciles every official numerator and denominator. `data/source_rows.csv` preserves the 11 native project fields and a page/file locator. See `sources/manifest.json` for original URLs, SHA-256, byte counts and report-quarter provenance.

The separate standard-library oracle does not import the main implementation. It reconciles the original transcription, checks all five report cards and 30 fixed-cohort cards, and compares 450 evidence-ledger entries and five consistency sensitivities. See `tests/README.md`. The follow-up verifier checks five additional preserved reports, the three FY2026 rows for PARS 1191, the November dashboard row and specified GAO text anchors. Its frozen documentary interpretation is explicit and does not automatically infer an outcome.

Open `docs/doe-workflow.html` directly for the standalone reviewer companion. It embeds the released inputs and all displayed outputs; no account, server or automatic network request is needed. The target is fixed at the actual 90%. The report selector, fixed-roster modes, dates on retained statements, CSV/JSON exports and print view make the comparison reviewable. Optional figure regeneration uses `python code/plot_workflow.py` with matplotlib 3.10.8.

Additional verification records and the AI-assistance scope are in `docs/`. A file inventory is supplied in `SHA256SUMS.txt`; its hashes identify this particular package, not a permanent archive DOI.

## Output files

- `rolling_audit.csv`: the five same-support official/evidence comparisons.
- `fixed_cohort_audit.csv`: 30 cards, freezing every baseline roster through all later core reports, under two explicitly separated evidence modes.
- `evidence_ledger.csv`: 450 project observations with retained-statement vintage and presence flags.
- `source_label_transitions.csv`: exact label changes among IDs observed in adjacent reports.
- `cohort_turnover.csv`: entries and exits; changing populations must not be treated as fixed-cohort reversals.
- `forecast_followup.csv`: follow-up of every forecast-qualified baseline record, including unsuccessful resolution.
- `source_consistency_flags.csv`: visible numeric/label inconsistency, without rewriting the source.
- `consistency_sensitivity.csv`: alternative treatment of the inconsistent row as unresolved.

## Boundaries that affect interpretation

- The current FY2025 index dates all four downloads 20 November 2025; PDF creation dates do not prove first public availability. Analysis is ordered by report reference quarter, not verified real-time access.
- PARS 1064 in FY2025 Q4 is marked `Yes` while its printed latest/CD-2 cost ratio exceeds 110%. The official-label analysis retains `Yes` and flags this inconsistency. Treating that row as unresolved gives 13/18 to 14/18, still below 90%. The required scope or authorized-baseline reconciliation has not been established.
- The policy threshold is a **project-count target**. Cost-weighted results would answer a different question and are not reported as compliance with this target.
- No staff time, retrieval cost, avoided loss, organizational adoption, decision quality or independently observed project outcome was measured.
- This is a self-contained reproduction of the new DOE extension. It does not make the earlier UK, clinical, GEM, EIA raw-ingestion or aerospace analyses fully reproducible.

## Attribution and rights

Sources: U.S. Department of Energy, Office of Project Management, the quarterly Project Management Performance Metrics reports and November 2026 dashboard identified in the two manifests; and U.S. Government Accountability Office, complete report GAO-26-106918. Retrieved 7 December 2026. See [source scope and reproduction notices](docs/SOURCE_SCOPE_AND_RIGHTS.md) for attribution, the DOE notice and GAO's complete-report reproduction statement. Agency attribution does not imply endorsement. No private project archive or clinical contact records are included. The existing repository's author-controlled software-license decision is unchanged. Public access and a checksum are not an archival DOI.
