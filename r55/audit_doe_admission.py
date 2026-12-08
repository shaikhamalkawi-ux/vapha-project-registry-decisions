"""Independent deterministic admission check of the 76 published DOE rows.
No inference of verified outcomes. Uses only the frozen public R54 inputs.
"""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import csv,json,sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'doe'
rows=list(csv.DictReader((root/'data/source_rows.csv').open()))
ref={r['quarter']:r for r in csv.DictReader((root/'expected/rolling_audit.csv').open())}
terminal={'Completed','Completed and Closed','Cancelled','Canceled'}
accepted={'Yes':1,'No':0,'No-Cost':0,'No-Scope':0}
assert len(rows)==76 and len({r['pars_id'] for r in rows})==27
assert len({(r['quarter'],r['pars_id']) for r in rows})==76
qout=[]
for q in ref:
    rr=[r for r in rows if r['quarter']==q]; n=len(rr)
    basic=[accepted.get(r['success_label']) for r in rr]
    stricter=[accepted.get(r['success_label']) if r['project_status'] in terminal else None for r in rr]
    assert basic==stricter
    strict_cost=[None if y==1 and F(r['latest_tpc_usd'])>F(11,10)*F(r['cd2_tpc_usd']) else y for r,y in zip(rr,stricter)]
    def summary(ys):
        p=ys.count(1); neg=ys.count(0); m=ys.count(None); l,u=F(p,n),F(p+m,n)
        side='AT_OR_ABOVE' if l>=F(9,10) else 'BELOW' if u<F(9,10) else 'UNRESOLVED'
        return [p,neg,m,str(l),str(u),side]
    a,b=summary(basic),summary(strict_cost)
    assert a[:3]==[int(ref[q][k]) for k in ('positive','negative','unresolved')]
    assert F(a[3])==F(ref[q]['lower_exact']) and F(a[4])==F(ref[q]['upper_exact']) and a[-1]==ref[q]['side']
    assert F(b[3])<=F(a[3])<=F(a[4])<=F(b[4]); assert b[-1]==a[-1]
    qout.append({'quarter':q,'native_report':ref[q]['official_exact'],'header':ref[q]['header_basis'],'nonforecast':a,'terminal_and_cost_consistency':b,'changed_ids':[r['pars_id'] for r,y,z in zip(rr,basic,strict_cost) if y!=z]})
    assert sum(r['success_label'].startswith('Yes') for r in rr)==int(ref[q]['official_success'])
result={'status':'PASS','records':76,'distinct_ids':27,'nonforecast_labels':sum(r['success_label'] in accepted for r in rows),'qualified_or_unknown':sum(r['success_label'] not in accepted for r in rows),'terminal_status_gate_changes':0,'cost_consistency_gate_changes':sum(len(q['changed_ids']) for q in qout),'sides_changed_by_combined_gate':0,'quarter_checks':qout,'scope':'Retrospective check of reported label and status agreement. Terminal status is a second field from the same document, not independent physical confirmation.'}
print(json.dumps(result,indent=2))
