# Released data dictionary

`data/card_aggregates.csv`: card is a local identifier; group and metric distinguish count and baseline nameplate MW; path/cohort identify the reporting baseline and horizon; order is lag 0, 1 or 3; P, Q, M and W are positive, negative, unresolved and total fixed baseline weights (exact rational strings, W=P+Q+M); n is cohort count. Other fields retain source, support, event, threshold, clock and unit. The fraction P/(W-M) is conditional on resolved cases, not the fixed-cohort percentage.

`data/aerospace_weights.csv`: one coded row per 2026 project; count=1; original_lcc and original_development are original estimated then-year USD millions; cancellation_hold marks the canceled project. Project codes can be linked to the public report.

`data/aerospace_labels.csv`: P=positive reported milestone shift of at least h months, Q=below h, U=unresolved. Original, Roman-target and approved-anchor qualifications and literal display-date control are distinct scenarios. The 2026 report is the only admitted aerospace source.

`expected/`: frozen derived reference results for the seven replay outputs. `frozen_SHA256SUMS.txt` binds inputs and reference outputs. `replay.py` regenerates results; it does not use the expected values as inputs to the calculations.
