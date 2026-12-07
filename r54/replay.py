#!/usr/bin/env python3
"""Exact DOE reporting-workflow audit. Python >=3.10, standard library only.

No forecast is silently accepted as an unqualified statement. The official
forecast-inclusive statistic is reproduced separately. Archive mode retains
last observed statements with their vintage, including subsequent qualifications.
"""
import argparse
import csv
import hashlib
import itertools
import json
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parent
TARGET=Fraction(9,10)

def state(label):
    if not label or '(F)' in label or label=='TBD':return '?'
    if label=='Yes':return '+'
    if label in {'No','No-Cost','No-Scope'}:return '-'
    raise ValueError('Unrecognized source label: '+label)

def side(lo,hi,t=TARGET):
    return 'AT_OR_ABOVE' if lo>=t else 'BELOW' if hi<t else 'UNRESOLVED'

def frac(x):return str(x.numerator)+'/'+str(x.denominator)

def card(states):
    n=len(states);p=states.count('+');q=states.count('-');m=states.count('?')
    lo=Fraction(p,n);hi=Fraction(p+m,n)
    required=(TARGET.numerator*n+TARGET.denominator-1)//TARGET.denominator
    kp=max(0,required-p);kn=max(0,p+m-required+1)
    return {'n':n,'positive':p,'negative':q,'unresolved':m,'lower_exact':frac(lo),
            'upper_exact':frac(hi),'lower_pct':round(float(100*lo),6),
            'upper_pct':round(float(100*hi),6),'side':side(lo,hi),
            'positive_resolution_min':kp if kp<=m else None,
            'negative_resolution_min':kn if kn<=m else None}

def write_csv(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)

