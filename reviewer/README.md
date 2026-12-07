# R51-SR1 reviewer evidence

The package is organized around the electricity analysis, the institutional aerospace case, and secondary transfer/sensitivity controls. Start with [SOURCE_TO_CLAIM.md](SOURCE_TO_CLAIM.md); detailed commands and output files are in its CSV companion.

## Reproduce

From the repository root, use Python 3.12:

```sh
python -m pip install -r reviewer/requirements.txt
python reviewer/reproduce.py
```

The script verifies the release file manifest, executes the self-contained modules, checks regenerated tables against archived references, and writes `reviewer/REPLAY_QA.json` and per-module logs. The numerical libraries are pinned to the tested environment. No network request is made during calculation. To run the standard-library modules without fitting the archived predictive models:

```sh
python reviewer/reproduce.py --core-only
```

For the optional GEM source replay, obtain the exact authorized workbooks listed in `legacy/gem/source_manifest.json` and run:

```sh
python reviewer/reproduce.py --gem-raw-dir /path/to/provider_workbooks
```

The optional original EIA ingestion is separately documented in `legacy/eia_raw_replay/README.md`. The new temporal-transfer module can also parse the four original EIA workbooks using its documented raw-directory option. Default execution uses the supplied selected-field projection. The original provider bytes are identified by hashes; current downloads may differ from historical releases.

## What the release establishes

Replays distinguish original-source fields, normalized label ledgers, and aggregate inputs. Expected results are identified separately. The package enables independent inspection and rerunning of the stated calculations; it does not claim an external institutional evaluation, independent outcome validation or first public availability of historical snapshots. The 296,506 mathematical assertions use synthetic finite cases, not additional field experiments.

GEM complete source files remain at the providers under their recorded terms; no row-level GEM projection or clinical contact payload is included. [Source rights](../SOURCE_RIGHTS_AND_SCOPE.md) records these boundaries and attribution. The preserved clinical acquisition-manifest discrepancy remains visible. The historical 2024/2025 aerospace longitudinal source gate remains unclosed and those results are excluded.

## Archived interfaces

The root HTML application retains 156 electricity cards and aerospace scenarios. `adapter/` provides the archived 266-card interface, baseline control and automated test code/reference logs. Browser tests are not part of the default command and are explicitly labeled archived. No human usability or institutional decision benefit is inferred from computational agreement.
