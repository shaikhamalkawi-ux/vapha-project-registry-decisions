# Selected input dictionary

## Shared conventions

An empty outcome field denotes an unresolved record; it is not converted to a
negative outcome. Fixed baseline weights remain unchanged across later readouts.
Keys identify source records, not people. Dates ending in `-01` are not imputed
from incomplete dates in these modules. Printed percentages are derived from
the stored counts or rational inputs with each historical event convention
retained.

## Restored sensitivities

- `uk_path_records.csv`: the four release years 2021–2024, stable project ID,
  exact reported end-date ordinal, identity eligibility, source filename and
  source row. `exact_day` is a Python Gregorian date ordinal. An empty ordinal
  is excluded from the all-four-dates path subset. Identity eligibility is
  inherited from the archived source normalization.
- `eia_coverage_counts.csv`: group, threshold, earlier/later vintages, archived
  card identifiers, common baseline count and known counts for the two distinct
  event definitions. Counts can recur across overlapping groups and thresholds.
- `eia_prediction_windows.csv`: fixed window, horizon, count/MW weighting,
  scenario name, scalar prediction and attainable lower/upper percentages.
  Stored decimal precision is retained for the archived 10^-7 percentage-point
  paired-bound comparison. The predictive module independently refits these
  scenarios from record-level normalized inputs.
- `uk_cost_schedule_records.csv`: paired reported end dates and reported
  whole-life costs, plus source row references. A cost event at threshold zero
  requires `new_cost_m > old_cost_m`; a schedule event requires a strictly
  positive date shift. Missing either required field leaves that event
  unresolved. Only the three available-ID all-group UK periods are used in the
  restored conditional-ratio result.
- `clinical_planned_enrollment.csv`: the 74 studies' original version-zero,
  positive-integer `ESTIMATED` enrollment counts. The counts are fixed weights.
- `clinical_posting_labels.csv`: the same studies at five posting-clock readout
  days, with `+`, `-`, or `?` labels. There are 370 repeated study-day rows.

## Predictive comparison

`forecast_panel.csv.gz` contains 14,954 normalized EIA record-window rows at
ascertainment lag three: baseline start, ascertainment month, horizon, generator
key, broad technology group, fixed nameplate MW, baseline lead, outcome, and
baseline source status. Generator keys combine plant ID and generator ID.

`baseline_stage.csv` provides 7,560 distinct baseline key-vintage status labels.
`training_admission.csv` preserves the ten original target windows and the
required training/test counts. `http_metadata_chronology.csv` contains source
filenames/hashes and the archived HTTP Last-Modified field used for the 0-, 30-
and 60-day additional chronology screens. That field does not establish first
public availability.

The predictive training rule retains eligible earlier same-horizon records,
removes every target plant from training, and fits only known outcomes. It
requires at least 50 known training records and two training vintages. Strata
need at least 30 known records and positive weight; otherwise the original
fallback rules apply. The code retains both count and fixed-MW weighting.

## Information recovery

`eia_readout.csv.gz` retains the 44,862 normalized EIA rows across lags 0, 1 and
3. It contains fixed baseline fields and source outcome/class labels. The
`eia_aggregate.csv` file reconciles those records against 390 archived cells.
`uk_revision.csv` supplies 656 normalized UK project-transition rows.
`gem_coverage.csv` supplies 32 aggregate coverage cards; it contains no
record-level GEM projection.

The generated `selected_recheck_instances.csv` identifies each of the 80
selected record-window instances, its baseline MW, selection rank and later
label. Selection uses the largest ceil(one quarter) of initially unresolved
records within each window, with identifier order breaking MW ties. The
uniform-random comparison is its analytical expected later-known weight under
the same cardinality budget, not an observed randomized experiment.

## Optional raw-source paths

The GEM manifest supplies two immutable provider-repository file locators and
hashes; the complete record-level input stays with the provider. The EIA raw
replay manifest supplies 38 official release locators and hashes, of which the
frozen target design requires 22. The supplied frozen ledger is the comparison
target for the unchanged original workbook classifier. Expected historical
raw-replay logs are clearly separated from new execution logs.

