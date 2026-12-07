#!/usr/bin/env python3
"""Offline replay of the five archived sensitivity families.
Uses public selected fields and count summaries; expected outputs are
separate. No private archive URL, acquisition credential or raw clinical
contact field is required. All 5 families retain their historical scope.
"""
import argparse,csv,json,hashlib
from fractions import Fraction as F
from pathlib import Path
from collections import defaultdict
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--out',type=Path);a=p.parse_args()
if a.out is None:a.out=a.root/'outputs/restored_replay.json'
a.out.parent.mkdir(parents=True,exist_ok=True)
for r in json.loads((a.root/'input_manifest.json').read_text())['files']:
 assert hashlib.sha256((a.root/r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
def table(rel):
 with (a.root/rel).open() as f:return list(csv.DictReader(f))
def load(n):return n
FILES={
 (8,'government_normalized.csv'):'inputs/uk_path_records.csv',
 (8,'government_path_dependence.csv'):'expected/uk_path_summary.csv',
 (12,'R12_estimand_coverage_comparison.csv'):'inputs/eia_coverage_counts.csv',
 (15,'R15_paired_error_summary.csv'):'expected/eia_paired_summary.csv',
 (15,'R15_paired_error_bounds.csv'):'expected/eia_paired_bounds.csv',
 (15,'R15_window_benchmarks.csv'):'inputs/eia_prediction_windows.csv',
 (18,'uk_joint_rates.csv'):'expected/uk_joint_rates.csv',
 (31,'results/enrollment_count_bounds.csv'):'expected/enrollment_count_bounds.csv',
 (31,'results/exact_discordance_threshold_sets.csv'):'expected/exact_discordance_threshold_sets.csv'}
def rows(n,name):return table(FILES[n,name])
def union(xs):
 r=[]
 for lo,hi in sorted(xs):
  if lo>=hi:continue
  if r and lo<=r[-1][1]:r[-1]=(r[-1][0],max(r[-1][1],hi))
  else:r.append((lo,hi))
 return r
def length(xs):return sum((hi-lo for lo,hi in union(xs)),F(0))
def compare(x,printed):assert abs(100*x-F(printed))<=F(1,10**7),(x,printed)
# R8: reconstruct same-header four-vintage UK paths from frozen normalized records.
z8=load(8);yr={}
for year in range(2021,2025):
 rr=[r for r in rows(z8,'government_normalized.csv') if r['release_year']==str(year) and r['identity_eligible']=='True'];assert len({r['project_id'] for r in rr})==len(rr);yr[year]={r['project_id']:r for r in rr}
ids=set.intersection(*(set(v) for v in yr.values()));complete=[k for k in sorted(ids) if all(yr[y][k]['exact_day']!='' for y in yr)]
paths=[[int(yr[y][k]['exact_day']) for y in yr] for k in complete];diffs=[[b-a for a,b in zip(v,v[1:])] for v in paths]
a8=dict(matched_all_vintages=len(ids),complete_all_vintages=len(complete),endpoint_revision_n=sum(v[-1]!=v[0] for v in paths),any_intermediate_revision_n=sum(any(d) for d in diffs),fully_hidden_by_endpoints_n=sum(any(d) and sum(d)==0 for d in diffs),direction_reversal_n=sum(min(d)<0<max(d) for d in diffs),total_absolute_day_movement=sum(sum(map(abs,d)) for d in diffs),total_endpoint_absolute_day_movement=sum(abs(sum(d)) for d in diffs))
r8=[r for r in rows(z8,'government_path_dependence.csv') if r['first_release']=='2021' and r['last_release']=='2024' and r['group_type']=='all'];assert len(r8)==1
for k,v in a8.items():assert v==int(r8[0][k]),(k,v,r8[0][k])
# R12: independent reconstruction from count numerators and denominators
r12=rows(load(12),'R12_estimand_coverage_comparison.csv');assert len(r12)==220
cv1=[];cv2=[];reductions=[]
r12key=lambda r:tuple(r[k] for k in ['group','threshold_months','from_vintage','to_vintage'])
frozen12={r12key(r):r for r in table('expected/eia_coverage.csv')}
for r in r12:
 n=int(r['baseline_n']);x=F(int(r['revision_n']),n);y=F(int(r['displacement_n']),n)
 e=frozen12[r12key(r)]
 assert 0<=x<=y<=1;compare(x,e['revision_coverage_pct']);compare(y,e['displacement_coverage_pct']);compare(y-x,e['width_reduction_pp']);assert y>x
 cv1.append(x);cv2.append(y);reductions.append(y-x)
# R15: recompute fixed prediction paired loss extrema using frozen decimal inputs.
z15=load(15);r15=rows(z15,'R15_paired_error_summary.csv');bounds=rows(z15,'R15_paired_error_bounds.csv');win={(r['start'],r['horizon_months'],r['weight'],r['method']):r for r in rows(z15,'R15_window_benchmarks.csv')}
r15out=[];r15checks=0
for r in bounds:
 k=(r['start'],r['horizon_months'],r['weight']);p=win[(*k,r['candidate'])];q=win[(*k,r['benchmark'])];x=F(p['predicted_pct']);y=F(q['predicted_pct']);l=F(p['lower_pct']);u=F(p['upper_pct']);assert (l,u)==(F(q['lower_pct']),F(q['upper_pct']))
 d=lambda z:abs(x-z)-abs(y-z)
 lo,hi=sorted([d(l),d(u)])
 assert abs(lo-F(r['delta_lower_pp']))<F(1,10**7) and abs(hi-F(r['delta_upper_pp']))<F(1,10**7);r15checks+=2
for b in ['plan_100','fixed_50']:
 for h in ['3','6']:
  q=[r for r in r15 if r['weight']=='mw' and r['candidate']=='historical_technology' and r['benchmark']==b and r['horizon_months']==h];assert len(q)==1;q=q[0]
  rr=[r for r in bounds if r['weight']=='mw' and r['candidate']=='historical_technology' and r['benchmark']==b and r['horizon_months']==h];n=len(rr);better=sum(F(r['delta_upper_pp'])<0 for r in rr);worse=sum(F(r['delta_lower_pp'])>0 for r in rr);assert (n,better,worse)==tuple(int(q[k]) for k in ['windows','better','worse']);r15out.append(dict(benchmark=b,horizon=h,windows=n,better=better,worse=worse))
assert [(r['better'],r['worse']) for r in r15out]==[(6,0),(4,0),(5,1),(2,2)]
# R18: check sign-based all-group conditional limits (not NASA results)
r18=[r for r in rows(load(18),'uk_joint_rates.csv') if r['scope']=='available_ID_baseline' and r['group']=='ALL' and r['cost_threshold_pct']=='0' and r['schedule_threshold_days']=='0'];assert len(r18)==3
r18_out=[]
for r in r18:
 yr=r['period'][:4];pairs=[]
 for q in table('inputs/uk_cost_schedule_records.csv'):
  if q['from_year']!=yr:continue
  c=None if q['old_cost_m']=='' or q['new_cost_m']=='' else int(F(q['new_cost_m'])>F(q['old_cost_m']))
  d=None if q['revision_days']=='' else int(F(q['revision_days'])>0)
  pairs.append((c,d))
 m=sum(c==1 and d==0 for c,d in pairs);h=sum(c==1 and d==1 for c,d in pairs)
 pm=sum(c!=0 and d!=1 for c,d in pairs);ph=sum(c!=0 and d!=0 for c,d in pairs)
 assert (m,h,pm,ph)==tuple(int(r[k]) for k in ['formal_cost_only_count_lo','formal_cost_hit_count_lo','formal_cost_only_count_hi','formal_cost_hit_count_hi'])
 lo=F(m,m+ph);hi=F(pm,pm+h);compare(lo,r['formal_cost_missed_lo_pct']);compare(hi,r['formal_cost_missed_hi_pct']);r18_out.append(dict(period=r['period'],lo_pct=float(100*lo),hi_pct=float(100*hi)))
# R31: reconstitute from separately stored frozen version-zero weights and posting-clock labels.
weights={r['nct_id']:int(r['planned_enrollment']) for r in table('inputs/clinical_planned_enrollment.csv')}
z31=31
labels=table('inputs/clinical_posting_labels.csv');g=defaultdict(list)
for r in labels:
 if r['clock']=='post':g[(r['cohort'],int(r['day']))].append((r['nct_id'],r['filtered_label']))
assert len(g)==10 and sum(map(len,g.values()))==370
frozen={(r['cohort'],int(r['day'])):r for r in rows(z31,'results/enrollment_count_bounds.csv')};sets=defaultdict(list)
for r in rows(z31,'results/exact_discordance_threshold_sets.csv'):sets[(r['cohort'],int(r['day']),r['kind'])].append((F(r['lower_exclusive']),F(r['upper_inclusive'])))
def calc(labs):
 n=len(labs);W=sum(w for _,w in labs);p=sum(y=='+' for y,w in labs);P=sum(w for y,w in labs if y=='+');u=[w for y,w in labs if y=='?'];m=len(u);M=sum(u);assert all(y in '+-?' for y,w in labs)
 # Integer bitset DP for exact possible sums at every cardinality, independent from original set-of-sums implementation
 dp=[1]+[0]*m
 for i,w in enumerate(u):
  for k in range(i+1,0,-1):dp[k]|=dp[k-1]<<w
 gaps=[];pw=[];pc=[]
 for k,mask in enumerate(dp):
  assert mask;lo=(mask&-mask).bit_length()-1;hi=mask.bit_length()-1;c=F(p+k,n);l=F(P+lo,W);h=F(P+hi,W);gaps.extend([l-c,h-c]);pw.append((c,h));pc.append((l,c))
 cl,cu=F(p,n),F(p+m,n);wl,wu=F(P,W),F(P+M,W)
 d=dict(n=n,baseline_planned_enrollment=W,positive_count=p,unknown_count=m,positive_enrollment=P,unknown_enrollment=M)
 v=dict(count_L_pct=cl,count_U_pct=cu,enrollment_L_pct=wl,enrollment_U_pct=wu,sharp_gap_L_pp=min(gaps),sharp_gap_U_pp=max(gaps),possible_discordance_threshold_length_pct=length(pw+pc),guaranteed_discordance_threshold_length_pct=length([(cu,wl),(wu,cl)]))
 return d,v,{'possible_w':union(pw),'possible_c':union(pc),'guaranteed_w':union([(cu,wl)]),'guaranteed_c':union([(wu,cl)])}
cell=[];checks=0;union_checks=0
for key,rr in sorted(g.items()):
 assert len(rr)==(36 if key[0]=='2019-01' else 38) and len({r[0] for r in rr})==len(rr)
 d,v,s=calc([(y,weights[k]) for k,y in rr]);r=frozen[key]
 for k,x in d.items():assert x==int(r[k]);checks+=1
 for k,x in v.items():compare(x,r[k]);checks+=1
 for k,x in s.items():assert x==sets[(*key,k)];union_checks+=1
 assert v['sharp_gap_L_pp']<0<v['sharp_gap_U_pp'] and v['possible_discordance_threshold_length_pct']>0 and v['guaranteed_discordance_threshold_length_pct']==0
 cell.append(dict(cohort=key[0],day=key[1],**d,**{k:float(100*x) for k,x in v.items()}))
res={'status':'PASS','scope':'selected-field and aggregate-input replay of archived sensitivity families','R8':a8,'R12':{'cells':len(r12),'mean_revision_coverage_pct':float(100*sum(cv1)/len(cv1)),'mean_displacement_coverage_pct':float(100*sum(cv2)/len(cv2)),'min_width_reduction_pp':float(100*min(reductions)),'max_width_reduction_pp':float(100*max(reductions)),'mean_width_reduction_pp':float(100*sum(reductions)/len(reductions))},'R15':{'paired_rows':len(bounds),'endpoint_checks':r15checks,'decimal_tolerance_pp':1e-7,'results':r15out},'R18':r18_out,'R31':{'cells':len(cell),'fixed_study_instances':370,'scalar_checks':checks,'exact_direction_union_checks':union_checks,'gap_sign_identified':0,'possible_discordance':10,'guaranteed_discordance':0,'cell_results':cell}}
frozen=json.loads((a.root/'expected/restored_replay.json').read_text())
for family in ['R8','R12','R15','R18','R31']:assert res[family]==frozen[family],family
a.out.write_text(json.dumps(res,indent=2)+'\n');print(json.dumps({k:v if k!='R31' else {k:x for k,x in v.items() if k!='cell_results'} for k,v in res.items()},indent=2))
