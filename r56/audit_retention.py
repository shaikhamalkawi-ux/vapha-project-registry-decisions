"""R56: exact reporting-evidence retention sensitivity (Python stdlib).
Run: python audit_retention.py /path/to/repository/reviewer output_dir
Inputs are the already public frozen derived EIA ledgers and compact counts,
not a new extraction from the original XLSX. No record identifiers are exported.
"""
from collections import defaultdict, Counter
from fractions import Fraction as F
import csv, gzip, hashlib, json, sys
from pathlib import Path
PIN = '4816994fbc9f07471074a7c28bccd579747936cd'
INPUTS = {
 'ledger/inputs/eia_ledger.csv.gz':'6e22372298d169d4bbfcef29e028a89ce435d292b0705dc48457f57977d56d5c',
 'effect_robustness/inputs/eia_intermediate_ledger.csv.gz':'1103022e5220247b0f0fd4ee467e3a8e1f827ed34f24e79d2a129e37d1a4a13a',
 'monthly/inputs/fixed_groups.csv':'2975ea9bebe5229beab875d66112d5a92a049fb4c1524602898eadfa47f75811',
 'monthly/inputs/changed_groups.csv':'80ba3980ca781a3fd220e82813165055e9713130a8af365c830294d7e74dcc86',
 'monthly/expected/original_public_cards.csv':'4cbd5430d6856c39a80e78b6984c380df70dc81fa20a0874ae3add14bb1c92b9',
}
CLOCKS={'primary':(0,1,3),'four_observed':(0,1,2,3)}
POLICIES=('current','absent_only','all_U_stress')
METRICS=('count','MW')
Z='PNU'

def read(p):
    opener=gzip.open if p.suffix=='.gz' else open
    with opener(p,'rt',encoding='utf-8',newline='') as f: return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def dec(x):return f'{float(x):.9f}'
def hull(a):
    W=sum(a.values());assert W>0
    return a['P']/W,(a['P']+a['U'])/W
def side(x,t=F(1,2)):
    l,u=x;return 'A' if l>=t else 'B' if u<t else 'U'
def intersect(a,b):return max(F(0),min(a[1],b[1])-max(a[0],b[0]))
def parts(x):
    l,u=x;return {'A':(F(0),l),'U':(l,u),'B':(u,F(1))}
def overlap(a,b):return {(i,j):intersect(x,y) for i,x in parts(a).items() for j,y in parts(b).items()}
def persistent(c,w):
    return max(F(0),min(l for l,u in w)-max(u for l,u in c))+max(F(0),min(l for l,u in c)-max(u for l,u in w))
def observed_label(records,policy):
    last='U';at=None
    for r in records:
        z=r['label'];lag=int(r['lag'])
        if policy=='current' or z!='U' or (policy=='absent_only' and r['reason']!='absent'):
            last=z;at=lag if z!='U' else None
        yield last,at

def agg():return {m:{z:F(0) for z in Z} for m in METRICS}
def add(a,z,n,w):a['count'][z]+=n;a['MW'][z]+=w

