"""Reclassify the fixed clinical cohort and mirror from published selected fields.

This is a field-level replay. It does not claim to re-download historical
responses or establish their first public availability. All dates are frozen.
"""
from pathlib import Path
import csv,gzip,hashlib,json,collections,calendar,datetime as dt,re
from methods import D,T,DAYS,fixed,eligible,select,classify,classify_enum,csvout,date_interval,revision
R=Path(__file__).resolve().parent; I=R/'inputs'; O=R/'results'; O.mkdir(exist_ok=True)
read=lambda p:list(csv.DictReader(p.open(newline='',encoding='utf-8')))
for line in (R/'frozen_SHA256SUMS.txt').read_text().splitlines():
    h,n=line.split('  ',1);assert hashlib.sha256((R/n).read_bytes()).hexdigest()==h,n
ledger=json.loads(gzip.decompress((I/'selected_version_fields.json.gz').read_bytes()))
register=json.loads((I/'source_archive_register.json').read_text())
by=collections.defaultdict(list)
for r in ledger:by[r['nct_id']].append(r)
assert len(by)==300 and len(ledger)==1889
reg={r['nct_id']:r for r in register};assert set(reg)==set(by)
for k,vs in by.items():
    vs.sort(key=lambda x:x['version'])
    assert [v['version'] for v in vs]==list(range(reg[k]['versions']))
    assert all(v['first_post_roster']==reg[k]['first_post_roster'] for v in vs)
ids=sorted(k for k,vs in by.items() if fixed(vs[0],D(reg[k]['first_post_roster'])))
assert collections.Counter(reg[k]['cohort'] for k in ids)=={'2019-01':36,'2022-01':38}
flags={(r['nct_id'],int(r['version'])) for r in read(I/'review_flags_fixed_cohort.csv')}
assert len(flags)==3 and all(k in ids for k,v in flags)
all_flags=json.loads((I/'review_not_passed_flags.json').read_text())
full_flags={(r['nct_id'],r['version']) for r in all_flags}
assert len(full_flags)==14 and flags=={x for x in full_flags if x[0] in ids}
for k,vs in by.items():
    for v in vs:v['review_flag']=(k,v['version']) in full_flags
readouts=[];enumeration_checks=0
for k in ids:
    r=reg[k];vs=by[k];s=D(r['first_post_roster'])
    for t in DAYS:
        for clock in ('post','submit'):
            a=select(vs,s+T(days=t),clock,False);f=select(vs,s+T(days=t),clock,True)
            al=classify(a,s,t);fl=classify(f,s,t)
            assert al==classify_enum(a,s,t) and fl==classify_enum(f,s,t);enumeration_checks+=2
            readouts.append(dict(cohort=r['cohort'],nct_id=k,day=t,clock=clock,all_version=a['version'] if a else '',filtered_version=f['version'] if f else '',all_label=al,filtered_label=fl))
summary=[];transitions=[]
for c in ('2019-01','2022-01'):
    for t in DAYS:
        for clock in ('post','submit'):
            q=[r for r in readouts if (r['cohort'],r['day'],r['clock'])==(c,t,clock)]
            counts=collections.Counter(r['filtered_label'] for r in q);n=len(q);p=counts['+'];m=counts['?']
            summary.append(dict(cohort=c,day=t,clock=clock,n=n,positive=p,negative=counts['-'],unknown=m,lower_pct=100*p/n,upper_pct=100*(p+m)/n,version_changes=sum(r['all_version']!=r['filtered_version'] for r in q),label_changes=sum(r['all_label']!=r['filtered_label'] for r in q)))
    for a,b in zip(DAYS,DAYS[1:]):
        x={r['nct_id']:r['filtered_label'] for r in readouts if (r['cohort'],r['clock'],r['day'])==(c,'post',a)}
        y={r['nct_id']:r['filtered_label'] for r in readouts if (r['cohort'],r['clock'],r['day'])==(c,'post',b)}
        assert x.keys()==y.keys();ct=collections.Counter((x[k],y[k]) for k in x)
        transitions.append(dict(cohort=c,day_from=a,day_to=b,newly_known=ct['?','+']+ct['?','-'],newly_unknown=ct['+','?']+ct['-','?'],direct_flip=ct['+','-']+ct['-','+']))
