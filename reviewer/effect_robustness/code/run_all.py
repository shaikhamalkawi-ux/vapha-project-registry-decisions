#!/usr/bin/env python3
"""Rebuild all effect/robustness tables with Python standard library only."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(script, log):
    proc = subprocess.run([sys.executable, str(script)], cwd=ROOT,
                          capture_output=True, text=True)
    (ROOT / log).write_text(proc.stdout + proc.stderr, encoding="utf-8")
    if proc.returncode:
        raise RuntimeError(f"{script.name} failed; see {log}")


def main():
    inputs = json.loads((ROOT / "provenance/public_input_manifest.json").read_text())
    for entry in inputs["files"]:
        if sha(ROOT / entry["path"]) != entry["compressed_sha256"]:
            raise ValueError("Compressed input hash mismatch: " + entry["path"])
    run(ROOT / "reference_replay/replay_s20.py", "reference_replay_execution.txt")
    run(ROOT / "code/analyze_effects.py", "analysis_execution.json")
    parity = []
    for expected in sorted((ROOT / "expected_results").iterdir()):
        if not expected.is_file():
            continue
        actual = ROOT / "results" / expected.name
        same = actual.read_bytes() == expected.read_bytes()
        parity.append(dict(file=expected.name, bytes=actual.stat().st_size,
                           sha256=sha(actual), byte_identical=same))
        if not same:
            raise AssertionError("Computed table differs: " + expected.name)
    qa = dict(status="PASS", scope="Independent clean-directory arithmetic replay from admitted EIA labels; no raw workbook re-extraction.",
              gzip_input_hashes_checked=len(inputs["files"]),
              byte_identical_result_files=len(parity), parity=parity,
              arithmetic_qa_sha256=sha(ROOT / "results/analysis_qa.json"),
              compact_reference_qa_sha256=sha(ROOT / "reference_replay/replayed_QA.json"))
    (ROOT / "fresh_run_qa.json").write_text(json.dumps(qa, indent=2) + "\n")
    print(json.dumps({k:v for k,v in qa.items() if k!="parity"}, indent=2))


if __name__ == "__main__":
    main()
