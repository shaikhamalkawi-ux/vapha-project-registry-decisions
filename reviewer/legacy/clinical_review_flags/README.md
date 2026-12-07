# Archived clinical review flags

`review_not_passed_flags.json` records the 14 `reviewNotPassed` versions in the
original 300-study pilot. The 14 flags occur in 11 studies. During preparation,
each of those 11 archived trial ZIPs and its `history.json` member were matched
to the source hashes stored in the original R20 acquisition records; the number
of flags per study was then checked against the complete 300-study diagnostics.

`selected_history_clock_fields.json` retains only 161 history-entry rows from
those 11 studies: study identifier, cohort, version, history date, flag and
unposted-event count. The history date is a source history field; it must not be
substituted for a verified public posting date. `source_trace.json` supplies the
archive and history hashes, official source URL and original acquisition time.
`archived_review_diagnostics_300.json` preserves the aggregate counts for the
entire pilot.

The absence of a study from the 14-flag list follows the original R20 diagnostic
audit, rather than a new reread of all 300 raw histories in this release. The
whitelisted files contain no staff contacts or full raw study payloads. The
parent clinical replay joins the flags to its 1,889 selected historical field
records, filters them before the public-clock choice, and reconstructs the
pilot results.

