#!/usr/bin/env python3
"""Verify the five retained follow-up sources without coding a new outcome.

Requires the package's requirements-extraction.txt (pdfplumber==0.11.9).
All paths are resolved relative to this script, so the archive is portable.
The output contains re-extracted native fields and documentary text checks.
The frozen review ledger, rather than a prose classifier, records interpretation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import pdfplumber


BASE = Path(__file__).resolve().parent


def normalize(value: str | None) -> str:
    """Normalize PDF line wrapping only; retain currency, labels and year form."""
    return " ".join((value or "").split())


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive_file(relative: str) -> Path:
    path = (BASE / relative).resolve()
    require(path.is_relative_to(BASE), f"Nonportable source path: {relative}")
    require(path.is_file(), f"Missing source file: {relative}")
    return path


def extract_unique_row(path: Path, page_number: int, field_names: list[str],
                       id_column: int, identifier: str) -> dict[str, str]:
    with pdfplumber.open(path) as pdf:
        page = pdf.pages[page_number - 1]
        matches = [
            row
            for table in page.extract_tables()
            for row in table
            if len(row) == len(field_names)
            and normalize(row[id_column]) == identifier
        ]
    require(len(matches) == 1,
            f"Expected one {identifier} row in {path.name} p{page_number}; "
            f"found {len(matches)}")
    return dict(zip(field_names, map(normalize, matches[0])))


def verify() -> dict:
    manifest = json.loads((BASE / "manifest.json").read_text())
    expected = json.loads((BASE / manifest["verification_expected"]).read_text())
    sources = manifest["sources"]
    require(len(sources) == 5, "The follow-up archive must retain exactly five PDFs.")
    require(len({item["file"] for item in sources}) == 5, "Duplicate source filenames.")

    source_checks = []
    for item in sources:
        path = archive_file(item["file"])
        require(digest(path) == item["sha256"], f"SHA256 mismatch: {path.name}")
        require(path.stat().st_size == item["size_bytes"], f"Size mismatch: {path.name}")
        with pdfplumber.open(path) as pdf:
            require(len(pdf.pages) == item["pages"], f"Page count mismatch: {path.name}")
        source_checks.append({"source_file": item["file"], "sha256": item["sha256"],
                              "size_bytes": item["size_bytes"], "pages": item["pages"],
                              "status": "PASS"})

    ledger_path = archive_file(manifest["source_review_ledger"])
    require(digest(ledger_path) == manifest["source_review_ledger_sha256"],
            "Frozen source-review ledger hash mismatch.")

    quarterly_rows = []
    for item in expected["quarterly_rows"]:
        extracted = extract_unique_row(
            archive_file(item["source_file"]), item["source_page"],
            expected["quarterly_native_fields"], 1, "1191")
        require(extracted == item["native_fields"],
                f"Native PARS1191 fields differ: {item['source_file']}")
        quarterly_rows.append({"source_file": item["source_file"],
                               "source_page": item["source_page"],
                               "native_fields": extracted})
    require(len(quarterly_rows) == 3, "Expected three quarterly native rows.")

    dashboard = expected["dashboard_row"]
    dashboard_fields = extract_unique_row(
        archive_file(dashboard["source_file"]), dashboard["source_page"],
        expected["dashboard_native_fields"], 2, "18-E-001-01-03")
    require(dashboard_fields == dashboard["native_fields"],
            "Native November dashboard fields differ.")

    text_results = []
    for item in expected["text_checks"]:
        with pdfplumber.open(archive_file(item["source_file"])) as pdf:
            page_text = normalize(pdf.pages[item["source_page"] - 1].extract_text())
        for fragment in item["required_substrings"]:
            require(normalize(fragment) in page_text,
                    f"Text anchor absent: {item['check_id']} in {item['source_file']}")
        text_results.append({"check_id": item["check_id"],
                             "source_file": item["source_file"],
                             "source_page": item["source_page"], "status": "PASS"})

    return {
        "status": "PASS",
        "pdfplumber_version": pdfplumber.__version__,
        "pdf_hash_size_page_checks": source_checks,
        "quarterly_native_rows_checked": 3,
        "quarterly_native_fields_checked": 33,
        "quarterly_rows": quarterly_rows,
        "dashboard_native_rows_checked": 1,
        "dashboard_native_fields_checked": 7,
        "dashboard_row": {"source_file": dashboard["source_file"],
                          "source_page": dashboard["source_page"],
                          "native_fields": dashboard_fields},
        "text_anchor_checks": text_results,
        "frozen_source_review_ledger_hash": manifest["source_review_ledger_sha256"],
        "automatic_project_outcome_coding": False,
        "core_five_report_audit_modified": False,
        "interpretation": (
            "Native fields and contextual text match the preserved sources. "
            "Documentary interpretation remains in the frozen source-review ledger. "
            "These checks do not produce an unqualified metric-1 outcome."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="Verify all preserved source fields (also the default).")
    parser.add_argument("--output", type=Path,
                        help="Optional JSON output path, including extracted native fields.")
    args = parser.parse_args()
    try:
        result = verify()
    except (OSError, ValueError, KeyError, IndexError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n")
    print("PASS: 5 PDF hashes/sizes/page counts; 3 quarterly rows / 33 native fields; "
          "1 dashboard row / 7 native fields; 6 text-anchor checks; "
          "frozen review-ledger hash. No automatic outcome coding or core change.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