def calculate():
    with (ROOT/'data/source_rows.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    official=json.loads((ROOT/'data/official_summaries.json').read_text())
    quarters=[s['quarter'] for s in official]
    byq={q:{r['pars_id']:r for r in rows if r['quarter']==q} for q in quarters}
    rolling=[];fixed=[];ledger=[];transitions=[];quality=[];retrieval=[];turnover=[]
    for summary in official:
        q=summary['quarter'];cohort=byq[q];ss=[state(r['success_label']) for r in cohort.values()]
        c=card(ss);x={**summary,**c}
        numerator=sum(r['success_label'].startswith('Yes') for r in cohort.values())
        assert (numerator,len(cohort))==(summary['official_success'],summary['official_n'])
        off=Fraction(numerator,len(cohort))
        assert int(float(off*100)+.5)==summary['official_display_percent']
        x.update(official_exact=frac(off),official_pct=round(float(100*off),6),
                 official_side=side(off,off),known_case_exact=frac(Fraction(c['positive'],c['positive']+c['negative']))
                 if c['positive']+c['negative'] else None)
        x['different_evidence_status']=x['side']!=x['official_side']
        rolling.append(x)
        for r in cohort.values():
            ratio=Fraction(int(r['latest_tpc_usd']),int(r['cd2_tpc_usd']))
            if r['success_label']=='Yes' and ratio>Fraction(11,10):
                quality.append({'quarter':q,'pars_id':r['pars_id'],'source_label':r['success_label'],
                                'cost_ratio_exact':frac(ratio),'cost_ratio_pct':round(float(ratio*100),6),
                                'disposition':'RETAIN_AGENCY_LABEL_FLAG_NUMERIC_INCONSISTENCY',
                                'alternative_state':'?','reason':'Printed cost ratio exceeds 110%; scope/baseline qualification not established.'})
    for bi,bq in enumerate(quarters):
        ids=list(byq[bq]);last={}
        for q in quarters[bi:]:
            for mode in ['current_report','last_observed_archive']:
                states=[];absent=0;retained=0
                for pid in ids:
                    observed=byq[q].get(pid)
                    if observed:last[pid]=observed
                    chosen=observed if mode=='current_report' else last.get(pid)
                    s=state(chosen['success_label']) if chosen else '?'
                    absent+=observed is None;retained+=bool(chosen and chosen['quarter']!=q)
                    states.append(s)
                    ledger.append({'baseline_quarter':bq,'readout_quarter':q,'evidence_mode':mode,
                                   'pars_id':pid,'observed_in_readout':observed is not None,
                                   'admitted_source_quarter':chosen['quarter'] if chosen else '',
                                   'source_label':chosen['success_label'] if chosen else '',
                                   'state':s,'retained_older_statement':bool(chosen and chosen['quarter']!=q)})
                fixed.append({'baseline_quarter':bq,'readout_quarter':q,'evidence_mode':mode,
                              **card(states),'absent_in_current_report':absent,
                              'retained_older_statement_count':retained})
        # Follow every forecast-qualified baseline label, without selecting a favorable direction.
        for pid,r in byq[bq].items():
            if state(r['success_label'])!='?':continue
            first=None
            for q in quarters[bi+1:]:
                if pid in byq[q] and state(byq[q][pid]['success_label'])!='?':
                    first=byq[q][pid];break
            end=byq[quarters[-1]].get(pid)
            retrieval.append({'baseline_quarter':bq,'pars_id':pid,'baseline_label':r['success_label'],
                              'first_unqualified_quarter':first['quarter'] if first else '',
                              'first_unqualified_state':state(first['success_label']) if first else '?',
                              'last_report_observed':end is not None,'last_report_state':state(end['success_label']) if end else '?',
                              'retrieval_unit':'project_statement_not_person_hour_or_query_cost'})
    for qa,qb in zip(quarters,quarters[1:]):
        aa,bb=byq[qa],byq[qb]
        overlap=sorted(set(aa)&set(bb),key=int)
        entrants=sorted(set(bb)-set(aa),key=int); exits=sorted(set(aa)-set(bb),key=int)
        turnover.append({'from_quarter':qa,'to_quarter':qb,'retained_n':len(overlap),'entrant_n':len(entrants),
                         'exit_n':len(exits),'entrant_ids':';'.join(entrants),'exit_ids':';'.join(exits)})
        for pid in overlap:
            a,b=aa[pid],bb[pid]
            if a['success_label']!=b['success_label']:
                transitions.append({'from_quarter':qa,'to_quarter':qb,'pars_id':pid,
                                    'old_label':a['success_label'],'new_label':b['success_label'],
                                    'old_state':state(a['success_label']),'new_state':state(b['success_label'])})
    # Independent finite enumeration checks the extrema, sides, and directional requirements.
    enumeration_checks=0
    for c in rolling+fixed:
        n,p,m=c['n'],c['positive'],c['unresolved']
        attainable=[]
        for assignment in itertools.product((0,1),repeat=m):
            attainable.append(Fraction(p+sum(assignment),n));enumeration_checks+=1
        assert frac(min(attainable))==c['lower_exact'] and frac(max(attainable))==c['upper_exact']
        possible={v>=TARGET for v in attainable}
        expected='UNRESOLVED' if len(possible)==2 else 'AT_OR_ABOVE' if True in possible else 'BELOW'
        assert c['side']==expected
        for direction,kfield in [('+','positive_resolution_min'),('-','negative_resolution_min')]:
            feasible=[]
            for k in range(m+1):
                vals=[Fraction(p+(k if direction=='+' else 0)+sum(a),n)
                      for a in itertools.product((0,1),repeat=m-k)]
                if (all(v>=TARGET for v in vals) if direction=='+' else all(v<TARGET for v in vals)):feasible.append(k)
            assert (min(feasible) if feasible else None)==c[kfield]
    sensitivity=[]
    for c in rolling:
        q=c['quarter'];ss=[]
        flagged={x['pars_id'] for x in quality if x['quarter']==q}
        for pid,r in byq[q].items():ss.append('?' if pid in flagged else state(r['success_label']))
        sensitivity.append({'quarter':q,'rule':'unqualified_with_cost_consistency_gate',**card(ss),
                            'flagged_ids':';'.join(sorted(flagged,key=int))})
    outputs={'rolling_audit.csv':rolling,'fixed_cohort_audit.csv':fixed,'evidence_ledger.csv':ledger,
             'source_label_transitions.csv':transitions,'cohort_turnover.csv':turnover,
             'forecast_followup.csv':retrieval,'source_consistency_flags.csv':quality,
             'consistency_sensitivity.csv':sensitivity}
    qa={'status':'PASS_EXACT_DERIVED_REPLAY','source_reports':len(quarters),'source_rows':len(rows),
        'unique_project_ids':len({r['pars_id'] for r in rows}),'rolling_audits':len(rolling),
        'fixed_cohort_audits':len(fixed),'evidence_ledger_rows':len(ledger),
        'binary_completions_enumerated':enumeration_checks,'different_evidence_statuses':sum(c['different_evidence_status'] for c in rolling),
        'unqualified_to_forecast_transitions':sum(t['old_state']!='?' and t['new_state']=='?' for t in transitions),
        'source_cost_consistency_flags':len(quality),'threshold':'9/10','human_validation':False,
        'measured_time_or_cost_savings':False,'real_time_availability_verified':False}
    return outputs,qa

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--freeze',action='store_true')
    args=ap.parse_args()
    reports=json.loads((ROOT/'sources/manifest.json').read_text())['reports']
    for src in reports:
        assert hashlib.sha256((ROOT/src['file']).read_bytes()).hexdigest()==src['sha256']
    manifest_path=ROOT/'SHA256SUMS.txt'
    if manifest_path.exists() and not args.freeze:
        for line in manifest_path.read_text().splitlines():
            h,rel=line.split('  ',1)
            assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==h,rel
    outputs,qa=calculate(); dest=ROOT/('expected' if args.freeze else 'results');dest.mkdir(exist_ok=True)
    for name,rows in outputs.items():
        write_csv(dest/name,rows)
        if not args.freeze:assert (dest/name).read_bytes()==(ROOT/'expected'/name).read_bytes(),name
    (dest/'QA.json').write_text(json.dumps(qa,indent=2)+'\n')
    if not args.freeze:assert (dest/'QA.json').read_bytes()==(ROOT/'expected/QA.json').read_bytes()
    print(json.dumps(qa,indent=2))

if __name__=='__main__':main()
