#!/usr/bin/env python3
"""Run archived evidence replays locally; no network requests are made."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

root = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument("--gem-raw-dir", type=Path)
a = p.parse_args()

for module in ("restored", "predictive", "information_recovery"):
    manifest = json.loads((root / module / "input_manifest.json").read_text())
    for row in manifest["files"]:
        file = root / module / row["path"]
        assert hashlib.sha256(file.read_bytes()).hexdigest() == row["sha256"], file

def run(relative, *args):
    subprocess.run([sys.executable, str(root / relative), *map(str, args)], check=True)

run("restored/code/replay.py")
run("predictive/code/replay.py")
run("predictive/code/verify_outputs.py")
run("information_recovery/code/build.py")
run("information_recovery/code/verify.py")
run("information_recovery/code/verify_recheck.py")
run("clinical_review_flags/verify.py")
if a.gem_raw_dir is not None:
    run("gem/code/build.py", "--raw-dir", a.gem_raw_dir.resolve())
    run("gem/code/verify_outputs.py")
else:
    print("GEM raw-source replay requires --gem-raw-dir with the two exact provider workbooks; no source file was fetched.")
print("All requested archived-evidence replays completed.")

