# Documentary reconciliation — selected calculation code

Exact original annual EIA audit scripts (`e1/`) and nested-hull check (`verify_nested.py`) are provided as code-only companions to the pinned earlier public evidence archive, commit `46478afa2266427d620be2fd62f3912813dec5f2`. Annual sources: https://www.eia.gov/electricity/data/eia860/ ; monthly sources: https://www.eia.gov/electricity/data/eia860m/ .

The annual audit requires the separately authorized exact case list and annual ZIPs. Install lxml, run `python e1/audit_annual.py INPUT_DIR OUTPUT_DIR`, `python e1/check_followup.py INPUT_DIR OUTPUT_DIR PINNED_ZIP`, and `python e1/verify_exact_rows.py INPUT_DIR OUTPUT_DIR`. The nested-hull script requires the three separately authorized frozen derived CSV inputs named in its source; `python verify_nested.py EVIDENCE_DIR OUTPUT_DIR`. A GitHub-generated ZIP need not match the original pinned archive packaging hash; do not bypass the hash check.

No case list, correspondence, agency-specific identity mappings, row extracts, source binaries or derived evidence tables are included here. These modules cannot be used to replay the frozen documentary case without authorized inputs. No new crosswalk, physical event verification or independent external validation is claimed.
