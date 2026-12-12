"""Verify the R57 frozen terminal comparison and S27, with exact fractions.
Run: python verify_nested.py [evidence_dir] [output_dir]
Derived-input audit only. No raw extraction or new labels.
"""
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
import csv, json, sys, hashlib

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def state(l,u,t): return 'A' if t<=l else 'B' if t>u else 'U'

def main(base,out):
    out.mkdir(parents=True,exist_ok=True)
    rows=read(base/'e2/results/terminal_sensitivity.csv')
    prior={(r['scenario'],r['cohort'],r['metric']):r for r in read(base/'e3/results/threshold_cells.csv')}
    summary={(r['scenario'],r['metric']):r for r in read(base/'e3/results/threshold_summary.csv')}
    assert len(rows)==len(prior)==156 and len(summary)==6
    g=defaultdict(list); details=[]; checks=0
    for r in rows:
        k=(r['scenario'],r['cohort'],r['metric']); old=prior[k]
        p,q,m,w=map(F,[r[x+'0'] for x in ['P','N','M','W']]); pp,qq,mm,ww=map(F,[r[x+'1'] for x in ['P','N','M','W']])
        l,u,ll,uu=map(F,[r[x] for x in ['L0','U0','L1','U1']])
        assert min(p,q,m,pp,qq,mm)>=0 and w==p+q+m>0 and ww==pp+qq+mm>0; checks+=1
        assert (l,u,ll,uu)==(p/w,(p+m)/w,pp/ww,(pp+mm)/ww); checks+=1
        if k[0]=='retention_exception':
            assert p==pp and w==ww and mm-m==q-qq>=0 and ll<=l<=u<=uu
            relation='widening'
        elif k[0]=='alias_alone_mapped_current':
            assert p==pp and w==ww and m-mm==qq-q>=0 and l<=ll<=uu<=u
            relation='narrowing'
        else:
            assert k[0]=='dedup_current'; delta=w-ww
            assert p==pp and q==qq and delta==m-mm>=0 and delta in (F(0),F(1) if r['metric']=='count' else F(400))
            assert (ll,uu)==(p/(w-delta),1-q/(w-delta)) and l<=ll<=uu<=u
            relation='unresolved-only removal; changed estimand if delta>0'
        checks+=1
        # Nested hulls imply no opposite certified side. Length is the symmetric difference of hulls.
        change=abs(ll-l)+abs(uu-u)
        assert change==F(old['change_exact']) and F(old['opposite_exact'])==0; checks+=1
        assert state(l,u,F(1,2))==state(ll,uu,F(1,2))==r['side0']==r['side1']; checks+=1
        # Independently test every boundary and midpoint of the threshold partition.
        cuts=sorted({F(0),F(1),l,u,ll,uu}); actual=F(0)
        for t in cuts+[(a+b)/2 for a,b in zip(cuts,cuts[1:])]:
            a,b=state(l,u,t),state(ll,uu,t); assert {a,b}!={'A','B'};checks+=1
        for a,b in zip(cuts,cuts[1:]):
            if state(l,u,b)!=state(ll,uu,b):actual+=b-a
        assert actual==change;checks+=1
        g[(k[0],k[2])].append(change)
        details.append({'scenario':k[0],'cohort':k[1],'metric':k[2],'relation':relation,'denominator_change_exact':str(ww-w),'changed_domain_exact':str(change),'same_50pct':True})
    output=[]
    for k,vals in sorted(g.items()):
        r=summary[k]; n=sum(x>0 for x in vals);mean=100*sum(vals)/len(vals); mx=100*max(vals)
        assert len(vals)==26 and int(r['paths_changed'])==n and f'{float(mean):.12f}'==r['mean_changed_pp'] and f'{float(mx):.12f}'==r['max_changed_pp'];checks+=1
        output.append(dict(scenario=k[0],metric=k[1],cells=len(vals),affected=n,mean_pp=f'{float(mean):.12f}',max_pp=f'{float(mx):.12f}',mean_exact_pp=str(mean),max_exact_pp=str(mx)))
    # Known-label removal is not the same transformation: P=Q=1, M=0; remove the positive.
    assert state(F(1,2),F(1,2),F(1,2))=='A' and state(F(0),F(0),F(1,2))=='B';checks+=1
    for name,data in [('nesting_cells.csv',details),('nesting_summary.csv',output)]:
        with (out/name).open('w',encoding='utf-8',newline='') as f:
            cw=csv.DictWriter(f,fieldnames=list(data[0]));cw.writeheader();cw.writerows(data)
    result={'status':'PASS','cells':len(rows),'affected_cells':sum(F(r['changed_domain_exact'])>0 for r in details),'nested_cells':len(rows),'unchanged_50pct':len(rows),'exact_assertion_groups':checks,'negative_control':'known-positive removal can reverse a certified side','input_sha256':{n:sha(base/n) for n in ['e2/results/terminal_sensitivity.csv','e3/results/threshold_cells.csv','e3/results/threshold_summary.csv']},'scope':'frozen derived terminal aggregates, not raw-source extraction or independent human validation'}
    (out/'nesting_QA.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    base=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    out=Path(sys.argv[2]) if len(sys.argv)>2 else base/'nesting_replay'
    main(base,out)
