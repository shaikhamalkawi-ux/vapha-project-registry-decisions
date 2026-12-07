# Archived evidence replay for R51-SR1

This companion exposes the inputs and executable calculations for the archived
sensitivities, predictive comparisons, and information-recovery audit retained
in the paper. The supplied outputs preserve the historical design and results.
The source and access level of each calculation are explicit below.

| Module | Supplied input level | Reproduced evidence |
|---|---|---|
| `restored` | Selected UK project fields; EIA coverage counts and fixed scalar predictions; clinical posting-clock labels and version-zero planned enrollment | All five restored sensitivity families, including 1,440 paired loss rows and 10 exact enrollment-weighting cells |
| `predictive` | 14,954 EIA record-window rows at lag three, archived baseline status, training admission, and HTTP metadata | All 14 frozen methods, 126,000 predictions, 1,092 score cells, 5,070 paired comparisons, stage envelopes, and chronology/deletion sensitivities |
| `information_recovery` | 44,862 normalized EIA rows at three lags; 656 UK project rows; 32 aggregate GEM coverage cards; 390 EIA aggregate checks | The 80 selected record-window instances, their later availability, 702 transition cells, and 1,593 resolution budgets |
| `clinical_review_flags` | Only study identifiers, version numbers, dates, review flags and aggregate diagnostics | The 14 excluded versions in 11 studies, with archived source hashes and official source URLs; diagnostics cover all 300 studies |
| `gem` | Exact parser, source manifest, source notices and expected aggregate outputs | Same-vintage conformance, constituent clocks, start-year coverage, and source-scope sensitivities after the original provider files are supplied |
| `eia_raw_replay` | Original workbook parser, official EIA URLs/hashes, and the standalone frozen comparison ledger | Optional workbook-to-ledger replay of 22 original workbooks and 44,862 classifications when the exact EIA files are supplied |

## Run

Use Python 3.12 and the pinned predictive dependencies in
`predictive/requirements.txt`. The other self-contained calculation modules use
the Python standard library. The GEM parser additionally requires `lxml`.

```sh
python run_all.py
```

This command performs the self-contained replays and checks. It writes results
to each module's `outputs` directory. It does not fetch data or contact an
external service. The GEM module requires the two exact provider workbooks
specified by `gem/source_manifest.json`:

```sh
python run_all.py --gem-raw-dir /path/to/provider_workbooks
```

The original workbooks and record-level GEM projections are not redistributed.
Use the frozen publisher-repository locators and hashes, because a current
download may have a different release. The parser refuses bytes that do not
match the historical SHA-256 values.

## Results reproduced

The restored sensitivity replay preserves the UK four-release counts of 103
matched projects, 85 complete date paths, 61 changing paths, 59 endpoint changes,
two entirely hidden changes, and nine direction reversals. For the 220 earlier
EIA event-definition cells, equal-cell known coverage remains 79.5625% versus
97.6525%; their mean width difference is 18.0900 percentage points. These cells
compare information availability for different events.

The paired absolute-loss replay checks all 2,880 stored endpoints. The
technology-stratified MW scenario beats the 100% scenario in all ten historical
windows. Against 50%, it wins five of six three-month windows and two of four
six-month windows. The conditional UK cost/schedule ratios and the 140 scalar
and 40 directional-union checks for planned-enrollment weighting match the
archived output exactly.

The predictive module refits the original models from selected fields. Both
matched logistic regressions use scikit-learn 1.8.0 with `C=1`, the inverse
regularization-strength parameter, its L2 default, `solver='lbfgs'`,
`max_iter=1000`, and `tol=1e-8`. Only eligible training records determine
categorical encodings and standardization of `log(1+MW)`. Training weights are
normalized by their mean. All target plant identifiers are removed from
training, and the two fits differ only in inclusion of baseline status. No
target-based retuning occurs. Parameter documentation is available at
<https://scikit-learn.org/1.8/modules/generated/sklearn.linear_model.LogisticRegression.html>.

The refitted predictions and all ten predictive output tables match the
archived bytes in the recorded execution environment. That comparison includes
the common-window chronology summaries: a 60-day additional metadata margin
leaves nine eligible target windows and excludes 716 training-row instances.
HTTP Last-Modified is a chronology-screening proxy, not evidence of first
publication. The `public_release` field in the historical stage-envelope
reference table is a preserved archive-era marker.

For information recovery, the largest-MW quarter selects 80 of 290 initially
unresolved record-window instances across 26 windows. Three selected instances
have known labels at lag three. Equal-window means are 1.054914 percentage
points for ideal successful narrowing, 0.032651 for later-known selected
weight, and 0.021426 for its uniform-random selection expectation. The output
`selected_recheck_instances.csv` exposes each selection. Later registry
availability does not establish successful recovery of an earlier label.

## Evidence and reuse boundaries

This package distinguishes selected-field replays, aggregate-input calculations,
and raw-source parsing. In particular, the R12 coverage comparison starts from
archived group-level counts; it is not a fresh ingestion of all earlier EIA
workbooks. The predictive panel contains already normalized source outcomes.
The GEM parser was rerun against the original workbook bytes during preparation,
but users need those provider files for their own raw-source replay.

The observations remain repeated registry records and overlapping windows.
Formal binary completions are logical assignments, not estimated probabilities.
The enrollment weights are initially planned study enrollment, not actual
participants or patient outcomes. Historical aerospace annual-change analogues
are not added to the admitted evidence.

GEM's workbook notices distinguish general CC BY 4.0 material, TransitionZero
records under CC BY-NC 4.0, and records partly or wholly sourced from the
proprietary wiki-solar dataset. See `gem/RIGHTS_AND_ACCESS.md`. No blanket
dataset license is assigned by this module. Source-specific reuse terms
continue to apply. The authors must decide any software or derived-material
license separately.
No pre-existing license for the recovered R16 code is asserted here.

The provenance directory gives original and adapted code hashes and reversible
patches. The clinical flag files contain no raw study payloads, staff contacts,
private storage locators, or credentials. The frozen expected tables are
separate from calculation inputs and are used to check the regenerated results.

Source attribution: U.S. Energy Information Administration, EIA-860M; UK
Cabinet Office/Infrastructure and Projects Authority annual departmental
Government Major Projects Portfolio data; ClinicalTrials.gov historical study
records; and Global Energy Monitor with the source-specific contributing
providers identified above. Source locators and hashes accompany the relevant
modules. These public-source attributions do not assign a license to the
research code.

