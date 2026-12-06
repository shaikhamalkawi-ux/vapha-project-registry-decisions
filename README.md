# VAPHA — Project-registry decision sufficiency

Research companion for **When Are Historical Project-Registry Percentages Sufficient for Threshold Decisions? Evidence from Reporting Vintages and Weighting Choices**.

## Try the decision explorer

- [Browser application](https://shaikhamalkawi-ux.github.io/vapha-project-registry-decisions/) (HTML interface; GitHub Pages deployment succeeded on 6 December 2026).
- [Standalone HTML source and download](docs/index.html). Download the raw file and open it in a current web browser. No account, server, packages or external data requests are required. HTML, CSS and JavaScript provide the primary public application; Python is used only for scientific replay.

The application opens with a real electricity example (December 2025 baseline, six-month horizon, September 2026 readout): at the illustrative 50% threshold, generator count is certified below (46.44–48.81%) while baseline nameplate MW is certified at or above (52.65–56.07%). Select **Aerospace** to explore feasible joint decisions in the qualified 18-project GAO 2026 cross-section, or **Your own data** to try 45 known-positive, 35 known-negative and 20 unresolved units. The latter gives a 45–65% hull and an unresolved decision at 50%. Use **Export audit JSON** for a complete exact calculation record or **Download baseline CSV** for the indicator/requirement table. **Print / save PDF** produces a browser report.

### Application v0.2

- Four one-click worked examples, including the documented March 2025 six-month vintage reversal at 56%.
- Decision-region graphics, exact fractional threshold entry and a convenient slider; all three EIA reporting vintages appear together.
- Conditional evidence-resolution weights and ideal minimum record counts where individual weights are available. The EIA capacity aggregates cannot establish a record-level minimum.
- Optional aerospace what-if panel: only hypothetically resolves admissible unresolved units, retains the canceled unit as unresolved and never replaces the baseline. Formal completions are not probabilities.
- Local HTML/CSS/JavaScript only, no remote calls; exact audit JSON, baseline CSV and printable output.

Automated verification of v0.2: 7,720 exact arithmetic cases, 243 hypothetical assignments, 31,955 total assertions. See `APP_QA.json` and optional `test_application.py` (Python with Playwright/Chromium for verification only; not required to run the HTML). No human usability or live-site validation is claimed.

## Reproduce the released calculations

Download this repository and run from its root:

```sh
python replay.py
```

Python 3 standard library only. The script checks the input/reference SHA-256 manifest, recomputes seven CSV files in `results/`, compares every row with the frozen references in `expected/`, and writes `results/QA.json`. See [scope and source attribution](SOURCE_RIGHTS_AND_SCOPE.md) and [input dictionary](DATA_DICTIONARY.md).

Released scope: 156 electricity aggregate reference cards, 52 fixed-cohort temporal paths (416 comparisons including sensitivity comparators), and 579 formal aerospace completions across 12 scenario/threshold cells. The public package is **not** a complete reproduction of the manuscript's 266-card private atlas, 54 primary paths, original ingestion or field validation. The UK, clinical, AACT, GEM and historical aerospace materials are excluded. No source PDFs, private archives or person-level records are provided.

The application is a research demonstration, not a predictive model, recommended policy threshold, decision-effectiveness claim or independent observation of outcomes. Exact rational arithmetic is used for decisions. Percentages displayed are rounded.

## Citation and access

Manuscript in author review; no journal publication or archive DOI is asserted. Cite the exact repository commit used. Code and derived materials are publicly viewable; no software or dataset license is assigned pending the authors' final license decision. Source-specific reuse terms continue to apply.