for name,rows in [('raw_milestone_readout.csv',readouts),('milestone_summary.csv',summary),('transitions.csv',transitions)]:
    csvout(O/name,rows);assert read(O/name)==read(R/'expected'/name),name
# Mirror: preserve source date precision instead of treating an SQL day as exact.
def source_interval(s):
    if re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?',s):return date_interval(s)
    for fmt in ('%B %d, %Y','%B %Y','%b %d, %Y','%b %Y'):
        try:d=dt.datetime.strptime(s,fmt).date()
        except ValueError:continue
        return (d,dt.date(d.year,d.month,calendar.monthrange(d.year,d.month)[1])) if fmt.endswith('%B %Y') or fmt.endswith('%b %Y') else (d,d)
    raise ValueError(s)
mirror=read(I/'mirror_selected_fields.csv');expected={r['nct_id']:r for r in read(R/'expected/mirror_comparisons.csv')}
assert len(mirror)==74 and {r['nct_id'] for r in mirror}==set(ids)
outrows=[]
for row in sorted(mirror,key=lambda r:r['nct_id']):
    k=row['nct_id'];vs=[v for v in by[k] if not v['review_flag']];mp=D(row['last_update_posted_date'])
    matched=[v for v in vs if D(v['last_update_post']['date'])==mp];assert len(matched)==1
    v=matched[0];p=v['primary_completion_date'];a,b=source_interval(row['primary_completion_month_year']);c,d=source_interval(p['date'])
    assert (a,b)==(c,d) and a<=D(row['primary_completion_date'])<=b
    assert v['study_first_post']['date']==row['study_first_posted_date'] and v['study_type']==row['study_type'].upper()
    assert p['type']=={'Actual':'ACTUAL','Anticipated':'ESTIMATED'}[row['primary_completion_date_type']]
    e=expected[k];assert e['matched_version']==str(v['version']) and e['mirror_post']==mp.isoformat() and e['status']=='EXACT_DATE_AND_METADATA'
    successors=[D(x['last_update_post']['date']) for x in vs if D(x['last_update_post']['date'])>mp]
    nxt=min(successors) if successors else None
    cutoff=D('2020-05-01' if reg[k]['cohort']=='2019-01' else '2023-05-01')
    latest=lambda day:max((x for x in vs if D(x['last_update_post']['date'])<=day),key=lambda x:(x['last_update_post']['date'],x['version']))
    outrows.append(dict(nct_id=k,cohort=reg[k]['cohort'],mirror_post=mp.isoformat(),version=v['version'],precision='day' if a==b else 'month_or_year',completion_type=p['type'],next_admitted_post=nxt.isoformat() if nxt else '',matches_requested_may=int(latest(cutoff)['version']==v['version']),matches_publication_day=int(latest(D('2023-10-31'))['version']==v['version']),exact_fields=1))
lo=max(D(r['mirror_post']) for r in outrows);hi=min(D(r['next_admitted_post']) for r in outrows if r['next_admitted_post']);assert lo<hi
csvout(O/'mirror_field_replay.csv',outrows)
mirror_summary=[]
for c in ('2019-01','2022-01','All'):
    q=[r for r in outrows if c=='All' or r['cohort']==c]
    mirror_summary.append(dict(cohort=c,n=len(q),exact_fields=sum(r['exact_fields'] for r in q),day_precision=sum(r['precision']=='day' for r in q),partial_precision=sum(r['precision']!='day' for r in q),actual=sum(r['completion_type']=='ACTUAL' for r in q),estimated=sum(r['completion_type']=='ESTIMATED' for r in q),same_may_version=sum(r['matches_requested_may'] for r in q),same_catalog_publication_version=sum(r['matches_publication_day'] for r in q)))
