"""Reproduce the fixed December-2022 H6 temporal-transfer case.

Default: replay the included source fields. Optional --raw-dir re-extracts
the four official workbooks after verifying their protocol SHA-256 hashes.
Standard library only. No network calls, fitting, or threshold selection.
"""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
from datetime import datetime, timezone
import argparse, csv, gzip, hashlib, itertools, json
from source_parser import dateindex, read_workbook, classify, decision

ROOT = Path(__file__).resolve().parents[1]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")

def csvout(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

def decimal(x, digits=9):
    return f"{float(x):.{digits}f}"

def pct(x):
    return decimal(x * 100)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path)
    args = ap.parse_args()
    protocol_path = ROOT / "protocol/temporal_transfer_protocol.json"
    protocol = json.loads(protocol_path.read_text())
    fields_path = ROOT / "inputs/temporal_source_fields.json.gz"
    file_vintage = dict(zip(
        ["december_generator2022.xlsx", "june_generator2023.xlsx", "july_generator2023.xlsx", "september_generator2023.xlsx"],
        ["2022-12", "2023-06", "2023-07", "2023-09"]))
    if args.raw_dir:
        source_fields = {"extracted_utc": datetime.now(timezone.utc).isoformat(),
                         "protocol_sha256": sha(protocol_path), "workbooks": []}
        for source in protocol["sources"]:
            path = args.raw_dir / source["filename"]
            assert sha(path) == source["sha256"], ("Source hash mismatch", path)
            data, schema = read_workbook(path)
            rows = []
            for key, records in sorted(data.items()):
                for record in records:
                    r = dict(record)
                    r["weight"] = str(r["weight"]) if r["weight"] is not None else None
                    rows.append(dict(plant_id=key[0], generator_id=key[1], **r))
            source_fields["workbooks"].append(dict(
                vintage=file_vintage[source["filename"]], source=source,
                sheet_audit=schema, source_fields=rows))
        # Lossless gzip with fixed mtime keeps the included input modest.
        encoded = (json.dumps(source_fields, separators=(",", ":")) + "\n").encode("utf-8")
        fields_path.write_bytes(gzip.compress(encoded, compresslevel=9, mtime=0))
    fields_bytes = gzip.decompress(fields_path.read_bytes())
    source_fields = json.loads(fields_bytes)
    assert source_fields["protocol_sha256"] == sha(protocol_path)
    data = {}; manifest = []
    for workbook in source_fields["workbooks"]:
        d = {}
        for r0 in workbook["source_fields"]:
            r = dict(r0)
            key = (r.pop("plant_id"), r.pop("generator_id"))
            r["weight"] = F(r["weight"]) if r["weight"] is not None else None
            d.setdefault(key, []).append(r)
        data[workbook["vintage"]] = d
        manifest.append(dict(vintage=workbook["vintage"], **workbook["source"],
                             key_count=len(d), duplicate_key_count=sum(len(v)>1 for v in d.values()),
                             sheet_audit=workbook["sheet_audit"]))
    s, h = dateindex(2022, 12), dateindex(2023, 6)
    baseline = {k:v[0] for k,v in data["2022-12"].items()
                if len(v)==1 and v[0]["sheet"]=="Planned" and v[0]["month"] is not None
                and s < v[0]["month"] <= h and v[0]["weight"] is not None
                and v[0]["weight"] >= 0}
    n = len(baseline); W = sum((r["weight"] for r in baseline.values()), F(0))
    assert n > 0 and W > 0
    weights = {k:r["weight"] for k,r in baseline.items()}
    states = {}; bounds_by = {}; ledger = []; bounds = []; contrasts = []; transitions = []
    checks = []
    for lag, vintage in [(0,"2023-06"),(1,"2023-07"),(3,"2023-09")]:
        a = h + lag; labels = {}
        for key, b in sorted(baseline.items()):
            matches = data[vintage].get(key, [])
            lab, reason = classify(b, matches, s, h, a)
            if not b["technology"] or (len(matches)==1 and not matches[0]["technology"]):
                lab, reason = "U", "technology_missing"
            labels[key] = lab
            end = matches[0] if len(matches)==1 else {}
            ledger.append(dict(cohort="2022-12_H6", baseline="2022-12", horizon=6,
                lag=lag, ascertainment=vintage, plant_id=key[0], generator_id=key[1],
                technology=b["technology"], baseline_mw=str(weights[key]),
                baseline_raw_mw=b["raw_mw"], baseline_row=b["row"],
                baseline_planned_month_index=b["month"], label=lab, reason=reason,
                endpoint_matches=len(matches), endpoint_sheet=end.get("sheet", ""),
                endpoint_row=end.get("row", ""), endpoint_month_index=end.get("month", ""),
                endpoint_technology=end.get("technology", "")))
        states[lag] = labels; bpair = {}
        for metric in ("count", "MW"):
            w = {k:F(1) if metric=="count" else weights[k] for k in baseline}
            total = sum(w.values(), F(0)); p = sum((w[k] for k,v in labels.items() if v=="P"), F(0))
            m = sum((w[k] for k,v in labels.items() if v=="U"), F(0))
            L, U = p/total, (p+m)/total
            bpair[metric] = (L,U)
            bounds.append(dict(cohort="2022-12_H6", lag=lag, vintage=vintage, metric=metric,
                P=str(p), N=str(total-p-m), U=str(m), total=str(total),
                lower_exact=str(L), upper_exact=str(U), lower_pct=pct(L), upper_pct=pct(U),
                width_pp=pct(U-L), decision_at_50pct=decision(L,U,F(1,2))))
        bounds_by[lag] = bpair
        coeff = {k:weights[k]/W - F(1,n) for k in baseline}
        known = sum((coeff[k] for k,l in labels.items() if l=="P"), F(0))
        unknown = [coeff[k] for k,l in labels.items() if l=="U"]
        lo = known + sum((min(F(0),c) for c in unknown), F(0))
        hi = known + sum((max(F(0),c) for c in unknown), F(0))
        for lower, target in [(True,lo),(False,hi)]:
            positives = [k for k,l in labels.items() if l=="P" or l=="U" and
                         (coeff[k]<0 if lower else coeff[k]>0)]
            observed = sum((weights[k] for k in positives),F(0))/W - F(len(positives),n)
            assert observed == target
            checks.append(dict(lag=lag, extremum="lower" if lower else "upper",
                               constructed_exact=str(observed), target_exact=str(target), status="PASS"))
        contrasts.append(dict(cohort="2022-12_H6", lag=lag, vintage=vintage,
            shared_difference="MW fraction minus count fraction", lower_exact=str(lo),upper_exact=str(hi),
            lower_pp=pct(lo), upper_pp=pct(hi),
            sign="POSITIVE" if lo>0 else "NEGATIVE" if hi<0 else "NOT_DETERMINED"))
    for a,b in [(0,1),(1,3),(0,3)]:
        for la,lb in itertools.product("PNU",repeat=2):
            ks=[k for k in baseline if states[a][k]==la and states[b][k]==lb]
            transitions.append(dict(from_lag=a,to_lag=b,from_label=la,to_label=lb,
                                    count=len(ks),baseline_mw=str(sum((weights[k] for k in ks),F(0)))))
        assert sum(r["count"] for r in transitions if (r["from_lag"],r["to_lag"])==(a,b))==n
        assert sum((F(r["baseline_mw"]) for r in transitions if (r["from_lag"],r["to_lag"])==(a,b)),F(0))==W
    opposition = []
    for direction, lower, upper in [
        ("COUNT_BELOW_MW_AT_OR_ABOVE", max(b["count"][1] for b in bounds_by.values()), min(b["MW"][0] for b in bounds_by.values())),
        ("MW_BELOW_COUNT_AT_OR_ABOVE", max(b["MW"][1] for b in bounds_by.values()), min(b["count"][0] for b in bounds_by.values()))]:
        opposition.append(dict(direction=direction, lower_exclusive_exact=str(lower),
            upper_inclusive_exact=str(upper), lower_exclusive_pct=pct(lower), upper_inclusive_pct=pct(upper),
            nonempty=lower<upper, length_pp=pct(max(F(0),upper-lower))))
    reference = list(csv.DictReader((ROOT/"inputs/reference_panel_keys.csv").open()))
    reference_keys = {(r["plant_id"],r["generator_id"]) for r in reference}
    overlap = set(baseline) & reference_keys
    summary = dict(protocol_id=protocol["protocol_id"], cohort="2022-12_H6", N=n,
        baseline_MW=str(W), baseline_MW_decimal=decimal(W,1), classifications=len(ledger),
        readout_label_counts={str(l):dict(Counter(states[l].values())) for l in states},
        readout_reasons={str(l):dict(Counter(r["reason"] for r in ledger if r["lag"]==l)) for l in states},
        stable_opposition_at_all_three_readouts=opposition,
        reference_panel_key_count=len(reference_keys), overlapping_generator_keys=len(overlap),
        overlapping_generator_MW=str(sum((weights[k] for k in overlap),F(0))),
        interpretation="Retrospective temporal transfer within EIA, preserving cohort and classifier. No independent physical validation or prospective holdout claim.")
    out=ROOT/"outputs"
    for name,rows in [("temporal_ledger",ledger),("temporal_bounds",bounds),
                      ("temporal_joint_contrasts",contrasts),("temporal_transitions",transitions)]:
        csvout(out/(name+".csv"),rows)
    dump(out/"temporal_summary.json",summary)
    dump(out/"temporal_source_manifest.json",manifest)
    dump(out/"temporal_qa.json",dict(status="PASS",protocol_sha256=sha(protocol_path),
        source_fields_sha256=hashlib.sha256(fields_bytes).hexdigest(),
        source_fields_gzip_sha256=sha(fields_path), source_fields_gzip_mtime=0,
        records=len(ledger), marginal_bounds=6,
        sharp_contrasts=3, sharp_witness_checks=checks, transition_conservation="PASS",
        baseline_technology_missing=sum(not r["technology"] for r in baseline.values()),
        scope="Executable consistency and exact arithmetic; not independent human validation."))
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    main()
