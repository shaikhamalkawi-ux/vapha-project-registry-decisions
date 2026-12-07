"""R36: exact finite threshold-domain comparison; standard library only.
Inputs are frozen R35 cards and derived ledgers, not new raw-source data.
Run python audit.py from any directory; output directory relative to this file.
"""
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict, Counter
import csv, json, hashlib, gzip

ROOT=Path(__file__).resolve().parent
IN=ROOT/'inputs'; OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)

def read(name):
    with gzip.open(IN/(name+'.gz'),'rt',newline='',encoding='utf8') as f: return list(csv.DictReader(f))
def write(name, rows):
    assert rows
    with (OUT/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def avg(xs):return sum(xs,F(0))/len(xs)
def s(x):return str(x)
def pp(x):return f'{100*float(x):.8f}'
def interval(c):return F(c['L']),F(c['U'])
def decision(l,u,t):return 'P' if t<=l else 'N' if t>u else 'U'
def point(p,t):return 'P' if t<=p else 'N'
def relation(a,b):return 'unresolved' if b=='U' else 'same' if a==b else 'opposite'
def overlap(a,b,c,d):return max(F(0),min(b,d)-max(a,c))
POLICIES=('known_case','lower','midrange','upper')
def points(c):
    l,u=interval(c);return dict(known_case=F(c['K']),lower=l,midrange=(l+u)/2,upper=u)

def group(c):
    f=c['family'];m=c['metric']
    if f.startswith('Electricity'):return 'EIA '+m
    if f=='UK four-department fixed-baseline panel':return 'UK panel '+('all-ID count' if c['support']=='All selected baseline IDs' else 'common-support '+m)
    if f=='UK annual portfolio revisions':return 'UK annual count'
    if f=='Clinical estimated-date revisions':return 'Clinical revision count'
    if f=='Clinical fixed-horizon milestones':return 'Clinical milestone count'
    if f=='GEM snapshot information':return 'GEM reported year count'
    raise ValueError(f)

# Fail closed on any changed frozen input.
for line in (ROOT/'input_sha256.txt').read_text().splitlines():
    h,n=line.split(maxsplit=1);assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h,n
cards=json.loads(gzip.decompress((IN/'cards.json.gz').read_bytes()));assert len(cards)==len({c['id'] for c in cards})==266
E=defaultdict(list); C=defaultdict(list); U=defaultdict(list)
for r in read('eia_ledger.csv'):E[r['cohort'],int(r['lag'])].append(r)
for r in read('clinical_ledger.csv'):
    if r['clock']=='post':C[r['cohort'],int(r['day'])].append(r)
for r in read('uk_ledger.csv'):U[int(r['endpoint_year']),int(r['threshold_days'])].append(r)
assert sum(map(len,E.values()))==44862 and sum(map(len,C.values()))==370 and sum(map(len,U.values()))==612

# Reconciliation uses row-level ledger independently of card summaries.
records={}; rec_rows=[]; rec_checks=0; arith_checks=0
for c in cards:
    p,q,m,w,l,u,k=[F(c[x]) for x in ('P','Q','M','W','L','U','K')]
    assert w>m>=0 and p>=0 and q>=0 and p+q+m==w and l==p/w and u==(p+m)/w and k==p/(w-m) and l<=k<=u
    assert sum(F(x)*int(n) for x,n in c['unknown'].items())==m
    arith_checks+=1
    family=c['family'];metric=c['metric'];rr={}
    if c['source']=='EIA-860M':
        for x in E[c['cohort'],int(c['lag'])]:
            key=x['plant_id'],x['generator_id'];assert key not in rr
            assert x['baseline']==c['baseline'] and x['ascertainment']==c['ascertainment']
            rr[key]=(F(x['baseline_mw']) if metric=='MW' else F(1),x['label'],(x['technology'],x['baseline_mw'],x['baseline_row'],x['horizon'],x['baseline']))
    elif family=='Clinical fixed-horizon milestones':
        for x in C[c['cohort'][:7],int(c['order'])]:
            key=x['nct_id'];assert key not in rr
            rr[key]=(F(1),{'+':'P','-':'N','?':'U'}[x['filtered_label']],(x['cohort'],'365'))
    elif family=='UK four-department fixed-baseline panel':
        department=c['cohort'].split()[0]; threshold=int(c['event_threshold'].split()[0]); common=c['support']!='All selected baseline IDs'
        for x in U[int(c['order']),threshold]:
            if department!='ALL4' and department!=x['department']:continue
            if common and not(x['baseline_cost_gbp_m'] and F(x['baseline_cost_gbp_m'])>0):continue
            key=x['department'],x['project_id'];assert key not in rr
            rr[key]=(F(x['baseline_cost_gbp_m']) if metric=='cost' else F(1),x['label'],(x['baseline_year'],x['baseline_date'],x['baseline_cost_gbp_m']))
    if rr:
        assert len(rr)==c['n']
        sums={z:sum((v[0] for v in rr.values() if v[1]==z),F(0)) for z in 'PNU'}
        assert [sums[z] for z in 'PNU']==[p,q,m]
        unk=Counter(str(v[0]) for v in rr.values() if v[1]=='U')
        assert unk==c['unknown'] and sum(unk.values())==c['unresolved_records']
        rec_checks+=1;records[c['id']]=rr
    rec_rows.append(dict(id=c['id'],group=group(c),support=c['n'],P=s(p),Q=s(q),M=s(m),W=s(w),verification='LEDGER_RECONCILED' if rr else 'AGGREGATE_ARITHMETIC_ONLY'))
assert rec_checks==256
write('card_reconciliation.csv',rec_rows)

# All-card same-vintage diagnostic: point rules always choose a direction;
# certificates abstain on a domain of exact length U-L. Known-case splits
# that domain at K. These are geometric lengths, not probabilities.
card_rows=[]; group_rows=[]; endpoints_checked=0
for c in cards:
    l,u=interval(c); k=F(c['K'])
    # Exhaustively partition at all policy points, test each endpoint as well.
    pts=points(c); xs=sorted({F(0),F(1),l,u,*pts.values()});
    for pol,p in pts.items():
        extra=sum((b-a for a,b in zip(xs,xs[1:]) if decision(l,u,(a+b)/2)=='U'),F(0))
        assert extra==u-l
        for t in xs:
            d=decision(l,u,t); assert d==('P' if l>=t else 'N' if u<t else 'U')
            if d!='U':assert point(p,t)==d
            endpoints_checked+=1
    card_rows.append(dict(id=c['id'],group=group(c),vintage=c['vintage'],L=s(l),U=s(u),K=s(k),unsupported_point_domain=s(u-l),unsupported_positive=s(k-l),unsupported_negative=s(u-k),unsupported_point_pp=pp(u-l),width_pp=pp(u-l)))
write('card_point_comparison.csv',card_rows)
for g in sorted({group(c) for c in cards}):
    rs=[c for c in cards if group(c)==g]; widths=[F(c['U'])-F(c['L']) for c in rs]; kpos=[F(c['K'])-F(c['L']) for c in rs]
    group_rows.append(dict(group=g,cards=len(rs),cards_nonzero_width=sum(w>0 for w in widths),mean_point_only_domain_pp=pp(avg(widths)),median_point_only_domain_pp=pp(sorted(widths)[len(widths)//2] if len(widths)%2 else (sorted(widths)[len(widths)//2-1]+sorted(widths)[len(widths)//2])/2),min_pp=pp(min(widths)),max_pp=pp(max(widths)),mean_positive_extra_pp=pp(avg(kpos)),mean_negative_extra_pp=pp(avg(widths)-avg(kpos))))
write('same_vintage_summary.csv',group_rows)

# Frozen temporal support. One row per path, comparator and start vintage.
paths=defaultdict(dict)
for c in cards:
    if c['family'] in ('Electricity fixed-cohort milestones','Clinical fixed-horizon milestones'):
        paths[c['path_id'],c['metric']][int(c['order'])]=c
assert len(paths)==54
pair_rows=[]; part_rows=[]; trans_rows=[]; endpoint_assertions=0; analytic_assertions=0; identity_checks=0
for (path,metric),cs in sorted(paths.items()):
    g=group(next(iter(cs.values()))); is_eia=g.startswith('EIA'); latest=3 if is_eia else 730; primary=0 if is_eia else 455
    assert set(cs)==({0,1,3} if is_eia else {365,395,455,545,730})
    b=cs[latest]; l1,u1=interval(b); r1=records[b['id']]
    for start,a in sorted(cs.items()):
        if start==latest:continue
        r0=records[a['id']];assert r0.keys()==r1.keys() and a['horizon']==b['horizon'] and a['support']==b['support'] and a['event']==b['event']
        assert all((r0[i][0],r0[i][2])==(r1[i][0],r1[i][2]) for i in r0)
        identity_checks+=len(r0)
        assert F(a['W'])==F(b['W'])
        for z0 in 'PNU':
            for z1 in 'PNU':
                items=[r0[i][0] for i in r0 if r0[i][1]==z0 and r1[i][1]==z1]
                trans_rows.append(dict(path=path,metric=metric,start=start,end=latest,group=g,from_label=z0,to_label=z1,records=len(items),weight=s(sum(items,F(0)))))
        l0,u0=interval(a)
        for pol,p in points(a).items():
            # Analytic oracle: intersection of early positive/negative and later P/N/U.
            regions={'extra_P':(l0,p),'extra_N':(p,u0),'issued_P':(F(0),l0),'issued_N':(u0,F(1))}
            later={'P':(F(0),l1),'N':(u1,F(1)),'U':(l1,u1)}
            oracle={f'{prefix}_{rel}':F(0) for prefix in ('extra','issued') for rel in ('same','opposite','unresolved')}
            for name,(v,w) in regions.items():
                pref,side=name.split('_')
                for lab,(c,d) in later.items():oracle[pref+'_'+relation(side,lab)]+=overlap(v,w,c,d)
            # independent interval partition evaluated by actual decision functions
            xs=sorted({F(0),F(1),l0,u0,l1,u1,p}); measures={k:F(0) for k in oracle}
            for t0,t1 in zip(xs,xs[1:]):
                t=(t0+t1)/2; d0=decision(l0,u0,t); d1=decision(l1,u1,t); pred=point(p,t); pref='extra' if d0=='U' else 'issued'
                if pref=='issued':assert pred==d0
                key=pref+'_'+relation(pred,d1); measures[key]+=t1-t0
                part_rows.append(dict(path=path,metric=metric,start=start,end=latest,policy=pol,left=s(t0),right=s(t1),early_certificate=d0,point_decision=pred,later_certificate=d1,category=key,length=s(t1-t0)))
            assert measures==oracle;analytic_assertions+=len(measures)
            assert sum(measures.values())==1 and sum(v for k,v in measures.items() if k.startswith('extra'))==u0-l0
            # Equality cases are checked separately; they have zero length.
            for t in xs:
                d0=decision(l0,u0,t);d1=decision(l1,u1,t);pred=point(p,t)
                assert d0==('U' if l0<t<=u0 else 'P' if t<=l0 else 'N')
                assert d1==('U' if l1<t<=u1 else 'P' if t<=l1 else 'N')
                if d0!='U':assert pred==d0
                endpoint_assertions+=1
            row=dict(group=g,path=path,metric=metric,start=start,end=latest,design='PRIMARY' if start==primary else 'SENSITIVITY',policy=pol,early_L=s(l0),early_U=s(u0),early_point=s(p),later_L=s(l1),later_U=s(u1),extra_domain=s(u0-l0),issued_domain=s(1-u0+l0))
            row.update({k:s(v) for k,v in measures.items()});pair_rows.append(row)
assert len(pair_rows)==448 # 52*2*4 + 2*4*4
write('temporal_path_comparison.csv',pair_rows);write('threshold_partitions.csv',part_rows);write('label_transition_audit.csv',trans_rows)
summary=[]
fields=['extra_domain','issued_domain','extra_same','extra_opposite','extra_unresolved','issued_same','issued_opposite','issued_unresolved']
for g,start,pol in sorted({(r['group'],r['start'],r['policy']) for r in pair_rows}):
    rs=[r for r in pair_rows if (r['group'],r['start'],r['policy'])==(g,start,pol)]
    sums={k:sum((F(r[k]) for r in rs),F(0)) for k in fields};n=len(rs)
    row=dict(group=g,start=start,end=rs[0]['end'],design=rs[0]['design'],policy=pol,paths=n,paths_extra_opposite=sum(F(r['extra_opposite'])>0 for r in rs),paths_issued_opposite=sum(F(r['issued_opposite'])>0 for r in rs))
    row.update({k+'_mean_pp':pp(v/n) for k,v in sums.items()})
    row.update({k+'_share_of_extra_pct':pp(sums[k]/sums['extra_domain']) if sums['extra_domain'] else '' for k in ('extra_same','extra_opposite','extra_unresolved')})
    row['point_total_opposite_mean_pp']=pp((sums['issued_opposite']+sums['extra_opposite'])/n)
    summary.append(row)
write('temporal_summary.csv',summary)
qa=dict(status='PASS',cards=len(cards),arithmetic_cards=arith_checks,ledger_reconciled_cards=rec_checks,aggregate_only_cards=len(cards)-rec_checks,eia_labels=sum(map(len,E.values())),clinical_post_labels=sum(map(len,C.values())),uk_labels=sum(map(len,U.values())),primary_paths=54,sensitivity_pairs=58,all_temporal_pairs=len(pair_rows)//4,policy_path_comparisons=len(pair_rows),exact_partition_segments=len(part_rows),same_vintage_endpoint_checks=endpoints_checked,temporal_endpoint_checks=endpoint_assertions,analytic_measure_checks=analytic_assertions,paired_id_weight_definition_checks=identity_checks,scope='Derived ledger replay; later registry certificates are not independent truth; threshold lengths not real-world frequency; no new raw source or sector admitted')
(OUT/'QA.json').write_text(json.dumps(qa,indent=2)+'\n')
print(json.dumps(qa,indent=2))
for r in summary:
    if r['design']=='PRIMARY':print(r['group'],r['policy'],'extra',r['extra_domain_mean_pp'],'same',r['extra_same_mean_pp'],'opp',r['extra_opposite_mean_pp'],'unres',r['extra_unresolved_mean_pp'],'issued opp',r['issued_opposite_mean_pp'],'paths opposite',r['paths_extra_opposite'])
