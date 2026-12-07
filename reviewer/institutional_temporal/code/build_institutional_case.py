"""Build a document-review card from attributed GAO source fields.

This is a reproducible retrospective comparison, not a finding about NASA
notification compliance or a claim of institutional deployment.
"""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import csv, hashlib, json

ROOT = Path(__file__).resolve().parents[1]
THRESHOLD_MONTHS = 6
HOLD = {"canceled", "paused_scope_schedule_review", "stopped_scope_schedule_review",
        "cost_schedule_review", "schedule_review"}
COMMON_DOCUMENTS = [
    "Governing statutory Baseline Report and subsequent approved revisions, with effective dates",
    "Milestone-definition crosswalk and dated current committed schedule estimate",
]
EXTRA_DOCUMENTS = {
    "canceled": ["Cancellation decision and effective date", "Closeout or replacement scope and milestone disposition"],
    "paused_scope_schedule_review": ["Pause decision and scope disposition", "Completed review and approved post-pause schedule"],
    "stopped_scope_schedule_review": ["Stop-work decision and scope disposition", "Completed review and approved schedule for any continuing scope"],
    "cost_schedule_review": ["Completed cost and schedule review", "Approved current scope and committed milestone schedule"],
    "schedule_review": ["Completed schedule review", "Approved current milestone date and effective baseline decision"],
}

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def idx(date):
    y,m=map(int,date.split("-")); return 12*y+m-1

def decimal(x, places=2):
    return f"{float(x):.{places}f}"

