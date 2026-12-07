#!/usr/bin/env python3
"""Expose the 80 selected archived record-window instances and check replay parity."""
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
import csv
import gzip
import hashlib
import json

root = Path(__file__).resolve().parents[1]
for item in json.loads((root / "input_manifest.json").read_text())["files"]:
    assert hashlib.sha256((root / item["path"]).read_bytes()).hexdigest() == item["sha256"]
parity = []
for expected in sorted((root / "expected").glob("*")):
    actual = root / "outputs" / expected.name
    assert actual.read_bytes() == expected.read_bytes(), expected.name
    parity.append(dict(file=expected.name, sha256=hashlib.sha256(actual.read_bytes()).hexdigest(), exact_archive_match=True))

with gzip.open(root / "inputs/eia_readout.csv.gz", "rt") as f:
    rows = list(csv.DictReader(f))
cells = defaultdict(dict)
for r in rows:
    cells[r["start"], r["h"]].setdefault(r["key"], {})[r["lag"]] = r
selected = []
summaries = []
for (start, horizon), records in sorted(cells.items()):
    total = sum((F(v["0"]["mw"]) for v in records.values()), F(0))
    candidates = sorted(((key, v) for key, v in records.items() if v["0"]["y"] == ""),
                        key=lambda x: (-F(x[1]["0"]["mw"]), x[0]))
    if not candidates:
        continue
    k = (len(candidates) + 3) // 4
    chosen = candidates[:k]
    ideal = sum((F(v["0"]["mw"]) for key, v in chosen), F(0))
    observed = sum((F(v["0"]["mw"]) for key, v in chosen if v["3"]["y"] != ""), F(0))
    all_later_known = sum((F(v["0"]["mw"]) for key, v in candidates if v["3"]["y"] != ""), F(0))
    random_expected = F(k, len(candidates)) * all_later_known
    summaries.append(dict(start=start, horizon=horizon, initial_unknown=len(candidates), selected=k,
                          later_known=sum(v["3"]["y"] != "" for key, v in chosen),
                          ideal_pp=100*ideal/total, observed_pp=100*observed/total,
                          random_expected_pp=100*random_expected/total))
    for rank, (key, v) in enumerate(chosen, 1):
        selected.append(dict(start=start, horizon_months=horizon, key=key,
                             baseline_mw=v["0"]["mw"], initial_unknown_n=len(candidates),
                             review_budget=k, selection_rank=rank,
                             initial_ascertainment=v["0"]["ascertain"],
                             later_ascertainment=v["3"]["ascertain"],
                             later_label=v["3"]["y"] or "U", later_known=v["3"]["y"] != ""))
assert len(summaries) == 26
assert sum(r["initial_unknown"] for r in summaries) == 290
assert len(selected) == 80
assert sum(r["later_known"] for r in selected) == 3
with (root / "outputs/selected_recheck_instances.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(selected[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(selected)
means = {key: sum((r[key] for r in summaries), F(0)) / len(summaries)
         for key in ("ideal_pp", "observed_pp", "random_expected_pp")}
for key, display in (("ideal_pp", "1.055"), ("observed_pp", "0.033"), ("random_expected_pp", "0.021")):
    assert abs(means[key] - F(display)) < F(5, 10000), (key, means[key])
result = dict(status="PASS", exact_archived_outputs=parity, windows=26,
              initial_unknown_record_window_instances=290, selected_record_window_instances=80,
              selected_later_known_instances=3,
              equal_window_mean_pp={k: float(v) for k, v in means.items()},
              exact_equal_window_mean_fractions={k: str(v) for k, v in means.items()},
              selection_rule="ceil(one quarter of initially unknown identities), descending fixed baseline MW then identifier",
              scope="Later registry availability is observed; successful recovery of the earlier label is not established")
(root / "outputs/recheck_replay_qa.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
