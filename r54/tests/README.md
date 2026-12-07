# Independent exact-completion verification

From the root of this reproduction archive, run:

```bash
python tests/verify_independent.py
```

Python 3.10 or later and its standard library are sufficient. The command creates a temporary directory, runs the separate oracle, checks the main reference outputs, compares the regenerated independent audit with all three frozen audit files, and removes the temporary directory. It exits with a nonzero status if any check fails.

To retain regenerated outputs in a directory of your choice, run:

```bash
python tests/independent_doe_oracle.py \
  --source data/original_source_rows.csv \
  --compare-root . \
  --out independent_oracle_output
```

## Files

| File | Purpose |
|---|---|
| `independent_doe_oracle.py` | Separately written state mapper, cohort builder, exhaustive completion enumerator, and resolution-subset checker. It does not import `replay.py`. |
| `verify_independent.py` | Portable verification command using temporary output files. |
| `../data/original_source_rows.csv` | Original visually checked source transcription, including raw monetary strings and source provenance. |
| `frozen/independent_oracle_results.json` | Full frozen audit, exact values, witnesses, scope, and comparison results. |
| `frozen/independent_oracle_cards.csv` | Machine-readable summary of all independently evaluated cards. |
| `frozen/independent_oracle_ledger.csv` | Record-level evidence states, source quarters, retention ages, and consistency dispositions. |

The original transcription's SHA-256 is `d12b53e19bf094992490d3722ab33999086e38e987a1944b61238694aeefcd75`. Its historical `source_file` field records acquisition paths. The preserved PDFs are located in this archive's `sources/` directory; the raw CSV also retains each source URL and SHA-256. The oracle checks source-field preservation against `data/source_rows.csv`.

## Verification scope

The checker independently maps the verbatim source codes, constructs every report cohort and all five forward baseline paths, enumerates every unresolved binary completion, and enumerates candidate sets of successful resolutions. It checks exact lower and upper bounds, states at the actual 90% project-count target, conditional positive/negative resolution minima, source origins, historical-retention flags, and the source-field consistency sensitivity. It also checks shared-label count–cost contrasts; cost weighting is an exposure sensitivity, and 90% is not an official cost-weighted target.

The main replay comparison covers **76 source rows, five rolling cards, 30 fixed-cohort cards, five consistency cards, and 450 ledger rows**. The independent audit contains 70 cards because it additionally applies both source-consistency treatments to the fixed-cohort paths. Its 10,671 assignment evaluations include repeated sensitivity cases; they are not independent observations or trials.

This is a separate implementation using a shared visually checked source transcription. It does not independently extract the PDFs or establish independent human review, physical project outcomes, organizational adoption, or time/cost savings. The targeted FY2026 follow-up is outside the five-report core verified here.


## Optional interface checks

`node tests/check_companion.js` runs the embedded page JavaScript against a minimal DOM adapter; it is not a browser check.

With Playwright and an installed Chromium, `python tests/check_companion_browser.py` verifies all views, downloads and print-button dispatch and saves desktop/mobile screenshots under `results/browser/`. Supply `--browser /absolute/path/to/chromium` to use an existing executable and `--out /path/to/output` for another output directory. Screenshot generation does not itself constitute a human usability study or a printed-pagination check. The preserved release browser result is `docs/BROWSER_QA.json`.
