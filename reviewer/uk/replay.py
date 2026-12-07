"""Replay from selected published source cells, not a new whole-workbook extraction."""
from pathlib import Path
from collections import Counter, defaultdict
from fractions import Fraction as F
from datetime import date
from itertools import product
import csv,hashlib,json,re,argparse
HERE=Path(__file__).resolve().parent
out=HERE/'results';out.mkdir(exist_ok=True)
def write(name,data):
    assert data
    with (out/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)

def day(v):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?: 00:00:00)?',v.strip()):return None
    try:return date.fromisoformat(v.strip()[:10])
    except ValueError:return None

def cost(v):
    s=v.strip().removeprefix('£').replace(',','')
    if not re.fullmatch(r'\d+(?:\.\d+)?',s):return None
    x=F(s);return x if x>0 else None

D=defaultdict(dict)
for v in csv.DictReader((HERE/'inputs/source_fields.csv').open(newline='',encoding='utf-8')):
    y=int(v['year']);key=v['project_id'];assert key not in D[y]
    v['date']=day(v['date_raw']);v['cost']=cost(v['cost_raw']);v['year']=y
    D[y][key]=v
assert set(D)=={2022,2023,2024}
sources=list(csv.DictReader((HERE/'inputs/source_fields.csv').open(newline='',encoding='utf-8')))
ledger=[];R=defaultdict(list); reasons=Counter(); all_depts=['DFT','DHSC','HMRC','MOD','ALL4']
for key,b in sorted(D[2022].items()):
    for y in [2023,2024]:
        e=D[y].get(key);delta=None
        if b['date'] is None:reason='BASELINE_DATE_UNUSABLE'
        elif e is None:reason='ABSENT_FROM_SELECTED_FILES'
        elif e['department']!=b['department']:reason='DEPARTMENT_CHANGED'
        elif e['date'] is None:reason='ENDPOINT_DATE_UNUSABLE'
        else:reason='KNOWN';delta=(e['date']-b['date']).days
        reasons[(y,reason)]+=1
        for a in [90,180,365]:
            label='U' if delta is None else 'P' if delta>=a else 'N'
            record=dict(project_id=key,department=b['department'],baseline_year=2022,endpoint_year=y,threshold_days=a,baseline_date=str(b['date'] or ''),endpoint_date=str(e['date'] or '') if e else '',baseline_cost_gbp_m=str(b['cost']) if b['cost'] is not None else '',delta_days=delta if delta is not None else '',reason=reason,label=label)
            ledger.append(record)
            for group in (b['department'],'ALL4'):R[group,y,a].append(record)
write('fixed_cohort_labels.csv',ledger)
assert len(ledger)==len(D[2022])*6
# Formal completion: same labels used by both weighting schemes, fixed positive cost support.
def bounds(rs,metric):
    w=[F(r['baseline_cost_gbp_m']) if metric=='cost' else F(1) for r in rs];assert sum(w)>0
    p,n,m=(sum((x for r,x in zip(rs,w) if r['label']==k),F(0)) for k in 'PNU');W=sum(w);assert p+n+m==W
    return p/W,(p+m)/W,p,n,m,W

def pct(x):return round(float(x)*100,8)
def fstr(x):return str(x)
def interval_disagreement(c,w):
    # thresholds (count upper, cost lower] or (cost upper, count lower]
    if w[0]>c[1]:return 'COST_ABOVE_COUNT_BELOW',c[1],w[0]
    if c[0]>w[1]:return 'COUNT_ABOVE_COST_BELOW',w[1],c[0]
    return 'NONE',F(0),F(0)
