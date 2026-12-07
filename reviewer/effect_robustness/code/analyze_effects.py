#!/usr/bin/env python3
"""R51-SR1 exact arithmetic audit; public transcription of the frozen R51-SR1 protocol.

The input labels are admitted historical evidence, not observations re-extracted
by this script. Counts and MW are separate estimands. No inferential sampling
model, outcome recoding, imputation, or threshold selection is performed.
All scientific arithmetic uses fractions; decimal export is presentation only.
"""
from __future__ import annotations

import csv
import hashlib
import gzip
import json
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "inputs"
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
EXPECTED_PROTOCOL_SHA = "a4ecbf0a03f78c2877ff45d032506887e49d4e5a59a6dc702226d209987dd6e1"
METRICS = ("count", "MW")
REFS = {"all3": (0, 1, 3), "pair": (1, 3)}
LABELS = ("P", "N", "U")
HALF = F(1, 2)
CHECKS = Counter()


def sha(path):
    data = Path(path).read_bytes()
    if str(path).endswith(".gz"):
        data = gzip.decompress(data)
    return hashlib.sha256(data).hexdigest()


def check(ok, name, detail=""):
    if not ok:
        raise AssertionError(f"{name}: {detail}")
    CHECKS[name] += 1


def read_csv(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, mode="rt", newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def write_csv(name, rows, fields=None):
    rows = list(rows)
    if fields is None:
        fields = list(dict.fromkeys(k for row in rows for k in row))
    with (OUT / name).open("w", newline="", encoding="utf-8") as stream:
        w = csv.DictWriter(stream, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def dec(x, places=12):
    return f"{float(x):.{places}f}"


def exact_display(row, name, value, scale=1):
    row[name + "_exact"] = str(value)
    row[name + "_decimal"] = dec(value * scale)


def frac_mean(values):
    return sum(values, F(0)) / len(values) if values else None


def quantile_type7(values, p):
    if not values:
        return None
    a = sorted(values)
    pos = (len(a) - 1) * p
    lo = pos.numerator // pos.denominator
    if lo == len(a) - 1:
        return a[lo]
    return a[lo] + (pos - lo) * (a[lo + 1] - a[lo])


def state(bounds, threshold):
    lower, upper = bounds
    return "A" if lower >= threshold else "B" if upper < threshold else "U"


def merge_pieces(pieces, keep_side=True):
    """Union of (lo, hi] intervals; keep common certified side if requested."""
    out = []
    for lo, hi, side in sorted(pieces, key=lambda z: (z[0], z[1], z[2])):
        if hi <= lo:
            continue
        if out and lo <= out[-1][1] and (not keep_side or side == out[-1][2]):
            out[-1] = (out[-1][0], max(hi, out[-1][1]), out[-1][2])
        else:
            out.append((lo, hi, side if keep_side else "union"))
    return out


def geometry(bounds, reference):
    """Exact partition, independent of the supplied analytic endpoint code."""
    cuts = sorted({F(0), F(1), *(x for interval in bounds for x in interval)})
    cells = {"common": [], "loss": [], "opposite": []}
    old_lags = REFS[reference]
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        old = [state(bounds[j], hi) for j in old_lags]
        if len(set(old)) == 1 and old[0] != "U":
            cells["common"].append((lo, hi, old[0]))
            new = state(bounds[2], hi)
            if new == "U":
                cells["loss"].append((lo, hi, old[0]))
            elif new != old[0]:
                cells["opposite"].append((lo, hi, old[0]))
    result = {k: merge_pieces(v) for k, v in cells.items()}
    for kind in ("common", "loss", "opposite"):
        result[kind + "_length"] = sum((hi - lo for lo, hi, _ in result[kind]), F(0))
    old50 = [state(bounds[j], HALF) for j in old_lags]
    result["common50"] = len(set(old50)) == 1 and old50[0] != "U"
    result["loss50"] = result["common50"] and state(bounds[2], HALF) == "U"
    result["opposite50"] = result["common50"] and state(bounds[2], HALF) not in (old50[0], "U")
    check(all(state(b, F(0)) == "A" for b in bounds), "zero_threshold_equality")
    # An algebraically different two-component cross-check of the partition.
    min_lower = min(bounds[j][0] for j in old_lags)
    max_upper = max(bounds[j][1] for j in old_lags)
    l2, u2 = bounds[2]
    analytic_loss = max(F(0), min(min_lower, u2) - l2) + max(F(0), u2 - max(max_upper, l2))
    analytic_opposite = max(F(0), min_lower - u2) + max(F(0), l2 - max_upper)
    check(result["loss_length"] == analytic_loss, "partition_loss_analytic")
    check(result["opposite_length"] == analytic_opposite, "partition_opposite_analytic")
    return result


def summarize(paths, reference, scope, stratum, value, metric):
    chosen = paths if metric == "combined_equal_path" else [p for p in paths if p["metric"] == metric]
    losses = [p["geometry"][reference]["loss_length"] for p in chosen]
    commons = [p["geometry"][reference]["common_length"] for p in chosen]
    affected = [x for x in losses if x > 0]
    total = sum(losses, F(0))
    row = dict(scope=scope, reference=reference, stratum=stratum, value=value, metric=metric,
               paths=len(chosen), cohorts=len({p["cohort"] for p in chosen}),
               affected_paths=len(affected), opposite_paths=sum(p["geometry"][reference]["opposite_length"] > 0 for p in chosen),
               common50=sum(p["geometry"][reference]["common50"] for p in chosen),
               loss50=sum(p["geometry"][reference]["loss50"] for p in chosen),
               opposite50=sum(p["geometry"][reference]["opposite50"] for p in chosen))
    row["retained50"] = row["common50"] - row["loss50"] - row["opposite50"]
    measures = {
        "affected_fraction": F(len(affected), len(chosen)) if chosen else None,
        "mean_loss": frac_mean(losses), "total_path_domain_loss": total,
        "mean_common_domain": frac_mean(commons),
        "affected_mean_loss": frac_mean(affected),
        "affected_median_loss": quantile_type7(affected, HALF),
        "affected_q1_loss": quantile_type7(affected, F(1, 4)),
        "affected_q3_loss": quantile_type7(affected, F(3, 4)),
        "affected_min_loss": min(affected) if affected else None,
        "affected_max_loss": max(affected) if affected else None,
        "top1_share": max(losses) / total if total else None,
        "top3_share": sum(sorted(losses, reverse=True)[:3], F(0)) / total if total else None,
        "loss_over_common_pooled": total / sum(commons, F(0)) if sum(commons, F(0)) else None,
    }
    for name, number in measures.items():
        if number is None:
            row[name + "_exact"] = ""
            row[name + "_pct_or_pp"] = ""
        else:
            row[name + "_exact"] = str(number)
            row[name + "_pct_or_pp"] = dec(100 * number)
    return row


def path_from_records(cohort, metric, records, meta, scope="original", category="all"):
    weights = [F(1) if metric == "count" else r["mw"] for r in records]
    denom = sum(weights, F(0))
    if not records or denom <= 0:
        return None
    totals = []
    for lag in range(4):
        mass = {label: sum((w for r, w in zip(records, weights) if r["labels"][lag] == label), F(0)) for label in LABELS}
        totals.append(mass)
        check(sum(mass.values(), F(0)) == denom, "aggregate_partition")
    bounds = [(m["P"] / denom, (m["P"] + m["U"]) / denom) for m in totals]
    return dict(cohort=cohort, metric=metric, scope=scope, category=category, denominator=denom,
                N=len(records), W=sum((r["mw"] for r in records), F(0)), totals=totals,
                bounds=bounds, geometry={ref: geometry(bounds, ref) for ref in REFS}, **meta[cohort])


def path_row(p, reference):
    g = p["geometry"][reference]
    row = {k: p[k] for k in ("scope", "category", "cohort", "metric", "baseline", "horizon", "lag2_month", "lag3_month", "time_block", "N")}
    row.update(reference=reference, baseline_MW_exact=str(p["W"]), denominator_exact=str(p["denominator"]))
    for lag in range(4):
        l, u = p["bounds"][lag]
        row.update({f"L{lag}_exact": str(l), f"U{lag}_exact": str(u), f"L{lag}_pct": dec(100*l), f"U{lag}_pct": dec(100*u),
                    f"unknown{lag}_exact": str(p["totals"][lag]["U"]), f"width{lag}_pp": dec(100*(u-l)),
                    f"decision{lag}_at50": state((l,u), HALF)})
    for kind in ("common", "loss", "opposite"):
        row[kind + "_length_exact"] = str(g[kind + "_length"])
        row[kind + "_length_pp"] = dec(100 * g[kind + "_length"])
        row[kind + "50"] = g[kind + "50"]
    ratio = g["loss_length"] / g["common_length"] if g["common_length"] else None
    row["loss_over_common_exact"] = str(ratio) if ratio is not None else ""
    row["loss_over_common_pct"] = dec(100*ratio) if ratio is not None else ""
    numerator = g["loss_length"] * p["denominator"]
    row["equivalent_numerator_width_exact"] = str(numerator)
    row["equivalent_numerator_width_decimal"] = dec(numerator)
    row["numerator_unit"] = "generator-count scale" if p["metric"] == "count" else "baseline-MW scale; not lost capacity"
    return row


def save_json(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    check(sha(ROOT / "protocol/analysis_protocol_public.json") == EXPECTED_PROTOCOL_SHA, "protocol_unchanged")
    input_manifest = json.loads((ROOT / "provenance/public_input_manifest.json").read_text())
    for entry in input_manifest["files"]:
        check(sha(ROOT / entry["path"]) == entry["uncompressed_sha256"], "public_input_hash", entry["path"])
    # Read the exact committed ledger sources; source hashes are independently fixed here.
    inputs = {
        "primary": (INPUT / "eia_ledger.csv.gz", "e1918a1c7b19d43966c50e30794e59d617120f5d732e1bacf8f55435d7790b9b"),
        "intermediate": (INPUT / "eia_intermediate_ledger.csv.gz", "1535b6bc4bf53f92c73679f6783e16d5a11143aac03ddc57d66ad59223030133"),
    }
    records = defaultdict(dict)
    raw_rows = Counter()
    meta = {}
    for source, (filename, expected_sha) in inputs.items():
        check(sha(filename) == expected_sha, "ledger_hash", source)
        for row in read_csv(filename):
            c = row["cohort"]
            key = (row["plant_id"], row["generator_id"])
            lag = int(row["lag"])
            raw_rows[source] += 1
            check(lag in ((0,1,3) if source == "primary" else (2,)), "source_lag")
            check(row["label"] in LABELS, "label_alphabet")
            fixed = (row["baseline"], int(row["horizon"]), F(row["baseline_mw"]), row["technology"], row["baseline_row"])
            check(fixed[2] >= 0, "nonnegative_baseline_weight")
            if key not in records[c]:
                records[c][key] = dict(fixed=fixed, labels={}, months={}, key=key, mw=fixed[2], technology=fixed[3])
            r = records[c][key]
            check(r["fixed"] == fixed, "fixed_baseline_fields")
            check(lag not in r["labels"], "unique_cohort_key_lag")
            r["labels"][lag] = row["label"]
            r["months"][lag] = row["ascertainment"]
    check(len(records) == 26, "cohort_count")
    check(raw_rows == {"primary":44862, "intermediate":14954}, "input_row_counts")
    for c, keyed in sorted(records.items()):
        all_records = list(keyed.values())
        for r in all_records:
            check(set(r["labels"]) == {0,1,2,3}, "four_readout_key_match")
        r0 = all_records[0]
        for r in all_records:
            check(r["months"] == r0["months"], "cohort_readout_dates")
        baseline, horizon, _, _, _ = r0["fixed"]
        meta[c] = dict(baseline=baseline, baseline_year=baseline[:4], horizon=horizon,
                       lag2_month=r0["months"][2], lag3_month=r0["months"][3],
                       time_block="early_lag3_before_2026-01" if r0["months"][3] < "2026-01" else "later_lag3_from_2026-01")

    original = []
    for c in sorted(records):
        for metric in METRICS:
            p = path_from_records(c, metric, list(records[c].values()), meta)
            check(p is not None, "nonempty_primary_metric")
            original.append(p)
    by_key = {(p["cohort"],p["metric"]):p for p in original}

    # Exact reconciliation against three separately archived aggregate interfaces.
    cards = [r for r in json.loads(gzip.decompress((INPUT / "primary_cards.json.gz").read_bytes())) if r["source"] == "EIA-860M"]
    check(len(cards) == 156, "frozen_card_count")
    for r in cards:
        p = by_key[(r["cohort"],r["metric"])]; lag = int(r["lag"])
        expected = {"P":p["totals"][lag]["P"], "Q":p["totals"][lag]["N"], "M":p["totals"][lag]["U"], "W":p["denominator"], "L":p["bounds"][lag][0], "U":p["bounds"][lag][1]}
        for field, value in expected.items():
            check(F(r[field]) == value, "primary_card_field_exact", f"{r['id']}/{field}")
        CHECKS["primary_cards_exact"] += 1
    for r in read_csv(INPUT / "vintage_bounds.csv.gz"):
        for metric in METRICS:
            p = by_key[(r["cohort"],metric)]; lag = int(r["lag"])
            suffix = "" if metric == "count" else "_MW"
            for archived, label in (("P","P"),("Q","N"),("M","U")):
                check(F(r[archived+suffix]) == p["totals"][lag][label], "baseline_aggregate_exact")
    archive_geometry = read_csv(INPUT / "metric_threshold_geometry.csv.gz")
    for r in archive_geometry:
        p = by_key[(r["cohort"],r["metric"])]
        for lag in range(4):
            for i, field in enumerate((f"L{lag}",f"U{lag}")):
                check(F(r[field]) == p["bounds"][lag][i], "four_readout_archived_endpoint_exact")
        for reference in REFS:
            g = p["geometry"][reference]
            for kind in ("common","loss","opposite"):
                check(F(r[reference+"_"+kind]) == g[kind+"_length"], "archived_geometry_exact")
                check((r[reference+"_"+kind+"50"] == "True") == g[kind+"50"], "archived_threshold50_exact")

    write_csv("path_magnitude.csv", (path_row(p,ref) for p in original for ref in REFS))
    intervals = []
    for p in original:
        for ref in REFS:
            for kind in ("common","loss","opposite"):
                for index,(lo,hi,side) in enumerate(p["geometry"][ref][kind],1):
                    distance = max(lo-HALF, HALF-hi, F(0))
                    intervals.append(dict(cohort=p["cohort"],metric=p["metric"],reference=ref,kind=kind,component=index,
                                          original_common_side=side,lower_exact=str(lo),upper_exact=str(hi),
                                          lower_pct=dec(lo*100),upper_pct=dec(hi*100),width_exact=str(hi-lo),width_pp=dec((hi-lo)*100),
                                          convention="(lower, upper]",contains50=lo<HALF<=hi,
                                          distance_infimum_to50_pp=dec(100*distance)))
    write_csv("threshold_intervals.csv",intervals)
    summaries = [summarize(original,ref,"original","all","all",metric) for ref in REFS for metric in (*METRICS,"combined_equal_path")]
    write_csv("magnitude_summary.csv",summaries)

    union_rows = []
    for ref in REFS:
        for metric in (*METRICS,"combined_equal_path"):
            chosen = original if metric == "combined_equal_path" else [p for p in original if p["metric"] == metric]
            pieces = [(lo,hi,side) for p in chosen for lo,hi,side in p["geometry"][ref]["loss"]]
            for i,(lo,hi,_) in enumerate(merge_pieces(pieces,keep_side=False),1):
                union_rows.append(dict(reference=ref,metric=metric,component=i,lower_exact=str(lo),upper_exact=str(hi),
                                       lower_pct=dec(100*lo),upper_pct=dec(100*hi),width_exact=str(hi-lo),width_pp=dec(100*(hi-lo)),
                                       convention="(lower, upper]",interpretation="geometric union; not incidence or probability"))
    write_csv("lost_domain_union.csv",union_rows)

    targets = sorted({F(i,20) for i in range(21)} | {F(259,500),F(14,25)})
    grid_rows=[]
    for t in targets:
        for ref, old_lags in REFS.items():
            for metric in (*METRICS,"combined_equal_path"):
                chosen=original if metric == "combined_equal_path" else [p for p in original if p["metric"]==metric]
                counts=Counter()
                for p in chosen:
                    old=[state(p["bounds"][j],t) for j in old_lags]
                    new=state(p["bounds"][2],t)
                    common=len(set(old))==1 and old[0]!="U"
                    counts["common"]+=common
                    counts["loss"]+=common and new=="U"
                    counts["opposite"]+=common and new not in ("U",old[0])
                    counts["retained"]+=common and new==old[0]
                grid_rows.append(dict(threshold_exact=str(t),threshold_pct=dec(100*t),
                                      target_basis="prespecified mechanical grid" if t*20==int(t*20) else "pre-existing retrospective illustration",
                                      reference=ref,metric=metric,paths=len(chosen),**counts))
    write_csv("threshold_grid.csv",grid_rows)

    # All specified strata, without effect-driven exclusions.
    stratified=[]
    for field in ("horizon","baseline_year","lag2_month","time_block"):
        for value in sorted({p[field] for p in original}):
            subset=[p for p in original if p[field]==value]
            for ref in REFS:
                for metric in (*METRICS,"combined_equal_path"):
                    stratified.append(summarize(subset,ref,"original",field,value,metric))
    write_csv("stratified_summary.csv",stratified)
    horizon_complements=[]
    for horizon in sorted({p["horizon"] for p in original}):
        for role in ("held_horizon","complement"):
            chosen=[p for p in original if (p["horizon"]==horizon)==(role=="held_horizon")]
            for ref in REFS:
                for metric in (*METRICS,"combined_equal_path"):
                    horizon_complements.append(summarize(chosen,ref,"original",role,horizon,metric))
    write_csv("horizon_group_complements.csv",horizon_complements)

    cohort_keys={c:set(keyed) for c,keyed in records.items()}
    early_cohorts=[c for c in records if meta[c]["time_block"].startswith("early")]
    later_cohorts=[c for c in records if meta[c]["time_block"].startswith("later")]
    early_keys=set().union(*(cohort_keys[c] for c in early_cohorts))
    later_keys=set().union(*(cohort_keys[c] for c in later_cohorts))
    overlap_rows=[]
    def add_overlap(dimension,a,b,ka,kb):
        overlap_rows.append(dict(dimension=dimension,group_a=a,group_b=b,unique_a=len(ka),unique_b=len(kb),shared=len(ka&kb),
                                 union=len(ka|kb),shared_fraction_a=dec(F(len(ka&kb),len(ka))) if ka else "",
                                 shared_fraction_b=dec(F(len(ka&kb),len(kb))) if kb else ""))
    add_overlap("time","lag3_before_2026-01","lag3_from_2026-01",early_keys,later_keys)
    horizon_keys={h:set().union(*(cohort_keys[c] for c in records if meta[c]["horizon"]==h)) for h in {p["horizon"] for p in original}}
    for a,b in combinations(sorted(horizon_keys),2):
        add_overlap("horizon",a,b,horizon_keys[a],horizon_keys[b])
    write_csv("identity_overlap_summary.csv",overlap_rows)

    purged_records={c:[r for key,r in records[c].items() if key not in early_keys] for c in sorted(later_cohorts)}
    purged=[]; purge_support=[]
    for c, subset in purged_records.items():
        original_n=len(records[c]); original_w=sum((r["mw"] for r in records[c].values()),F(0))
        remaining_w=sum((r["mw"] for r in subset),F(0))
        purge_support.append(dict(cohort=c,original_n=original_n,remaining_n=len(subset),removed_n=original_n-len(subset),
                                  original_MW_exact=str(original_w),remaining_MW_exact=str(remaining_w),removed_MW_exact=str(original_w-remaining_w),
                                  empty_count=len(subset)==0,zero_MW=remaining_w==0))
        for metric in METRICS:
            p=path_from_records(c,metric,subset,meta,scope="identity_purged_later")
            if p is not None: purged.append(p)
    write_csv("identity_purged_support.csv",purge_support)
    write_csv("identity_purged_paths.csv",(path_row(p,ref) for p in purged for ref in REFS))
    write_csv("identity_purged_summary.csv",(summarize(purged,ref,"identity_purged_later","all","all",metric) for ref in REFS for metric in (*METRICS,"combined_equal_path")))

    technologies=sorted({r["technology"] for keyed in records.values() for r in keyed.values()})
    technology_paths=[]; technology_support=[]
    for technology in technologies:
        for mode in ("technology_only","leave_one_technology_out"):
            for c in sorted(records):
                subset=[r for r in records[c].values() if (r["technology"]==technology)==(mode=="technology_only")]
                w=sum((r["mw"] for r in subset),F(0))
                technology_support.append(dict(mode=mode,technology=technology,cohort=c,N=len(subset),MW_exact=str(w),
                                               excluded_count_empty=not subset,excluded_MW_zero=w==0))
                for metric in METRICS:
                    p=path_from_records(c,metric,subset,meta,scope=mode,category=technology)
                    if p is not None: technology_paths.append(p)
    write_csv("technology_support.csv",technology_support)
    write_csv("technology_paths.csv",(path_row(p,ref) for p in technology_paths for ref in REFS))
    technology_summary=[]
    for technology in technologies:
        for mode in ("technology_only","leave_one_technology_out"):
            subset=[p for p in technology_paths if p["scope"]==mode and p["category"]==technology]
            for ref in REFS:
                for metric in (*METRICS,"combined_equal_path"):
                    technology_summary.append(summarize(subset,ref,mode,"technology",technology,metric))
    write_csv("technology_summary.csv",technology_summary)

    # Public replay sufficient statistics: no raw plant/generator identifiers.
    grouped=defaultdict(lambda:[0,F(0)])
    for scope,cohorts in (("original",{c:list(r.values()) for c,r in records.items()}),("identity_purged_later",purged_records)):
        for c,subset in cohorts.items():
            for r in subset:
                trajectory="".join(r["labels"][lag] for lag in range(4))
                key=(scope,c,r["technology"],trajectory)
                grouped[key][0]+=1; grouped[key][1]+=r["mw"]
    group_rows=[dict(scope=scope,cohort=c,technology=tech,trajectory=traj,n=n,total_baseline_MW_exact=str(mw),**meta[c])
                for (scope,c,tech,traj),(n,mw) in sorted(grouped.items())]
    write_csv("four_readout_groups.csv",group_rows)

    transition=defaultdict(lambda:[0,F(0)])
    excursions=defaultdict(lambda:[0,F(0)])
    off_records=[]
    for c,keyed in records.items():
        for key,r in keyed.items():
            for a,b in ((1,2),(2,3)):
                k=(c,r["technology"],f"{a}->{b}",r["labels"][a],r["labels"][b])
                transition[k][0]+=1; transition[k][1]+=r["mw"]
            y1,y2,y3=[r["labels"][j] for j in (1,2,3)]
            if y2 not in (y1,y3):
                category="return_excursion" if y1==y3 else "third_state"
                k=(c,r["technology"],y1+y2+y3,category)
                excursions[k][0]+=1; excursions[k][1]+=r["mw"]
                off_records.append((c,key,r,category))
    write_csv("label_transitions.csv",(dict(cohort=c,technology=tech,gap=gap,from_label=a,to_label=b,changed=a!=b,instances=n,baseline_MW_exact=str(w),baseline_MW_decimal=dec(w))
                                       for (c,tech,gap,a,b),(n,w) in sorted(transition.items())))
    write_csv("off_endpoint_excursions.csv",(dict(cohort=c,technology=tech,triplet=traj,category=cat,instances=n,baseline_MW_exact=str(w),baseline_MW_decimal=dec(w),lag2_month=meta[c]["lag2_month"])
                                             for (c,tech,traj,cat),(n,w) in sorted(excursions.items())))
    archived_reach={r["cohort"]:r for r in read_csv(INPUT/"cohort_reachability.csv.gz")}
    reach_rows=[]
    for c,keyed in sorted(records.items()):
        vals=list(keyed.values()); old=archived_reach[c]
        values={"N":F(len(vals)),"W_MW":sum((r["mw"] for r in vals),F(0)),
                "endpoint_edits":F(sum(r["labels"][1]!=r["labels"][3] for r in vals)),
                "edits_1_2":F(sum(r["labels"][1]!=r["labels"][2] for r in vals)),
                "edits_2_3":F(sum(r["labels"][2]!=r["labels"][3] for r in vals))}
        for category in ("return_excursion","third_state"):
            off=[r for cc,_,r,cat in off_records if cc==c and cat==category]
            values[category]=F(len(off)); values[category+"_MW"]=sum((r["mw"] for r in off),F(0))
        for field,x in values.items(): check(F(old[field])==x,"archived_record_transition_exact",f"{c}/{field}")
        reach_rows.append(dict(cohort=c,**{k:str(v) for k,v in values.items()}))
    write_csv("record_transition_reconciliation.csv",reach_rows)

    # Identity-level quantities are published only as aggregate counts/ranges.
    identity_weights=defaultdict(list)
    for c,keyed in records.items():
        for key,r in keyed.items(): identity_weights[key].append(r["mw"])
    off_identity_weights=defaultdict(list)
    for _,key,r,_ in off_records: off_identity_weights[key].append(r["mw"])
    def exposure_summary(weights, instances):
        return dict(cohort_record_instances=instances,distinct_generator_keys=len(weights),
                    repeated_instance_MW_exact=str(sum((sum(ws,F(0)) for ws in weights.values()),F(0))),
                    distinct_key_sum_min_baseline_MW_exact=str(sum((min(ws) for ws in weights.values()),F(0))),
                    distinct_key_sum_max_baseline_MW_exact=str(sum((max(ws) for ws in weights.values()),F(0))),
                    distinct_keys_with_baseline_weight_variation=sum(min(ws)!=max(ws) for ws in weights.values()),
                    interpretation="Repeated cohort appearances and baseline weights; neither national unique installed capacity nor lost capacity.")
    exposure={"all_records":exposure_summary(identity_weights,sum(len(r) for r in records.values())),
              "off_endpoint_records":exposure_summary(off_identity_weights,len(off_records)),
              "time_block_counts":{"early_cohorts":len(early_cohorts),"later_cohorts":len(later_cohorts),
                                   "unique_early":len(early_keys),"unique_later":len(later_keys),"shared":len(early_keys&later_keys),"later_not_early":len(later_keys-early_keys)},
              "technology_categories":technologies}
    save_json("exposure_summary.json",exposure)

    # Coverage values come from the separately reproduced compact endpoint model.
    coverage=read_csv(INPUT/"model_loss_coverage.csv.gz")
    coverage_summary=[]
    for ref in REFS:
        for metric in (*METRICS,"combined_equal_path"):
            chosen=[r for r in coverage if r["reference"]==ref and (metric=="combined_equal_path" or r["metric"]==metric)]
            actual=[F(r["actual_loss_exact"]) for r in chosen]; missed=[F(r["missed_loss_exact"]) for r in chosen]
            for r in chosen:
                check(F(r["actual_loss_exact"])==by_key[(r["cohort"],r["metric"])]["geometry"][ref]["loss_length"],"coverage_actual_loss_exact")
            total_actual=sum(actual,F(0));total_missed=sum(missed,F(0));pos=[x for x in missed if x>0]
            coverage_summary.append(dict(reference=ref,metric=metric,paths=len(chosen),missed_paths=len(pos),
                                         mean_missed_pp=dec(100*frac_mean(missed)),affected_mean_missed_pp=dec(100*frac_mean(pos)) if pos else "",
                                         missed_fraction_of_actual_loss_pct=dec(100*total_missed/total_actual) if total_actual else "",
                                         source="Archived endpoint-model enumeration, independently replayed in reference_replay; actual loss independently rebuilt here."))
    write_csv("model_loss_magnitude.csv",coverage_summary)

    reference_qa=json.loads((ROOT/"reference_replay/replayed_QA.json").read_text())
    check(reference_qa["status"]=="PASS","compact_reference_replay")
    for ref in REFS:
        summary=next(s for s in summaries if s["reference"]==ref and s["metric"]=="combined_equal_path")
        check(summary["affected_paths"]==reference_qa["summary"][ref]["loss_paths"],"reference_loss_path_count")
        check(summary["common50"]==reference_qa["summary"][ref]["common50"],"reference_common50")
    source_hashes={str(p.relative_to(ROOT)):sha(p) for p in sorted(INPUT.rglob("*")) if p.is_file()}
    qa={"status":"PASS","protocol_sha256":EXPECTED_PROTOCOL_SHA,"code_sha256":sha(Path(__file__)),
        "primary_scope":"Exact arithmetic from admitted frozen labels and weights; no raw workbook extraction or independent field validation.",
        "counts":{"cohorts":len(records),"metric_paths":len(original),"primary_rows":raw_rows["primary"],"intermediate_rows":raw_rows["intermediate"],
                  "four_readout_label_instances":sum(raw_rows.values()),"baseline_instances":sum(len(v) for v in records.values()),
                  "technologies":len(technologies),"original_aggregate_groups":sum(r["scope"]=="original" for r in group_rows),
                  "identity_purged_aggregate_groups":sum(r["scope"]=="identity_purged_later" for r in group_rows)},
        "checks":dict(CHECKS),"source_sha256":source_hashes,"compact_replay_qa_sha256":sha(ROOT/"reference_replay/replayed_QA.json"),
        "quantile_definition":"Type7: x[floor((n-1)p)] + fractional_part((n-1)p) * difference to next ordered value.",
        "point_zero":"All defined nonnegative-ratio intervals certify A at threshold0; this singleton has zero domain length.",
        "scope_limit":"All new summaries descriptive; shared generator identities, monthly sources and horizons preclude independent-cohort sampling claims."}
    save_json("analysis_qa.json",qa)
    output_manifest=[{"path":str(p.relative_to(ROOT)),"bytes":p.stat().st_size,"sha256":sha(p)} for p in sorted(OUT.iterdir()) if p.is_file() and p.name!="output_manifest.json"]
    save_json("output_manifest.json",output_manifest)
    print(json.dumps({"status":"PASS","counts":qa["counts"],"summaries":summaries,"exposure":exposure},indent=2))


if __name__ == "__main__":
    main()
