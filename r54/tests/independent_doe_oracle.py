#!/usr/bin/env python3
"""Independent exact-completion check for the R54 DOE retrospective audit.

The policy-case reviewer transcribed and visually checked source rows.  This
program independently maps their verbatim codes, constructs cohorts, enumerates
all unknown-label assignments, and verifies analytic endpoints and minima.  It
does not independently extract the PDFs and must not be described as doing so.

No non-standard Python dependencies are required.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path


QUARTERS = ["FY2024_Q4", "FY2025_Q1", "FY2025_Q2", "FY2025_Q3", "FY2025_Q4"]
EXPECTED_SOURCE = {
    "FY2024_Q4": (17, 17, "Actual"),
    "FY2025_Q1": (13, 12, "Forecast"),
    "FY2025_Q2": (14, 11, "Forecast"),
    "FY2025_Q3": (14, 12, "Forecast"),
    "FY2025_Q4": (18, 14, "Actual"),
}
POLICY_TARGET = Fraction(9, 10)


def money(value: str) -> int:
    return int(value.replace(",", "").strip())


def mapping(label: str) -> tuple[str, bool, int]:
    forecast = label.endswith(" (F)")
    base = label[:-4] if forecast else label
    if base not in {"Yes", "No", "No-Cost", "No-Scope"}:
        raise ValueError(f"Unrecognized source success label: {label!r}")
    official = int(base == "Yes")
    state = "?" if forecast else ("+" if official else "-")
    return state, forecast, official


def conflict(row: dict[str, str]) -> str:
    label = row["success_label"].replace(" (F)", "")
    baseline, latest = money(row["cd2_tpc"]), money(row["latest_tpc"])
    if baseline <= 0:
        return "nonpositive_cd2_tpc"
    if label == "Yes" and 10 * latest > 11 * baseline:
        return "Yes_but_latest_tpc_exceeds_110pct_cd2"
    if label == "No-Cost" and 10 * latest <= 11 * baseline:
        return "No-Cost_but_latest_tpc_within_110pct_cd2"
    return ""


def ratio(value: Fraction | None) -> str:
    return "undefined" if value is None else str(value)


def decision(lower: Fraction, upper: Fraction) -> str:
    if lower >= POLICY_TARGET:
        return "at_or_above"
    if upper < POLICY_TARGET:
        return "below"
    return "unresolved"


def enumeration_minimum(known: int, unknown_weights: list[int], total: int, side: str):
    """Enumerate record sets, not a sorted-weight solution or closed formula."""
    for size in range(len(unknown_weights) + 1):
        for indices in itertools.combinations(range(len(unknown_weights)), size):
            resolved = sum(unknown_weights[k] for k in indices)
            if side == "positive":
                supported = Fraction(known + resolved, total) >= POLICY_TARGET
            else:
                supported = Fraction(known + sum(unknown_weights) - resolved, total) < POLICY_TARGET
            if supported:
                return size
    return None


def evaluate(entries: list[dict], label: str) -> dict:
    states = [r["state"] for r in entries]
    weights = [r["baseline_cost"] for r in entries]
    assert entries and all(w > 0 for w in weights), label
    n = len(entries)
    p, q, m = states.count("+"), states.count("-"), states.count("?")
    assert p + q + m == n, label
    total = sum(weights)
    positive_weight = sum(w for s, w in zip(states, weights) if s == "+")
    unknown_indices = [i for i, s in enumerate(states) if s == "?"]
    unknown_weights = [weights[i] for i in unknown_indices]
    unknown_weight = sum(unknown_weights)
    count_values, cost_values, gaps, decisions_joint = set(), set(), set(), set()
    extreme_witnesses = {}

    for bits in itertools.product((0, 1), repeat=m):
        count = Fraction(p + sum(bits), n)
        cost = Fraction(positive_weight + sum(b * w for b, w in zip(bits, unknown_weights)), total)
        count_values.add(count)
        cost_values.add(cost)
        gaps.add(cost - count)
        decisions_joint.add((count >= POLICY_TARGET, cost >= POLICY_TARGET))
        for name, val, compare in [
            ("count_min", count, min), ("count_max", count, max),
            ("cost_min", cost, min), ("cost_max", cost, max),
            ("gap_min", cost-count, min), ("gap_max", cost-count, max),
        ]:
            if name not in extreme_witnesses or compare(extreme_witnesses[name][0], val) == val:
                extreme_witnesses[name] = (val, bits)

    count_bounds = (min(count_values), max(count_values))
    cost_bounds = (min(cost_values), max(cost_values))
    assert count_bounds == (Fraction(p, n), Fraction(p + m, n)), label
    assert cost_bounds == (Fraction(positive_weight, total), Fraction(positive_weight + unknown_weight, total)), label

    count_signs = {x >= POLICY_TARGET for x in count_values}
    count_state = "unresolved" if len(count_signs) == 2 else ("at_or_above" if True in count_signs else "below")
    assert count_state == decision(*count_bounds), label
    assert decision(*cost_bounds) == ("unresolved" if len({x >= POLICY_TARGET for x in cost_values}) == 2 else ("at_or_above" if min(cost_values) >= POLICY_TARGET else "below")), label

    # Check the shared-label gap formula against exhaustive joint completions.
    coefficients = [Fraction(w, total) - Fraction(1, n) for w in weights]
    known_gap = sum((a for a, s in zip(coefficients, states) if s == "+"), Fraction())
    gap_min = known_gap + sum((min(Fraction(), coefficients[i]) for i in unknown_indices), Fraction())
    gap_max = known_gap + sum((max(Fraction(), coefficients[i]) for i in unknown_indices), Fraction())
    assert (gap_min, gap_max) == (min(gaps), max(gaps)), label

    count_kplus = enumeration_minimum(p, [1] * m, n, "positive")
    count_kminus = enumeration_minimum(p, [1] * m, n, "negative")
    required_count = (9 * n + 9) // 10
    formula_plus = max(0, required_count - p)
    formula_minus = max(0, p + m - required_count + 1)
    assert count_kplus == (formula_plus if formula_plus <= m else None), label
    assert count_kminus == (formula_minus if formula_minus <= m else None), label

    cost_kplus = enumeration_minimum(positive_weight, unknown_weights, total, "positive")
    cost_kminus = enumeration_minimum(positive_weight, unknown_weights, total, "negative")
    descending = sorted(unknown_weights, reverse=True)
    partial = [sum(descending[:k]) for k in range(m + 1)]
    sorted_plus = next((k for k, v in enumerate(partial) if Fraction(positive_weight + v, total) >= POLICY_TARGET), None)
    sorted_minus = next((k for k, v in enumerate(partial) if Fraction(positive_weight + unknown_weight - v, total) < POLICY_TARGET), None)
    assert (cost_kplus, cost_kminus) == (sorted_plus, sorted_minus), label

    current_known_point = Fraction(p, p + q) if p + q else None
    if current_known_point is not None:
        assert count_bounds[0] <= current_known_point <= count_bounds[1], label

    carried = [x for x in entries if x["carried"]]
    return {
        "card_id": label,
        "n": n, "positive": p, "negative": q, "unresolved": m,
        "count_lower_exact": ratio(count_bounds[0]),
        "count_upper_exact": ratio(count_bounds[1]),
        "count_lower_pct": float(100 * count_bounds[0]),
        "count_upper_pct": float(100 * count_bounds[1]),
        "count_known_case_exact": ratio(current_known_point),
        "policy_target_exact": "9/10",
        "count_policy_state": count_state,
        "count_k_positive": count_kplus,
        "count_k_negative": count_kminus,
        "baseline_cost_total": total,
        "baseline_cost_positive": positive_weight,
        "baseline_cost_unresolved": unknown_weight,
        "cost_lower_exact": ratio(cost_bounds[0]),
        "cost_upper_exact": ratio(cost_bounds[1]),
        "cost_lower_pct": float(100 * cost_bounds[0]),
        "cost_upper_pct": float(100 * cost_bounds[1]),
        "cost_minus_count_lower_exact": ratio(gap_min),
        "cost_minus_count_upper_exact": ratio(gap_max),
        "cost_minus_count_lower_pp": float(100 * gap_min),
        "cost_minus_count_upper_pp": float(100 * gap_max),
        "cost_target_90_is_illustrative_only": True,
        "cost_state_at_illustrative_90": decision(*cost_bounds),
        "cost_k_positive_illustrative_90": cost_kplus,
        "cost_k_negative_illustrative_90": cost_kminus,
        "completion_assignments_enumerated": 2 ** m,
        "distinct_count_values": len(count_values),
        "distinct_cost_values": len(cost_values),
        "joint_count_cost_sides_at_90": sorted([list(x) for x in decisions_joint]),
        "carried_statement_count": len(carried),
        "carried_known_positive": sum(x["state"] == "+" for x in carried),
        "carried_known_negative": sum(x["state"] == "-" for x in carried),
        "source_age_quarters_max": max(x["source_age_quarters"] for x in entries),
        "witness_unknown_ids": [entries[i]["pars_id"] for i in unknown_indices],
        "extreme_witnesses": {key: {"value": str(value), "bits": list(bits)} for key, (value, bits) in extreme_witnesses.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    archive_root = Path(__file__).resolve().parents[1]
    parser.add_argument("--source", type=Path, default=archive_root / "data/original_source_rows.csv")
    parser.add_argument("--out", type=Path, default=Path.cwd() / "independent_oracle_output")
    parser.add_argument("--compare-root", type=Path, help="Optional separate replay archive to compare, without importing its code.")
    args = parser.parse_args()
    raw = args.source.read_bytes()
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    by_q = {q: {} for q in QUARTERS}
    source_reconstruction, conflicts, checks = [], [], []

    for row in rows:
        quarter, key = row["quarter"], row["pars_id"]
        assert quarter in by_q and key not in by_q[quarter], (quarter, key)
        by_q[quarter][key] = row
        mapped, forecast, official = mapping(row["success_label"])
        assert mapped == row["unqualified_state"], (quarter, key, "state")
        assert forecast == (row["forecast"].lower() == "true"), (quarter, key, "forecast")
        if conflict(row):
            conflicts.append({"quarter": quarter, "pars_id": key, "source_success": row["success_label"],
                              "cd2_tpc": money(row["cd2_tpc"]), "latest_tpc": money(row["latest_tpc"]),
                              "reason": conflict(row), "source_url": row["source_url"]})

    for quarter in QUARTERS:
        n, yes, qualifier = EXPECTED_SOURCE[quarter]
        observed_yes = sum(mapping(r["success_label"])[2] for r in by_q[quarter].values())
        assert (len(by_q[quarter]), observed_yes) == (n, yes), quarter
        source_reconstruction.append({"quarter": quarter, "n": n, "success": yes,
                                      "source_qualifier": qualifier,
                                      "score_exact": str(Fraction(yes, n)),
                                      "score_pct": float(Fraction(100 * yes, n))})
    checks.append("All five source numerator/denominator pairs and verbatim source code mappings reconciled.")

    summaries, ledgers = [], []
    evaluations = {}

    def run_card(cohort_kind: str, baseline: str, reading: str, rule: str, gated: bool):
        base = by_q[baseline]
        present = by_q[reading]
        reading_index = QUARTERS.index(reading)
        entries = []
        for key, base_row in base.items():
            current_row = present.get(key)
            source_row = current_row
            if source_row is None and rule == "latest_available_archive":
                source_row = next((by_q[quarter][key] for quarter in reversed(QUARTERS[:reading_index + 1]) if key in by_q[quarter]), None)
            source_age = 0
            state, gate_reason = "?", "absent_in_current_report"
            if source_row is not None:
                state = mapping(source_row["success_label"])[0]
                gate_reason = "forecast_qualified" if state == "?" else ""
                source_age = reading_index - QUARTERS.index(source_row["quarter"])
                # Same-support comparison requires stable CD-2 reference.
                assert money(source_row["cd2_tpc"]) == money(base_row["cd2_tpc"]), (key, baseline, reading, "CD2 changed")
                if gated and conflict(source_row):
                    state, gate_reason = "?", conflict(source_row)
            entries.append({
                "pars_id": key, "state": state,
                "baseline_cost": money(base_row["cd2_tpc"]),
                "present_current_report": current_row is not None,
                "carried": source_row is not None and current_row is None,
                "source_quarter": source_row["quarter"] if source_row is not None else "",
                "source_age_quarters": source_age,
                "source_label": source_row["success_label"] if source_row is not None else "",
                "gate_reason": gate_reason,
                "source_field_conflict": conflict(source_row) if source_row is not None else "",
            })
        gate = "consistency_gate" if gated else "source_labels"
        card_id = "|".join((cohort_kind, baseline, reading, rule, gate))
        summary = evaluate(entries, card_id)
        summary.update(cohort_kind=cohort_kind, baseline_quarter=baseline, reading_quarter=reading,
                       evidence_rule=rule, source_consistency=gate)
        summaries.append(summary)
        evaluations[(cohort_kind, baseline, reading, rule, gate)] = summary
        for entry in entries:
            ledgers.append({"card_id": card_id, **entry})

    for q in QUARTERS:
        for gated in (False, True):
            run_card("rolling_report_cohort", q, q, "current_snapshot", gated)
    for baseline in QUARTERS:
        for reading in QUARTERS[QUARTERS.index(baseline):]:
            for rule in ("current_snapshot", "latest_available_archive"):
                for gated in (False, True):
                    run_card("fixed_baseline_cohort", baseline, reading, rule, gated)

    # Verify archive containment and its exact provenance explanation, not just narrower widths.
    for baseline in QUARTERS:
        for reading in QUARTERS[QUARTERS.index(baseline):]:
            for gate in ("source_labels", "consistency_gate"):
                snap = evaluations[("fixed_baseline_cohort", baseline, reading, "current_snapshot", gate)]
                arch = evaluations[("fixed_baseline_cohort", baseline, reading, "latest_available_archive", gate)]
                assert Fraction(snap["count_lower_exact"]) <= Fraction(arch["count_lower_exact"]) <= Fraction(arch["count_upper_exact"]) <= Fraction(snap["count_upper_exact"])
                assert arch["positive"] - snap["positive"] == arch["carried_known_positive"]
                assert arch["negative"] - snap["negative"] == arch["carried_known_negative"]
    checks.append("Current-snapshot/archive containment follows exactly from explicitly carried positive/negative source statements.")

    # Real-row boundary tests: supersession is essential; absent rows do not become successes.
    for key in ("1120", "1119"):
        assert [mapping(by_q[q][key]["success_label"])[0] for q in QUARTERS[:3]] == ["+", "?", "+"]
        q1arch = next(x for x in ledgers if x["card_id"] == "fixed_baseline_cohort|FY2024_Q4|FY2025_Q1|latest_available_archive|source_labels" and x["pars_id"] == key)
        assert q1arch["state"] == "?" and not q1arch["carried"]
    assert mapping(by_q["FY2025_Q2"]["1191"]["success_label"])[0] == "?"
    assert "1191" not in by_q["FY2025_Q3"] and "1191" not in by_q["FY2025_Q4"]
    for reading in ("FY2025_Q3", "FY2025_Q4"):
        row = next(x for x in ledgers if x["card_id"] == f"fixed_baseline_cohort|FY2025_Q1|{reading}|latest_available_archive|source_labels" and x["pars_id"] == "1191")
        assert row["state"] == "?" and row["source_quarter"] == "FY2025_Q2"
    checks.append("Real forecast reversions override old known labels, and a disappearing negative forecast remains unresolved.")

    assert {(x["quarter"], x["pars_id"]) for x in conflicts} == {("FY2025_Q4", "1064")}
    original = evaluations[("rolling_report_cohort", "FY2025_Q4", "FY2025_Q4", "current_snapshot", "source_labels")]
    held = evaluations[("rolling_report_cohort", "FY2025_Q4", "FY2025_Q4", "current_snapshot", "consistency_gate")]
    assert (original["positive"], original["negative"], original["unresolved"]) == (14, 4, 0)
    assert (held["positive"], held["negative"], held["unresolved"]) == (13, 4, 1)
    assert original["count_policy_state"] == held["count_policy_state"] == "below"
    checks.append("Project1064 source conflict is preserved and withheld in sensitivity; both treatments remain below the actual 90% target.")

    root_comparison = None
    if args.compare_root is not None:
        def read_csv(relative):
            with (args.compare_root / relative).open(newline="") as handle:
                return list(csv.DictReader(handle))

        normalized = read_csv("data/source_rows.csv")
        assert len(normalized) == len(rows)
        shared_fields = ["quarter", "pars_id", "program", "project_name", "site", "fy_completed", "success_label", "schedule_lt5_label", "schedule_gt5_label", "source_page"]
        for record in normalized:
            raw_record = by_q[record["quarter"]][record["pars_id"]]
            for field in shared_fields:
                assert record[field] == raw_record[field], (record["quarter"], record["pars_id"], field)
            assert record["project_status"] == raw_record["status"]
            assert int(record["cd2_tpc_usd"]) == money(raw_record["cd2_tpc"])
            assert int(record["latest_tpc_usd"]) == money(raw_record["latest_tpc"])

        root_fields = {
            "n": "n", "positive": "positive", "negative": "negative", "unresolved": "unresolved",
            "lower_exact": "count_lower_exact", "upper_exact": "count_upper_exact",
            "positive_resolution_min": "count_k_positive", "negative_resolution_min": "count_k_negative",
        }

        def compare_card(root_card, independent):
            for root_key, our_key in root_fields.items():
                root_val = root_card[root_key]
                ours = independent[our_key]
                if root_key in {"lower_exact", "upper_exact"}:
                    assert Fraction(root_val) == Fraction(ours), (independent["card_id"], root_key)
                else:
                    assert (int(root_val) if root_val else None) == ours, (independent["card_id"], root_key)
            assert root_card["side"].lower() == independent["count_policy_state"], independent["card_id"]

        root_rolling = read_csv("expected/rolling_audit.csv")
        assert len(root_rolling) == len(QUARTERS)
        for record in root_rolling:
            q = record["quarter"]
            compare_card(record, evaluations[("rolling_report_cohort", q, q, "current_snapshot", "source_labels")])
            source = next(x for x in source_reconstruction if x["quarter"] == q)
            assert Fraction(record["official_exact"]) == Fraction(source["score_exact"])
            assert record["header_basis"] == source["source_qualifier"]

        root_fixed = read_csv("expected/fixed_cohort_audit.csv")
        assert len(root_fixed) == 30
        modes = {"current_report": "current_snapshot", "last_observed_archive": "latest_available_archive"}
        for record in root_fixed:
            index = ("fixed_baseline_cohort", record["baseline_quarter"], record["readout_quarter"], modes[record["evidence_mode"]], "source_labels")
            own = evaluations[index]
            compare_card(record, own)
            assert int(record["retained_older_statement_count"]) == own["carried_statement_count"]
            absent = sum(key not in by_q[record["readout_quarter"]] for key in by_q[record["baseline_quarter"]])
            assert int(record["absent_in_current_report"]) == absent

        root_consistency = read_csv("expected/consistency_sensitivity.csv")
        assert len(root_consistency) == len(QUARTERS)
        for record in root_consistency:
            q = record["quarter"]
            compare_card(record, evaluations[("rolling_report_cohort", q, q, "current_snapshot", "consistency_gate")])

        own_ledger = {(x["card_id"], x["pars_id"]): x for x in ledgers}
        root_ledger = read_csv("expected/evidence_ledger.csv")
        assert len(root_ledger) == 450
        for record in root_ledger:
            card_id = "|".join(("fixed_baseline_cohort", record["baseline_quarter"], record["readout_quarter"], modes[record["evidence_mode"]], "source_labels"))
            own = own_ledger[(card_id, record["pars_id"])]
            assert record["state"] == own["state"], (card_id, record["pars_id"], "state")
            assert record["source_label"] == own["source_label"], (card_id, record["pars_id"], "source_label")
            assert record["admitted_source_quarter"] == own["source_quarter"], (card_id, record["pars_id"], "source_quarter")
            assert (record["observed_in_readout"] == "True") == own["present_current_report"]
            assert (record["retained_older_statement"] == "True") == own["carried"]

        root_comparison = {"status": "PASS", "source_rows_compared": len(normalized),
                           "rolling_cards_compared": len(root_rolling), "fixed_cards_compared": len(root_fixed),
                           "consistency_cards_compared": len(root_consistency), "evidence_ledger_rows_compared": len(root_ledger),
                           "scope": "Values compared to separate root replay outputs; no root implementation imported."}
        checks.append("Separate replay source bridge, all exact cards, directional minima, and 450 evidence-ledger rows reconcile.")

    args.out.mkdir(parents=True, exist_ok=True)
    artifact = {
        "status": "PASS",
        "oracle_scope": "Independent mapping, cohort construction, exhaustive binary-completion and subset verification from shared visually checked source CSV; not independent PDF extraction.",
        "source_csv_sha256": hashlib.sha256(raw).hexdigest(),
        "source_rows": len(rows),
        "unique_project_ids": len({r["pars_id"] for r in rows}),
        "report_count": len(QUARTERS),
        "cards_checked": len(summaries),
        "assignment_evaluations_including_repeated_sensitivities": sum(x["completion_assignments_enumerated"] for x in summaries),
        "primary_policy_weight": "Equal project count only; CD-2 weighting is an illustrative exposure sensitivity.",
        "source_reconstruction": source_reconstruction,
        "source_field_conflicts": conflicts,
        "separate_root_replay_comparison": root_comparison,
        "substantive_checks": checks,
        "cards": summaries,
    }
    (args.out / "independent_oracle_results.json").write_text(json.dumps(artifact, indent=2) + "\n")
    csv_fields = [key for key in summaries[0] if key not in {"extreme_witnesses", "witness_unknown_ids", "joint_count_cost_sides_at_90"}]
    with (args.out / "independent_oracle_cards.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=csv_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(summaries)
    with (args.out / "independent_oracle_ledger.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(ledgers[0]))
        writer.writeheader()
        writer.writerows(ledgers)
    print(json.dumps({key: artifact[key] for key in ("status", "source_rows", "unique_project_ids", "report_count", "cards_checked", "assignment_evaluations_including_repeated_sensitivities", "source_csv_sha256", "separate_root_replay_comparison")}, indent=2))
    for item in summaries:
        if item["cohort_kind"] == "rolling_report_cohort" and item["source_consistency"] == "consistency_gate":
            print(item["reading_quarter"], item["positive"], item["negative"], item["unresolved"], item["count_lower_exact"], item["count_upper_exact"], item["count_policy_state"])


if __name__ == "__main__":
    main()
