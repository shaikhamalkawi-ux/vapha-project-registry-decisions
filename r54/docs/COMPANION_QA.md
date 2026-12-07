# R54 reviewer companion checks

File: `docs/doe-workflow.html`. Date: 7 December 2026.

## Completed

- All 12 embedded datasets are identical to their normalized source/expected files, including the manifest and QA JSON; all 11 recorded input/output hashes matched at the time of this check.
- The actual embedded JavaScript executes successfully in a dependency-free Node VM with a minimal DOM adapter. This is a functional static check, **not a browser or visual layout check**.
- All five report selections render the expected official percentage, target side, evidence side, exact range and counts. Each evidence bar totals 100%.
- All 30 fixed-roster/readout/mode combinations render the expected target side and exact bounds. All 450 ledger entries have the expected ID, state, source label, statement quarter, readout presence and older-statement marker.
- The FY2024 Q4 roster at the FY2025 Q2 readout displays 100% under the archive mode, with eight explicitly dated retained statements. Current-report mode remains unresolved. The two forecast follow-up records first show unqualified statements in FY2025 Q2.
- The FY2025 Q4 source inconsistency warning appears only for that report; the source label remains unchanged, and the separate cost-consistency sensitivity is displayed.
- The real CSV and JSON download handlers were exercised using Blob output. The selected CSV contains its 17 displayed records and context fields; the JSON preserves the complete embedded data. The print handler invokes the supplied print API.
- Five official PDF links and the DOE reuse link are present. There are no external script, style, font, image or frame loads. The application contains no fetch, XMLHttpRequest or WebSocket calls; its content-security policy disallows network connections.

The executable functional check is `tests/check_companion.js`. It returned `PASS_STATIC_FUNCTIONAL_DOM`: five rolling views, 30 fixed-cohort views, 450 rendered ledger rows, two download handlers and one print handler.

## Browser and visual checks completed

The initial Playwright CDN browser download was blocked with HTTP 403. A subsequent ordinary download from the official Debian package directory succeeded. Matching Debian 13 `chromium-headless-shell` and `chromium-common` packages (version 156.0.8078.79) were extracted under the working review directory without system installation or privilege changes. Playwright then ran the page in that executable.

The real browser checks passed all five report selections, all 30 fixed-cohort views and all 450 ledger rows. Actual CSV and JSON downloads succeeded and their contents matched the selected roster and embedded data. The print button invoked a temporary recording replacement for the print API; printed-page pagination itself was not assessed. There were zero page JavaScript errors and zero automatic HTTP(S) requests.

Screenshots were generated at desktop 1280×900 and mobile 390×844. Desktop headers and archive roster, and mobile top/full layout and controls were inspected directly. One mobile sizing defect was found: the shared minimum width clipped the readout selector in its grid cell. The only HTML change was `.controls-row>.control{min-width:0}`. After that correction, all browser checks passed again, screenshots were regenerated, and both mobile selectors fit their grid cells. Neither viewport has page-level horizontal overflow. Wide evidence tables intentionally scroll inside their own containers.

The private review archive retains screenshots and download evidence in `review/ui_checks/`: `browser_qa.json`, `desktop_top.png`, `desktop_full.png`, `desktop_archive_roster.png`, `mobile_top.png`, `mobile_full.png`, `mobile_roster.png` and `mobile_controls.png`. The two downloaded artifacts are retained there as checks. The executable browser check is `tests/check_companion_browser.py`. It returned `PASS_BROWSER_FUNCTIONAL`.

## Scientific presentation boundaries

The target is fixed at 90%. Published forecast-inclusive reporting and the declared unqualified-statement rule remain visibly distinct. Archive statements carry their actual report quarter. The page displays logical completion bounds rather than confidence intervals, preserves the unresolved PARS 1191 counterexample, and does not claim independently verified project outcomes, historical first-publication dates, institutional adoption, labor savings or a new software license.
