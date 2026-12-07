from fractions import Fraction as F
from collections import defaultdict,Counter
from pathlib import Path
import csv,json,gzip
R=Path(__file__).resolve().parent; O=R/'results';O.mkdir(exist_ok=True)
D=defaultdict(dict)
for row in csv.DictReader(gzip.open(R/'inputs/ledger.csv.gz','rt')):
    k=row['cohort'],int(row['lag']); i=row['plant_id'],row['generator_id'];assert i not in D[k]
    D[k][i]=(row['label'],F(row['baseline_mw']))
B=defaultdict(dict); checks=0
for r in csv.DictReader((R/'inputs/inherited_vintage_bounds.csv').open()):
    c,l=r['cohort'],int(r['lag']);d=D[c,l]
    assert set(d)==set(D[c,0]);assert all(w==D[c,0][i][1] for i,(v,w) in d.items())
    for metric in ('count','MW'):
        a=Counter();
        for v,w in d.values():a[v]+=1 if metric=='count' else w
        p,q,m=(F(a[x]) for x in 'PNU');W=p+q+m
        assert W>0
        keys=('P','Q','M','N') if metric=='count' else ('P_MW','Q_MW','M_MW','W_MW')
        assert (p,q,m,W)==tuple(F(r[k]) for k in keys); checks+=4
        B[c,metric][l]=(p/W,(p+m)/W)
def dec(interval,t):
    l,u=interval;return 'AT_OR_ABOVE' if t<=l else 'BELOW' if t>u else 'UNRESOLVED'
def measures(x,y):
    a,b=x;c,d=y
    breaks=sorted({F(0),F(1),a,b,c,d})
    r=Counter()
    for lo,hi in zip(breaks,breaks[1:]):
        z=hi-lo; s,t=dec(x,hi),dec(y,hi)
        assert (s,t)==(dec(x,(hi+lo)/2),dec(y,(hi+lo)/2))
        if s=='UNRESOLVED':cat='abstain'
        elif t=='UNRESOLVED':cat='lost'
        elif s==t:cat='retained'
        else:cat='reversed'
        r[cat]+=z
    assert sum(r.values())==1
    assert r['abstain']==b-a
    assert r['reversed']==max(F(0),c-b)+max(F(0),a-d)
    assert r['lost']==max(F(0),min(a,d)-c)+max(F(0),d-max(b,c))
    return r
def policy(v):
    l0,u0=v[0];l1,u1=v[1]
    h=(min(l0,l1),max(u0,u1));w=h[1]-h[0];assert w>=u1-l1
    pad=(w-(u1-l1))/2
    # clip by shifting interval, not truncating its length
    low=max(F(0),min(l1-pad,1-w));sym=(low,low+w)
    assert sym[0]<=l1<=u1<=sym[1] and sym[1]-sym[0]==w
    return {'latest':v[1],'two_vintage_hull':h,'equal_width_symmetric':sym}
rows=[];parts=[]
for (c,metric),v in sorted(B.items()):
    assert set(v)=={0,1,3};out=policy(v)
    for name,x in out.items():
        z=measures(x,v[3]); assert x[0]<=v[1][0] and x[1]>=v[1][1]
        row={'cohort':c,'horizon':int(c.split('H')[1]),'metric':metric,'policy':name,'lower':str(x[0]),'upper':str(x[1]),'lag3_lower':str(v[3][0]),'lag3_upper':str(v[3][1])}
        for k in ('abstain','retained','lost','reversed'):row[k]=str(z[k]);row[k+'_pp']=float(z[k]*100)
        rows.append(row)
    for a,b in zip(sorted({F(0),F(1),*v[3],*(t for x in out.values() for t in x)}),sorted({F(0),F(1),*v[3],*(t for x in out.values() for t in x)})[1:]):
        row=dict(cohort=c,metric=metric,lower_exclusive=str(a),upper_inclusive=str(b),length=str(b-a),lag3=dec(v[3],b))
        row.update({name:dec(x,b) for name,x in out.items()});parts.append(row)
# independent partition aggregation check
for r in rows:
    sub=[p for p in parts if p['cohort']==r['cohort'] and p['metric']==r['metric']];z=Counter()
    for p in sub:
        s,t=p[r['policy']],p['lag3'];cat='abstain' if s=='UNRESOLVED' else 'lost' if t=='UNRESOLVED' else 'retained' if s==t else 'reversed';z[cat]+=F(p['length'])
    assert all(z[k]==F(r[k]) for k in ('abstain','retained','lost','reversed'))
# partition length is not a probability distribution of operational thresholds
summary=[]
for metric in ('count','MW','combined'):
    for h in ('all',3,6,12):
        for name in ('latest','two_vintage_hull','equal_width_symmetric'):
            s=[r for r in rows if (metric=='combined' or r['metric']==metric) and (h=='all' or r['horizon']==h) and r['policy']==name]
            if not s:continue
            z={k:sum((F(r[k]) for r in s),F(0))/len(s) for k in ('abstain','retained','lost','reversed')}
            summary.append(dict(metric=metric,horizon=h,policy=name,paths=len(s),**{k+'_pp':float(v*100) for k,v in z.items()},nonretained_pp=float((z['lost']+z['reversed'])*100),nonretained_among_issued_pct=float((z['lost']+z['reversed'])/(1-z['abstain'])*100) if z['abstain']<1 else None,paths_with_reversal=sum(F(r['reversed'])>0 for r in s),paths_with_lost=sum(F(r['lost'])>0 for r in s)))
for name,data in [('policy_paths.csv',rows),('threshold_partitions.csv',parts),('policy_summary.csv',summary)]:
    with (O/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
print(json.dumps({'ledger_rows':sum(map(len,D.values())),'aggregate_checks':checks,'paths':len(B),'policy_path_evaluations':len(rows),'joint_partitions':len(parts),'summary':[r for r in summary if r['horizon']=='all']},indent=2))

for p in (R/"expected").glob("*.csv"):
 assert list(csv.DictReader(p.open()))==list(csv.DictReader((O/p.name).open())),p.name
print("PASS: matched abstention outputs agree with all three frozen tables")
