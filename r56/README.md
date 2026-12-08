# R56 — Conditional evidence-retention sensitivity

Derived-ledger sensitivity of the R55 author-review candidate. No new raw workbook extraction or independent outcome verification is asserted. Input files are those already publicly released at commit `4816994fbc9f07471074a7c28bccd579747936cd`; the checker enforces all five SHA-256 hashes.

Run from the repository root:

```sh
python r56/audit_retention.py reviewer r56_replay
```

Python standard library only. The run writes exact readout-level fractions, reason and transition summaries, threshold comparisons, retained source ages, and QA. Compare `policy_summary.csv`, `known_to_unresolved.csv`, `retained_age.csv` and `QA.json` with the published reference outputs.

The `current` rule uses each admitted report; `absent_only` conditionally retains the last still-applicable label only when the current record is marked absent (any present unresolved observation supersedes it); `all_U_stress` is a deliberately permissive diagnostic, not recommended admission. Three original lags and all four observed lags are compared on the same 26 fixed cohorts. No future information, new identities, or new weights are used. The 59,816 archived classifications are not independent observations. The retained historical statements do not establish actual operation or their continued applicability. Reasons are existing parser dispositions, not inferred causes. Retention narrows bounds conditionally, not evidence of accuracy or institutional benefit.

Results: capacity width widening 18/26 versus 8/26; count 16/26 versus 4/26. Persistent count/MW opposition 12/26 versus 13/26, with two at the illustrative 50% target under either rule. All 52 final 50% decisions agree between current and absence-only policies. Adding lag two changes none of the 14,954 terminal absence-only labels but refreshes 29 retained source dates. The original current-report results remain unchanged. All counts describe repeated cohort instances or paths rather than distinct physical project outcomes or failure probabilities.

Source: US EIA Preliminary Monthly Electric Generator Inventory (EIA-860M), https://www.eia.gov/electricity/data/eia860m/. Earlier data provenance and reuse notices remain in the pinned reviewer package. No new license or archival DOI is asserted.
