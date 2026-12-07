#!/usr/bin/env python3
"""Run the separate DOE oracle and compare all generated audit bytes.

Run from the reproduction archive root:
    python tests/verify_independent.py

Only the Python standard library is required. Temporary outputs are removed
automatically; the source files and frozen expected outputs are not modified.
"""

from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile


def main():
    tests_dir = Path(__file__).resolve().parent
    archive = tests_dir.parent
    generated_files = [
        "independent_oracle_results.json",
        "independent_oracle_cards.csv",
        "independent_oracle_ledger.csv",
    ]
    with tempfile.TemporaryDirectory(prefix="r54_independent_") as work:
        output = Path(work)
        subprocess.run(
            [sys.executable, str(tests_dir / "independent_doe_oracle.py"),
             "--source", str(archive / "data/original_source_rows.csv"),
             "--compare-root", str(archive), "--out", str(output)],
            check=True,
        )
        matches = []
        for filename in generated_files:
            regenerated = (output / filename).read_bytes()
            frozen = (tests_dir / "frozen" / filename).read_bytes()
            if regenerated != frozen:
                raise AssertionError(f"Frozen independent audit differs: {filename}")
            matches.append({"file": filename,
                            "sha256": hashlib.sha256(regenerated).hexdigest()})
        results = json.loads((output / "independent_oracle_results.json").read_text())
        if results["status"] != "PASS" or results["separate_root_replay_comparison"]["status"] != "PASS":
            raise AssertionError("Independent verification status is not PASS")
    print(json.dumps({"status": "PASS", "frozen_files_byte_identical": len(matches),
                      "files": matches,
                      "comparison": results["separate_root_replay_comparison"]}, indent=2))


if __name__ == "__main__":
    main()