def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    source=ROOT/"inputs/gao_2026_source_fields.csv"
    rows=list(csv.DictReader(source.open()))
    assert len(rows)==18 and len({r["unit"] for r in rows})==18
    cards=[]; flat=[]; requests=[]
    action={"P":"REVIEW_COMPARISON", "Q":"BELOW_COMPARISON", "U":"HOLD_DOCUMENTS"}
    for r in rows:
        original_shift=idx(r["current_committed_milestone"])-idx(r["original_milestone"])
        approved=r["latest_approved_milestone"] or r["original_milestone"]
        approved_shift=idx(r["current_committed_milestone"])-idx(approved)
        original_literal="P" if original_shift>=THRESHOLD_MONTHS else "Q"
        approved_literal="P" if approved_shift>=THRESHOLD_MONTHS else "Q"
        original_qualified="U" if r["qualification"] in HOLD else original_literal
        approved_qualified="U" if r["qualification"] in HOLD else approved_literal
        docs=COMMON_DOCUMENTS+EXTRA_DOCUMENTS.get(r["qualification"],[])
        if approved_qualified=="P":
            docs=docs+["Existing reasonable-cause assessment and prior notification/report records, to distinguish an already reported comparison from a new trigger"]
        if r["latest_approved_milestone"]:
            docs=docs+["Approval document connecting the Table 9 replacement milestone to the governing Baseline Report"]
        if r["project"]=="Roman":
            docs=docs+["Confirmation that launch readiness and target launch remain distinct milestones; use the committed date for this card"]
        card=dict(r)
        card.update(threshold_months=THRESHOLD_MONTHS,
                    original_shift_months=original_shift,
                    approved_comparator_milestone=approved,
                    approved_shift_months=approved_shift,
                    approved_comparator_basis="Table 9 replacement" if r["latest_approved_milestone"] else "Original; no replacement in Table 9",
                    original_literal_state=original_literal, approved_literal_state=approved_literal,
                    original_qualified_state=original_qualified, approved_qualified_state=approved_qualified,
                    review_action=action[approved_qualified], required_documents=docs,
                    legal_baseline_identity="NOT_ESTABLISHED_FROM_THIS_PACKET",
                    notification_compliance="NOT_ASSESSED",
                    cost_trigger_branch="HOLD_COMPARABLE_DEVELOPMENT_BASELINE",
                    adoption_status="ILLUSTRATIVE_DOCUMENTARY_WORKFLOW_NOT_DEPLOYMENT")
        cards.append(card)
        row=dict(card);row["required_documents"]=" | ".join(docs);flat.append(row)
        for i,document in enumerate(docs,1):
            requests.append(dict(unit=r["unit"], project=r["project"],
                comparison_action=card["review_action"], request_id=f"{r['unit']}-D{i:02d}",
                requested_document=document, evidence_status="NOT_INCLUDED_IN_CASE_PACKET",
                purpose="Resolve comparison qualification" if document in EXTRA_DOCUMENTS.get(r["qualification"],[]) else "Establish legal/operational interpretability"))
    summaries=[]
    for scenario in ["original_literal", "approved_literal", "original_qualified", "approved_qualified"]:
        for metric,field in [("count",None),("original_lcc","original_lcc_usdm"),("original_development","original_development_usdm")]:
            total=sum((F(r[field]) if field else F(1) for r in cards),F(0))
            amounts={state:sum((F(r[field]) if field else F(1) for r in cards if r[scenario+"_state"]==state),F(0)) for state in "PQU"}
            summaries.append(dict(scenario=scenario,metric=metric,total=str(total),
                review=str(amounts["P"]), below_comparison=str(amounts["Q"]),hold=str(amounts["U"]),
                review_share_pct=decimal(100*amounts["P"]/total),
                hold_share_pct=decimal(100*amounts["U"]/total),
                lower_bound_exact=str(amounts["P"]/total),
                upper_bound_exact=str((amounts["P"]+amounts["U"])/total),
                lower_bound_pct=decimal(100*amounts["P"]/total),
                upper_bound_pct=decimal(100*(amounts["P"]+amounts["U"])/total)))
    transition_counts=Counter(r["original_literal_state"]+"->"+r["original_qualified_state"] for r in cards)
    transition_amounts={key:{"count":sum(r["original_literal_state"]+"->"+r["original_qualified_state"]==key for r in cards),
        "original_lcc_usdm":str(sum((F(r["original_lcc_usdm"]) for r in cards if r["original_literal_state"]+"->"+r["original_qualified_state"]==key),F(0))),
        "original_development_usdm":str(sum((F(r["original_development_usdm"]) for r in cards if r["original_literal_state"]+"->"+r["original_qualified_state"]==key),F(0)))} for key in sorted(transition_counts)}
    expected=list(csv.DictReader((ROOT/"inputs/gao_parent_h6_labels.csv").open()))
    mapping={"literal_original":"original_literal_state", "qualified_original":"original_qualified_state", "qualified_table9_anchor":"approved_qualified_state"}
    by={r["unit"]:r for r in cards}
    for r in expected:
        assert by[r["unit"]][mapping[r["scenario"]]]==r["state"],r
    result=dict(case="GAO_2026_SIX_MONTH_DOCUMENTARY_TRIAGE", threshold_months=6,
        unit_count=18, review_projects=[r["project"] for r in cards if r["review_action"]=="REVIEW_COMPARISON"],
        hold_projects=[r["project"] for r in cards if r["review_action"]=="HOLD_DOCUMENTS"],
        original_literal_to_qualified=transition_amounts,
        anchor_shift_cases=[{k:r[k] for k in ["unit","project","original_shift_months","approved_shift_months","review_action"]} for r in cards if r["latest_approved_milestone"]],
        actions={key:sum(r["review_action"]==key for r in cards) for key in action.values()},
        claims={"supported":"Source qualifications change the document-review queue and identify six project-specific evidence holds.",
                "not_established":"Notification compliance, new statutory breaches, errors in NASA decisions, agency adoption, avoided loss, or verification of physical outcomes."},
        comparison_note="A >=6-month comparison is a documentary review flag; only the governing Baseline Report and reasonable-cause/notification record can support a statutory assessment.",
        cards=cards)
    out=ROOT/"outputs"
    write_csv(out/"institutional_review_cards.csv",flat)
    write_csv(out/"institutional_document_requests.csv",requests)
    write_csv(out/"institutional_summary.csv",summaries)
    (out/"institutional_review_cards.json").write_text(json.dumps(result,indent=2)+"\n")
    qa=dict(status="PASS",source_fields_sha256=sha(source),
        protocol_sha256=sha(ROOT/"protocol/institutional_case_protocol.json"),
        projects=18, parent_label_comparisons=len(expected), parent_label_parity="PASS",
        source_weight_parity="Checked against admitted parent weights for all 18 projects during transcription",
        visual_review="AI inspected physical pages 103,104,105,109,110 at 150 dpi; not independent human audit.",
        totals={s["metric"]:s["total"] for s in summaries if s["scenario"]=="original_qualified"})
    (out/"institutional_qa.json").write_text(json.dumps(qa,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="cards"},indent=2))

if __name__=="__main__":
    main()
