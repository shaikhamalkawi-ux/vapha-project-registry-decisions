#!/usr/bin/env python3
"""Compare a completed replay with the frozen archived predictive outputs."""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd

p = argparse.ArgumentParser()
p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
a = p.parse_args()
comparisons = []
for expected in sorted((a.root / "expected").glob("*")):
    if expected.name == "r15_prediction_ledger.csv.gz":
        continue  # Checked against refitted predictions inside replay.py.
    actual = a.root / "outputs" / expected.name
    x, y = pd.read_csv(expected), pd.read_csv(actual)
    assert x.shape == y.shape and list(x) == list(y), expected.name
    record = dict(file=expected.name, rows=len(x), columns=len(x.columns),
                  exact_bytes=expected.read_bytes() == actual.read_bytes(),
                  max_abs_diff=0.0, numeric_values=0,
                  tolerance_abs=1e-7, tolerance_rel=1e-9)
    for column in x:
        if pd.api.types.is_numeric_dtype(x[column]):
            u, v = x[column].to_numpy(float), y[column].to_numpy(float)
            assert np.array_equal(np.isnan(u), np.isnan(v)), (expected.name, column)
            good = ~np.isnan(u)
            assert np.allclose(u[good], v[good], atol=1e-7, rtol=1e-9), (expected.name, column)
            record["numeric_values"] += int(good.sum())
            difference = float(np.max(np.abs(u[good] - v[good]))) if good.any() else 0.0
            record["max_abs_diff"] = max(record["max_abs_diff"], difference)
        else:
            assert x[column].fillna("<NA>").equals(y[column].fillna("<NA>")), (expected.name, column)
    comparisons.append(record)
result = dict(status="PASS", comparisons=comparisons,
              total_numeric_values=sum(r["numeric_values"] for r in comparisons),
              input_units=14954,
              method="Refit from archived selected fields with the pinned original environment; no target tuning")
(a.root / "outputs/replay_parity.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