def run(root,out):
    out.mkdir(parents=True,exist_ok=True)
    for n,h in INPUTS.items(): assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h,n
    primary=read(root/next(iter(INPUTS)));extra=read(root/list(INPUTS)[1]);assert len(primary)==44862 and len(extra)==14954
    groups=defaultdict(dict)
    for r in primary+extra:
        k=(r['plant_id'],r['generator_id']);rs=groups[r['cohort']].setdefault(k,{})
        i=int(r['lag']);assert i not in rs;assert r['label'] in Z
        if r['reason']=='absent':assert r['label']=='U' and all(not r[v] for v in ('endpoint_sheet','endpoint_row','endpoint_month_index','endpoint_technology'))
        rs[i]=r
    assert len(groups)==26 and sum(map(len,groups.values()))==14954
    for g in groups.values():
        for rs in g.values():
            assert set(rs)=={0,1,2,3}
            for col in ('baseline','horizon','baseline_row','technology','baseline_mw'):assert len({r[col] for r in rs.values()})==1
            assert F(rs[0]['baseline_mw'])>=0
    # Independently reconstruct all observed P/N/U triplets from the compact
    # four-lag stable and changed groups; not a second raw-data adjudication.
    compact=defaultdict(agg)
    for r in read(root/'monthly/inputs/fixed_groups.csv'):
        for i in range(4):add(compact[r['cohort'],i],r['label'],int(r['count']),F(r['total_mw']))
    for r in read(root/'monthly/inputs/changed_groups.csv'):
        n=int(r['multiplicity']);w=F(r['unit_mw'])*n
        for i,z in enumerate(r['trajectory']):add(compact[r['cohort'],i],z,n,w)
    current=defaultdict(agg)
    for c,g in groups.items():
        for rs in g.values():
            for i,r in rs.items():add(current[c,i],r['label'],1,F(r['baseline_mw']))
    assert dict(current)==dict(compact)
    cards=read(root/'monthly/expected/original_public_cards.csv');assert len(cards)==156
    for r in cards:
        a=current[r['cohort'],int(r['order'])][r['metric']]
        assert (a['P'],a['N'],a['U'],sum(a.values()))==tuple(F(r[k]) for k in ('P','Q','M','W'))
    # Compare the terminal labels on each fixed record, not just aggregates.
    terminal_same = 0
    refreshed = 0
    for g in groups.values():
        for rs in g.values():
            a=list(observed_label([rs[i] for i in CLOCKS['primary']], 'absent_only'))[-1]
            b=list(observed_label([rs[i] for i in CLOCKS['four_observed']], 'absent_only'))[-1]
            assert a[0]==b[0]
            terminal_same += 1
            refreshed += a[1]!=b[1]
    assert terminal_same==14954 and refreshed==29
    # Negative controls: explicit incompatible evidence clears the archive;
    # subsequent absence cannot restore an invalidated earlier label.
    def toy(labs):
        return [{'label':z,'reason':'absent' if r else 'present','lag':i} for i,(z,r) in enumerate(labs)]
    assert list(observed_label(toy([('P',False),('U',True),('U',False),('U',True)]),'absent_only'))==[('P',0),('P',0),('U',None),('U',None)]
    assert list(observed_label(toy([('N',False),('P',False),('U',True)]),'absent_only'))==[('N',0),('P',1),('P',1)]
    # Reason labels from the admitted parser, not inferred causes of disappearance.
    reasons=defaultdict(lambda:[0,F(0)])
    transitions=defaultdict(lambda:[0,F(0)])
    for c,g in groups.items():
        for rs in g.values():
            w=F(rs[0]['baseline_mw']);a,b=rs[0],rs[3]
            k=(a['label'],b['label']);transitions[k][0]+=1;transitions[k][1]+=w
            if a['label']!='U' and b['label']=='U':
                z=reasons[b['reason']];z[0]+=1;z[1]+=w
    assert reasons=={'absent':[45,F('3207.9')],'other_or_invalid_operating_date':[7,F('1041.6')],'technology_changed':[7,F('1089.9')]}
    assert sum(v[0] for v in transitions.values())==14954
    outputs=[];age_rows=[];summary=[];comparison=[];persist_rows=[]
    for clock,lags in CLOCKS.items():
        allagg={};age=defaultdict(lambda:[0,F(0)])
        for c,g in sorted(groups.items()):
            for pol in POLICIES:
                av={i:agg() for i in lags}
                for rs in g.values():
                    w=F(rs[0]['baseline_mw'])
                    for i,(z,at) in zip(lags,observed_label([rs[j] for j in lags],pol)):
                        add(av[i],z,1,w)
                        if pol=='absent_only' and i==3 and at is not None and at<i:
                            assert rs[i]['reason']=='absent' and rs[at]['label']==z
                            assert all(rs[j]['reason']=='absent' for j in lags if at<j<=i)
                            q=age[(z,at)];q[0]+=1;q[1]+=w
                        if pol=='absent_only' and rs[i]['reason']!='absent':assert z==rs[i]['label']
                for i in lags:
                    for m in METRICS:
                        a=av[i][m];l,u=hull(a);cur=current[c,i][m]
                        assert sum(a.values())==sum(cur.values())
                        if pol=='current':assert av[i]==current[c,i]
                        else:
                            cl,cu=hull(cur);assert cl<=l<=u<=cu
                        outputs.append(dict(clock=clock,policy=pol,cohort=c,metric=m,lag=i,P=str(a['P']),Q=str(a['N']),M=str(a['U']),W=str(sum(a.values())),L=str(l),U=str(u),width_pp=dec(100*(u-l)),side_50=side((l,u))))
                allagg[c,pol]=av
        for (z,at),(n,w) in sorted(age.items()):age_rows.append(dict(clock=clock,label=z,last_readout_lag=at,lag3_instances=n,baseline_MW=str(w)))
        for pol in POLICIES:
            persistent_n=0;persistent50=0
            for c in sorted(groups):
                a=allagg[c,pol];cs=[hull(a[i]['count']) for i in lags];ws=[hull(a[i]['MW']) for i in lags]
                plen=persistent(cs,ws);joint=[side(x)+side(y) for x,y in zip(cs,ws)];q=joint[0] in ('AB','BA') and len(set(joint))==1
                persistent_n+=plen>0;persistent50+=q
                persist_rows.append(dict(clock=clock,policy=pol,cohort=c,opposition_length_pp=dec(100*plen),opposition_length_exact=str(plen),persistent_at_50=q))
            for m in METRICS:
                widths=Counter();rev=0;common=0;u0=u3=F(0);mw0=mw3=F(0);same50=0;gain=F(0);gainpaths=0
                for c in sorted(groups):
                    a=allagg[c,pol];v0,v3=a[0][m],a[3][m];x0,x3=hull(v0),hull(v3);orig=hull(current[c,3][m]);delta=v3['U']-v0['U']
                    widths['widen' if delta>0 else 'narrow' if delta<0 else 'equal']+=1
                    u0+=v0['U'];u3+=v3['U'];mw0+=x0[1]-x0[0];mw3+=x3[1]-x3[0]
                    d=overlap(x0,x3);rev+=d['A','B']+d['B','A']>0
                    common+=side(x0)!='U' and all(side(hull(a[i][m]))==side(x0) for i in lags)
                    same50+=side(orig)==side(x3)
                    added=(orig[1]-orig[0])-(x3[1]-x3[0]);gain+=added;gainpaths+=added>0
                summary.append(dict(clock=clock,policy=pol,metric=m,widened=widths['widen'],narrowed=widths['narrow'],equal=widths['equal'],unresolved0=str(u0),unresolved3=str(u3),mean_width0_pp=dec(100*mw0/26),mean_width3_pp=dec(100*mw3/26),persistent_opposition=persistent_n,persistent_opposition50=persistent50,reversal_paths=rev,common50=common,lag3_same_as_current50=same50,lag3_gain_paths=gainpaths,mean_additional_certified_domain_pp=dec(100*gain/26)))
        # Exact intersections for current and archival rule on the same final reading.
        for c in sorted(groups):
            for m in METRICS:
                x=hull(current[c,3][m]);y=hull(allagg[c,'absent_only'][3][m]);d=overlap(x,y)
                assert sum(d.values())==1 and d['A','B']==d['B','A']==d['A','U']==d['B','U']==0
                comparison.append(dict(clock=clock,cohort=c,metric=m,additional_A_pp=dec(100*d['U','A']),additional_B_pp=dec(100*d['U','B']),additional_A_exact=str(d['U','A']),additional_B_exact=str(d['U','B']),same_at_50=side(x)==side(y)))
    q={(r['clock'],r['policy'],r['metric']):r for r in summary}
    for p,n,c,o in [('current',18,16,12),('absent_only',8,4,13),('all_U_stress',0,0,13)]:
        assert (q['primary',p,'MW']['widened'],q['primary',p,'count']['widened'],q['primary',p,'MW']['persistent_opposition'])==(n,c,o)
    assert all(q['primary','absent_only',m]['lag3_same_as_current50']==26 for m in METRICS)
    write(out/'policy_summary.csv',summary);write(out/'cohort_readouts.csv',outputs);write(out/'retained_age.csv',age_rows);write(out/'persistent_opposition.csv',persist_rows);write(out/'threshold_comparison.csv',comparison)
    write(out/'known_to_unresolved.csv',[dict(reason=k,instances=v[0],baseline_MW=str(v[1])) for k,v in sorted(reasons.items())])
    write(out/'endpoint_transitions.csv',[dict(start=k[0],end=k[1],instances=v[0],baseline_MW=str(v[1])) for k,v in sorted(transitions.items())])
    qa=dict(status='PASS',input_pin=PIN,verified_input_hashes=len(INPUTS),primary_rows=len(primary),intermediate_rows=len(extra),fixed_instances=14954,cohorts=26,original_cards_reconciled=len(cards),four_readout_metric_triplets_reconciled=len(compact)*2,terminal_absent_only_labels_equal_three_vs_four=terminal_same,retained_source_dates_refreshed=refreshed,policy_readout_rows=len(outputs),policy_threshold_comparisons=len(comparison),new_raw_workbook_extraction=False,scope='derived-ledger sensitivity; carried labels conditional on applicability, no independently verified outcomes')
    (out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n')
    print(json.dumps(qa,indent=2))
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit(__doc__)
    run(Path(sys.argv[1]),Path(sys.argv[2]))
