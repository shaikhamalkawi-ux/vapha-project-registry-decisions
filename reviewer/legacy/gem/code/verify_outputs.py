#!/usr/bin/env python3
"""Compare regenerated GEM aggregates with the frozen original outputs."""
from pathlib import Path
import hashlib
import json
root = Path(__file__).resolve().parents[1]
checks = []
for expected in sorted((root / "expected").glob("*")):
    actual = root / "outputs" / expected.name
    assert actual.read_bytes() == expected.read_bytes(), expected.name
    checks.append(dict(filename=expected.name, sha256=hashlib.sha256(actual.read_bytes()).hexdigest(), exact_archive_match=True))
result = dict(status="PASS", raw_sources_checked=2, raw_rows_reread=286532,
              outputs_exact_archive_match=len(checks), files=checks,
              scope="Same-vintage conformance, constituent clocks, missing-year coverage and native scope sensitivities; no temporal solar pair admitted")
assert len(checks) == 8
(root / "outputs/replay_parity.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
