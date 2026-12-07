# Optional EIA workbook-to-ledger replay

This module makes the original R15 independent workbook parser executable
without access to a private R14 archive. Its workbook parser, cohort
enumeration, identifier checks, technology checks, capacity/lead comparisons
and outcome classifier are unchanged. Only the frozen comparison ledger is
loaded directly from the supplied gzip file instead of a nested ZIP.

The manifest `inputs/R9_eia_sources.csv` contains official EIA download URLs,
release months, filenames, sizes and source SHA-256 hashes. Private storage
identifiers and URLs have been removed. The parser determines which 22
baseline/ascertainment files are required by its 78 historical cohort cells.

After obtaining those exact EIA files, run:

```sh
python eia_raw_replay/code/raw_replay.py --raw /path/to/eia_workbooks --cache /path/to/new_local_cache
```

The standard Python modules and `lxml` are required. The cache should be a
directory created for this execution. No raw workbook is downloaded by the
script. Every selected workbook is checked against its archived source hash.

The original frozen result is supplied under `expected`: 22 workbooks,
826,332 source rows, 78 cohort cells, 44,862 row comparisons and zero
differences. Those 22 workbooks were not downloaded or newly re-extracted
during this release's preparation. The self-contained predictive module was
refitted from the selected normalized records, and the separate information
module replays all 44,862 classifications at the derived-input level.

Source attribution: U.S. Energy Information Administration, *Preliminary
Monthly Electric Generator Inventory (EIA-860M)*. Official source page:
<https://www.eia.gov/electricity/data/eia860m/>.

