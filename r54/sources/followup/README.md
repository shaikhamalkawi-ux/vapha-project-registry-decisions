# Targeted later-source follow-up for PARS II 1191

This folder preserves five official documents examined after the core five-report DOE audit: FY2026 Q1, Q2 and Q3 metrics, the November 2026 project dashboard, and GAO-26-106918. The targeted search was conducted on 7 December 2026. It did not retrieve an unqualified native metric-1 outcome for Bayou Choctaw and does not modify the core analysis.

`manifest.json` gives relative filenames, original URLs, all five SHA256 hashes, byte sizes, page counts, reference periods, retrieval date, displayed source dates and exact native locators. Paths are relative to this folder. The complete original PDFs are retained without modification.

## Verify and extract

From the package root, after installing `requirements-extraction.txt`:

```sh
python sources/followup/verify_followup_sources.py --check
```

To save the verification report and re-extracted fields:

```sh
python sources/followup/verify_followup_sources.py --check --output sources/followup/VERIFICATION_RESULT.json
```

The verifier also runs from another working directory because source paths are resolved from its own location. It requires Python 3.10 or later and the existing `pdfplumber==0.11.9` extraction dependency. It performs no network requests.

The checks comprise all five PDF hashes, sizes and page counts; the 33 native fields of the three PARS1191 quarterly rows; the seven native fields of the November dashboard row; six selected text-anchor checks in the dashboard and GAO report; and the frozen source-review ledger hash. Only whitespace introduced by PDF line wrapping is normalized. Currency symbols, source year forms, dash values, labels and other native fields are retained.

## Interpretation and limits

`source_review_ledger.csv` is a frozen documentary review. It is kept separate from `expected_source_checks.json`, which records the fields and text anchors verified mechanically. The three quarterly reports say `Active` and `No-Scope (F)`. The dashboard says `Red` within its active-project listing. GAO describes construction as complete but closeout as pending because of unresolved work-quality issues. These contextual statements do not become a newly coded positive or negative outcome through the verification script.

The dashboard uses DOE Project Number `18-E-001-01-03`, while the quarterly source uses PARS II `1191`. Their descriptive link is documented using exact project name, program/site context and the paired original/current budget figures. A different identifier system is not silently treated as an identical native key.

`RETRIEVAL_LOG.md` and `retrieval_log.json` retain the exact search queries and the inspected source trail. September and October 2026 dashboards were also inspected online; only the November dashboard is part of this five-PDF retained follow-up set. The search was targeted and retrospective, not exhaustive or preregistered. Per-action retrieval times and costs were not measured.

For attribution, reproduction notices and chronology boundaries, see `../../docs/SOURCE_SCOPE_AND_RIGHTS.md`.