summary=[];paired=[];checks=0;exhaustive=0;paths=defaultdict(dict)
for (group,y,a),rs in sorted(R.items()):
    common=[r for r in rs if r['baseline_cost_gbp_m']];assert common
    vals={}
    for sample,metric,data in [('all_available_ids','count',rs),('positive_cost_disclosed','count',common),('positive_cost_disclosed','cost',common)]:
        l,u,p,n,m,W=bounds(data,metric);vals[sample,metric]=(l,u)
        summary.append(dict(group=group,year=y,threshold_days=a,sample=sample,metric=metric,N=len(data),P=sum(r['label']=='P' for r in data),Q=sum(r['label']=='N' for r in data),M=sum(r['label']=='U' for r in data),positive_weight=fstr(p),negative_weight=fstr(n),unknown_weight=fstr(m),total_weight=fstr(W),lower=fstr(l),upper=fstr(u),lower_pct=pct(l),upper_pct=pct(u),width_pp=pct(u-l),known_case_pct=pct(p/(p+n)) if p+n else 'NA'))
        # Independent extremal assignment calculation
        weights=[F(r['baseline_cost_gbp_m']) if metric=='cost' else F(1) for r in data]
        for val,target in [(0,l),(1,u)]:
            assert sum(w*(r['label']=='P' or (r['label']=='U' and val)) for r,w in zip(data,weights))/sum(weights)==target;checks+=1
    c=vals['positive_cost_disclosed','count'];w=vals['positive_cost_disclosed','cost'];T=sum(F(r['baseline_cost_gbp_m']) for r in common);coef=[F(r['baseline_cost_gbp_m'])/T-F(1,len(common)) for r in common];assert sum(coef)==0
    base=sum((v for r,v in zip(common,coef) if r['label']=='P'),F(0));unknown=[v for r,v in zip(common,coef) if r['label']=='U'];lo=base+sum((min(v,0) for v in unknown),F(0));hi=base+sum((max(v,0) for v in unknown),F(0));assert w[0]-c[1]<=lo<=hi<=w[1]-c[0];checks+=1
    # Witnesses for the sharp joint difference; enumerate manageable cases.
    for orient,target in [(min,lo),(max,hi)]:
        ys=[int(r['label']=='P' or (r['label']=='U' and orient(v,0)==v)) for r,v in zip(common,coef)]
        assert sum(F(r['baseline_cost_gbp_m'])*z for r,z in zip(common,ys))/T-F(sum(ys),len(common))==target;checks+=1
    if len(unknown)<=14:
        vs=[base+sum((v*z for v,z in zip(unknown,bits)),F(0)) for bits in product((0,1),repeat=len(unknown))];assert (min(vs),max(vs))==(lo,hi);exhaustive+=len(vs)
    direction,dl,du=interval_disagreement(c,w)
    row=dict(group=group,year=y,threshold_days=a,N_full=len(rs),N_paired=len(common),cost_coverage_pct=pct(F(len(common),len(rs))),cost_total_gbp_m=str(T),count_lower_pct=pct(c[0]),count_upper_pct=pct(c[1]),cost_lower_pct=pct(w[0]),cost_upper_pct=pct(w[1]),sharp_diff_lower_pp=pct(lo),sharp_diff_upper_pp=pct(hi),disagreement_direction=direction,threshold_lower_exclusive_pct=pct(dl),threshold_upper_inclusive_pct=pct(du),disagreement_width_pp=pct(du-dl))
    paired.append(row);paths[group,a][y]=(direction,dl,du,c,w,lo,hi)
write('bounds.csv',summary);write('paired_metric_results.csv',paired)
persist=[]
for (group,a),v in sorted(paths.items()):
    d1,l1,u1,c1,w1,lo1,hi1=v[2023];d2,l2,u2,c2,w2,lo2,hi2=v[2024]
    low=max(l1,l2);high=min(u1,u2);stable=d1==d2!='NONE' and high>low
    row=dict(group=group,threshold_days=a,persistent_direction=d1 if stable else 'NONE',threshold_lower_exclusive_pct=pct(low) if stable else 0,threshold_upper_inclusive_pct=pct(high) if stable else 0,persistent_width_pp=pct(high-low) if stable else 0,sharp_difference_same_sign='COST_HIGHER' if min(lo1,lo2)>0 else 'COUNT_HIGHER' if max(hi1,hi2)<0 else 'NOT_CERTIFIED')
    for metric,x1,x2 in [('count',c1,c2),('cost',w1,w2)]:
        # Opposite definitive decisions between vintages at fixed decision threshold.
        d,l,u=interval_disagreement(x1,x2);row[metric+'_reversal_width_pp']=pct(u-l);row[metric+'_reversal_direction']=d.replace('COST_ABOVE_COUNT_BELOW','BELOW_TO_AT_OR_ABOVE').replace('COUNT_ABOVE_COST_BELOW','AT_OR_ABOVE_TO_BELOW')
    persist.append(row)
write('persistence.csv',persist)
# Fixed cohort label transitions across reference years, for every threshold.
trans=[]
for a in [90,180,365]:
    lookup={(r['project_id'],r['endpoint_year']):r['label'] for r in ledger if r['threshold_days']==a}
    for group in all_depts:
        ids=[k for k,b in D[2022].items() if group=='ALL4' or b['department']==group]
        t=Counter((lookup[k,2023],lookup[k,2024]) for k in ids)
        for x,y in product('PNU',repeat=2):trans.append(dict(group=group,threshold_days=a,from_2023=x,to_2024=y,count=t[x,y]))
write('transitions.csv',trans)
qa=dict(source_field_rows=len(sources),source_rows_by_year={y:len(d) for y,d in D.items()},baseline_ids=len(D[2022]),baseline_positive_cost_ids=sum(b['cost'] is not None for b in D[2022].values()),ledger_rows=len(ledger),endpoint_reasons=[dict(year=y,reason=r,count=n) for (y,r),n in sorted(reasons.items())],bounds_rows=len(summary),paired_cells=len(paired),persistent_paths=len(persist),nonempty_persistent=sum(r['persistent_direction']!='NONE' for r in persist),nonempty_disagreement_cells=sum(r['disagreement_direction']!='NONE' for r in paired),same_sign_paths=sum(r['sharp_difference_same_sign']!='NOT_CERTIFIED' for r in persist),sharp_bound_and_witness_checks=checks,enumerated_completions=exhaustive)
(out/'QA.json').write_text(json.dumps(qa,indent=2));print(json.dumps(qa,indent=2))

for p in sorted((HERE/"expected").glob("*.csv")):
    assert list(csv.DictReader(p.open()))==list(csv.DictReader((out/p.name).open())), p.name
print("PASS: five UK output files match the frozen references")
