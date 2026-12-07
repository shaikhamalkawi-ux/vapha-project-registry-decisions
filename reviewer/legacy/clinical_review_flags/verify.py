#!/usr/bin/env python3
"""Check the internal reconciliation of the whitelisted clinical flag inputs."""
from pathlib import Path
from collections import Counter
import json
root = Path(__file__).resolve().parent
flags = json.loads((root / "review_not_passed_flags.json").read_text())
history = json.loads((root / "selected_history_clock_fields.json").read_text())
diagnostics = json.loads((root / "archived_review_diagnostics_300.json").read_text())
sources = json.loads((root / "source_trace.json").read_text())
assert len(flags) == 14 and len(history) == 161 and len(diagnostics) == 300 and len(sources) == 11
assert sorted((r["nct_id"], r["version"]) for r in flags) == sorted((r["nct_id"], r["version"]) for r in history if r["reviewNotPassed"])
counts = Counter(r["nct_id"] for r in flags)
assert {r["nct_id"]: int(r["review_failed"]) for r in diagnostics if int(r["review_failed"])} == dict(counts)
assert sum(int(r["versions"]) for r in diagnostics) == 1889
assert Counter(r["cohort"] for r in flags) == {"2019-01": 5, "2022-01": 9}
for row in sources:
    assert row["review_not_passed_versions"] == counts[row["nct_id"]]
    assert row["history_versions"] == sum(r["nct_id"] == row["nct_id"] for r in history)
    assert row["source_url"].startswith("https://clinicaltrials.gov/api/int/studies/")
print(json.dumps(dict(status="PASS", flags=14, flagged_studies=11, whitelisted_history_rows=161, pilot_studies=300, pilot_versions=1889)))

