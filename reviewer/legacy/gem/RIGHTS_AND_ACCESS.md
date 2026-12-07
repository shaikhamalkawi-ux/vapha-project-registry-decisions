# GEM source access and notices

The raw workbooks and record-level derived projections are omitted from this
package. The complete original parser, frozen aggregate outputs, immutable
publisher-repository locators and SHA-256 hashes are supplied. This retains the
full original study population; no restricted-row exclusion is substituted for
the published results.

The notices were read from the exact archived workbook bytes, rather than
inferred from a current website. Relevant About-sheet cells are retained in
`source_notices_selected.json` with their workbook hashes and row numbers.

| Source notice | Location | Consequence for this release |
|---|---|---|
| Global Energy Monitor Creative Commons Attribution 4.0 International | Solar About row 2; integrated About row 2 | Preserve GEM attribution and the specified source release |
| TransitionZero Solar Asset Mapper, August 2025, Creative Commons Attribution-Non-Commercial 4.0 International | Solar About row 3; integrated About row 18 | Do not describe all source rows as unrestricted CC BY 4.0 material |
| Data partially or wholly sourced from wiki-solar.org April 2023 proprietary dataset | Solar About row 12 | No record-level WKSL redistribution is included |

Recommended source attribution: Global Energy Monitor, *Global Integrated Power
Tracker, August 2026 release*; Global Energy Monitor, *Global Solar Power
Tracker, February 2026*. The solar constituent in the admitted integrated
workbook is the same February 2026 release. Attribution to TransitionZero or
other contributing providers may also be required for source records, as
described by the notices.

The original source-scope audit detects 18,732 TZ-marked solar rows, 4,743
WKSL-marked rows and 1,274 rows carrying both markers. These are detection counts;
the absence of a marker is not a legal determination of unrestricted rights.
The integrated sheet lacks the same Other IDs field. Source-specific terms
must therefore be considered before redistribution or use of the original
files.

The archived workbook source URLs are in `source_manifest.json`. Provider
information is available at:

- <https://globalenergymonitor.org/projects/global-integrated-power-tracker/>
- <https://globalenergymonitor.org/projects/global-solar-power-tracker/>

Run `python gem/code/build.py --raw-dir /path/to/provider_workbooks` from this
package's root after obtaining the exact files. Outputs are aggregates only.
The parser checks the file hashes before reading any rows and preserves the
same-vintage admission restriction. It does not turn matching start years into
evidence of an elapsed six-month revision process.

