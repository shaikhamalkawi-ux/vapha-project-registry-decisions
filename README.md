# VAPHA — Project-registry decision sufficiency

Research companion for **Auditing Threshold Decisions in Incomplete Project Registries: Evidence from Electricity Reporting Vintages**, R51-SR1, 7 December 2026.

## R54: a published government target

The [DOE reporting-workflow extension](r54/README.md) applies the published **90% project-count success target** to all five quarterly reports from FY2024 Q4 through FY2025 Q4. It preserves 76 source rows (27 project IDs), reconstructs all official summaries and follows every frozen roster under explicitly dated evidence rules. Five later source documents record targeted follow-up of the remaining unresolved project.

- [Open the DOE reviewer companion](https://shaikhamalkawi-ux.github.io/vapha-project-registry-decisions/r54-doe.html), or [download the standalone HTML](r54/docs/doe-workflow.html).
- [Original PDFs, extraction, exact replay and separate oracle](r54/). From that directory, run `python replay.py`; see its README for complete raw-source reproduction.
- [Admission protocol](r54/docs/ADMISSION_PROTOCOL.md), [source scope and rights](r54/docs/SOURCE_SCOPE_AND_RIGHTS.md), and [AI assistance](r54/docs/AI_ASSISTANCE_AND_REVIEW.md).

The comparison reproduces DOE's forecast-inclusive statistic and separately tests support from unqualified statements. It does not label the official forecasts erroneous or measure institutional time/cost savings. The new DOE package is self-contained; the original multi-sector release below retains its narrower scope.

This component follows the R53-EP1 manuscript lineage. The parallel R51-SR1 reviewer package below is preserved as a separately versioned scientific release; the DOE module does not merge its manuscript edits. See [R54 citation scope](r54/CITATION.md).

## Reviewer evidence package

The [reviewer package](reviewer/README.md) supplies executable calculations and frozen evidence fields for the manuscript and supplement. It expands the earlier 156-card public electricity replay to all 266 archived aggregate cards and 54 archived temporal paths. The primary electricity analysis remains 26 cohorts and 52 metric paths; the two clinical paths belong to a separate secondary analysis.

```sh
python -m pip install -r reviewer/requirements.txt
python reviewer/reproduce.py
```

The default command runs the self-contained calculation modules without network access. Predictive comparisons use the pinned numerical dependencies. A `--core-only` option runs the standard-library modules. [The source-to-claim register](reviewer/SOURCE_TO_CLAIM.md) identifies inputs, outputs, commands and the evidential level of each result. [Source rights and scope](SOURCE_RIGHTS_AND_SCOPE.md) records attribution and access boundaries.

Included evidence covers aggregate bounds and joint aerospace completions; electricity, UK and clinical ledgers; clinical milestone, revision and mirror calculations; intermediate-readout and composition sensitivity; an earlier 471-generator cohort; an 18-project documentary review queue; predictive comparators; information-recovery rechecks; and the five restored sensitivity families. Selected source fields and derived labels are explicitly distinguished from original-file extraction. The formal mathematical check reproduces 296,506 small synthetic assertions.

Two optional source-file replays need the exact provider workbooks: GEM and the archived 22-workbook EIA ingestion. GEM code, aggregates, hashes and source notices are included; its complete mixed-rights source workbooks and record-level projections are not redistributed. Clinical raw responses containing contact fields are replaced by a documented field whitelist. Archived browser checks are supplied with their code and reference logs; they are not rerun by the default command.

The new analyses remain retrospective. The documentary aerospace case is an inspectable review procedure, not evidence of adoption by NASA or GAO or improved real decisions. Threshold lengths are descriptive ranges, not probabilities or estimated policy losses.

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


## Earlier aggregate interface

The original root-level `python replay.py` command and `docs/index.html` continue to cover 156 electricity cards, 52 temporal paths and 579 formal aerospace completions. The expanded manuscript replay is in `reviewer/`; the HTML interface is not the complete reviewer dataset.

## Citation and access

Cite the exact Git commit and R51-SR1 version. No journal publication or archival DOI is asserted. Public access permits inspection; no software or blanket dataset license is assigned pending the authors' license decision. Source-specific reuse terms continue to apply. See [citation metadata](CITATION.md) and [release checksums](reviewer/FILE_MANIFEST.json).