csvout(O/'mirror_cohort_summary.csv',mirror_summary)
# The exploratory estimated-date pilot uses all eligible baseline studies.
pilot=[];exact=[];clock_rows=[]
def stats(co,th,labs):
    ct=collections.Counter(labs);n=len(labs);p=ct['+'];q=ct['-'];u=ct['?'];k=p+q
    return dict(cohort=co,threshold_days=th,baseline_n=n,positive=p,negative=q,unresolved=u,known_n=k,conditional_percent=100*p/k,lower_percent=100*p/n,upper_percent=100*(p+u)/n,width_pp=100*u/n)
for co in ('2019-01','2022-01'):
    cases=[]
    for k,vs in by.items():
        b=vs[0]
        if b['cohort']!=co or not eligible(b):continue
        cut=D(b['first_post_roster'])+T(days=365)
        a=select(vs,cut,'post',True);sub=select(vs,cut,'submit',True);unfiltered=select(vs,cut,'post',False)
        cases.append((k,b,a,sub,unfiltered))
    for th in (90,180,365):
        labs=[];ex=[];estimated=0
        for k,b,a,sub,unfiltered in cases:
            bi=date_interval(b['primary_completion_date']['date']);lab=revision(a,bi,th);labs.append(lab)
            pi=(a or {}).get('primary_completion_date') or {};ai=date_interval(pi.get('date'))
            comparable=a is not None and a.get('study_type')=='INTERVENTIONAL' and pi.get('type')=='ESTIMATED' and ai is not None
            estimated+=comparable
            if comparable and bi[0]==bi[1] and ai[0]==ai[1]:ex.append(lab)
        out=stats(co,th,labs)
        pilot.append(dict(cohort=co,threshold_days=th,same_estimated_n=estimated,date_precision_unresolved=estimated-out['known_n'],**{k:v for k,v in out.items() if k not in ('cohort','threshold_days')}))
        exact.append(stats(co,th,ex))
    changed=filter_changed=label_changed=filter_labels=0
    for k,b,a,sub,unfiltered in cases:
        bi=date_interval(b['primary_completion_date']['date'])
        version=lambda x:x['version'] if x else None
        changed+=version(a)!=version(sub);filter_changed+=version(a)!=version(unfiltered)
        label_changed+=revision(a,bi,180)!=revision(sub,bi,180);filter_labels+=revision(a,bi,180)!=revision(unfiltered,bi,180)
    # The original reason diagnostic is checked separately through its unchanged labels;
    # no new reason category is inferred from a missing historical response.
    clock_rows.append(dict(cohort=co,version_changed=changed,label180_changed=label_changed,review_filter_version_changed=filter_changed,review_filter_label180_changed=filter_labels))
for name,rows in [('revision_thresholds.csv',pilot),('exact_day_sensitivity.csv',exact)]:
    csvout(O/name,rows)
    got=read(O/name);ref=read(R/'expected'/name);assert len(got)==len(ref)==6
    for a,b in zip(got,ref):
        for k,v in a.items():
            assert v==b[k] or abs(float(v)-float(b[k]))<1e-12,(name,k,v,b[k])
ref=read(R/'expected/clock_sensitivity.csv')
for a,b in zip(clock_rows,ref):
    for k,v in a.items():assert str(v)==b[k],(k,v,b[k])
csvout(O/'pilot_clock_sensitivity.csv',clock_rows)
qa=dict(status='PASS',scope='Public selected-field replay; original raw ZIPs and full external mirror were not re-downloaded in this run',selected_studies=300,selected_versions=1889,fixed_cohort_studies=74,fixed_cohort_versions=sum(len(by[k]) for k in ids),review_flags_in_fixed_cohort=3,milestone_readouts=len(readouts),interval_enumeration_checks=enumeration_checks,matched_frozen_output_files=3,mirror_field_matches=74,conditional_common_start=lo.isoformat(),conditional_common_end_inclusive=(hi-T(days=1)).isoformat(),source_capture_day=None)
qa.update(review_flags_in_all_selected_histories=14,pilot_eligible_studies=[96,98],pilot_threshold_cells=6,pilot_exact_day_cells=6,pilot_clock_groups=2)
(O/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
