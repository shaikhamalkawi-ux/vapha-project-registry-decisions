#!/usr/bin/env python3
"""R19: fixed-cohort information-width audit. Standard library; exact rational arithmetic."""
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict, Counter
from itertools import product
import csv, gzip, io, json, math, hashlib, zipfile, argparse
ROOT=Path(__file__).resolve().parents[1]
def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for x in iter(lambda:f.read(1024*1024),b''):h.update(x)
 return h.hexdigest()
def read(p):
 with (gzip.open(p,'rt',encoding='utf-8-sig',newline='') if p.suffix=='.gz' else p.open(encoding='utf-8-sig',newline='')) as f:return list(csv.DictReader(f))
def write(name, rows):
 assert rows
 with (ROOT/'outputs'/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def num(f):return float(f)
def pct(f):return float(100*f)
def y(x):return 'U' if x=='' else ('1' if F(x)==1 else '0')
def width(rows, w):
 W=sum((w(r) for r in rows),F(0)); M=sum((w(r) for r in rows if r['label']=='U'),F(0)); P=sum((w(r) for r in rows if r['label']=='1'),F(0));assert W>0
 return W,M,P

def budget(source,period,h,lag,group,unit,rows, w):
 W,M,P=width(rows,w); u=sorted((w(r) for r in rows if r['label']=='U'),reverse=True)
 assert sum(u)==M
 out=[]
 for tol in (1,5,10):
  # <= tolerance pp, hypothetical successful binary resolutions, equal per-record review cost
  target=F(tol,100)*W; k=0; rem=M
  while rem>target:
   rem-=u[k];k+=1
  assert k==0 or rem+u[k-1]>target
  out.append(dict(source=source,period=period,horizon=h,lag=lag,group=group,weight=unit,n=len(rows),unresolved_n=len(u),baseline_weight=num(W),positive_weight=num(P),unresolved_weight=num(M),lower_pct=pct(P/W),upper_pct=pct((P+M)/W),width_pp=pct(M/W),target_width_pp=tol,min_successful_resolutions=k,share_unknown_reviewed_pct=(pct(F(k,len(u))) if u else 0),share_baseline_reviewed_pct=pct(F(k,len(rows))),remaining_width_pp=pct(rem/W),previous_width_pp=pct((rem+u[k-1])/W) if k else '',scope='fixed-cohort formal binary completions; hypothetical equal-cost successful resolution'))
 return out

def main():
 E=read(ROOT/'inputs/eia_readout.csv.gz'); G=read(ROOT/'inputs/uk_revision.csv'); S=read(ROOT/'inputs/gem_coverage.csv'); A=read(ROOT/'inputs/eia_aggregate.csv')
 assert len(E)==44862 and len(G)==656 and len(S)==32
 ek={}; slices=defaultdict(list)
 for r in E:
  k=(r['start'],int(r['h']),r['key'],int(r['lag']));assert k not in ek
  assert r['y'] in ('','0','1','0.0','1.0') and F(r['mw'])>0
  r['label']=y(r['y']);r['w']=F(r['mw']);ek[k]=r
  for group in ('All',r['group']):slices[(r['start'],int(r['h']),int(r['lag']),group)].append(r)
 # reconcile every inherited count/weight aggregate
 assert len(A)==len(slices)==390
 for a in A:
  rr=slices[(a['start'],int(a['horizon_months']),int(a['lag']),a['group'])]
  assert len(rr)==int(a['baseline_n'])
  for kind,lab in [('yes','1'),('no','0'),('unknown','U')]:
   ss=[r for r in rr if r['label']==lab]; assert len(ss)==int(a[kind+'_n']);assert abs(float(sum((r['w'] for r in ss),F(0)))-float(a[kind+'_mw']))<1e-6
  assert abs(float(sum(r['w'] for r in rr))-float(a['baseline_mw']))<1e-6
 # cohort and label transition exact identity
 cohorts=defaultdict(list)
 for (st,h,key,lag),r in ek.items():
  if lag!=0:continue
  rr=[ek[(st,h,key,j)] for j in (0,1,3)]
  assert all(tuple(z[q] for q in ('mw','group','technology','lead','horizon'))==tuple(r[q] for q in ('mw','group','technology','lead','horizon')) for z in rr)
  cohorts[(st,h)].append(rr)
 assert len(cohorts)==26 and sum(map(len,cohorts.values()))==14954
 matrix=[]; lagwin=[]; recheck=[]; budgets=[]; sums=defaultdict(lambda:defaultdict(lambda:[0,F(0)]))
 for (st,h),rows in sorted(cohorts.items()):
  for ai,bi,al,bl in [(0,1,0,1),(0,2,0,3),(1,2,1,3)]:
   cnt=Counter((rr[ai]['label'],rr[bi]['label']) for rr in rows)
   mw=defaultdict(F)
   for rr in rows:mw[(rr[ai]['label'],rr[bi]['label'])]+=rr[0]['w']
   for a,b in product('01U',repeat=2):
    matrix.append(dict(start=st,horizon_months=h,lag_from=al,lag_to=bl,from_label=a,to_label=b,n=cnt[a,b],mw=num(mw[a,b])))
    for H in (h,'All_horizons'):
     v=sums[(H,al,bl)][a,b];v[0]+=cnt[a,b];v[1]+=mw[a,b]
   W=sum(rr[0]['w'] for rr in rows); N=len(rows)
   first=[rr[ai] for rr in rows];second=[rr[bi] for rr in rows]
   _,m0,p0=width(first,lambda r:r['w']);_,m1,p1=width(second,lambda r:r['w'])
   n0=sum(cnt['U',b] for b in '01U');n1=sum(cnt[a,'U'] for a in '01U')
   gained=cnt['U','0']+cnt['U','1'];lost=cnt['0','U']+cnt['1','U'];changed=cnt['0','1']+cnt['1','0']; assert n1-n0==lost-gained
   gainmw=mw['U','0']+mw['U','1'];lossmw=mw['0','U']+mw['1','U'];assert m1-m0==lossmw-gainmw
   lagwin.append(dict(start=st,horizon_months=h,lag_from=al,lag_to=bl,n=N,baseline_mw=num(W),unknown_from=n0,unknown_to=n1,newly_known=gained,newly_unresolved=lost,changed_known=changed,newly_known_mw=num(gainmw),newly_unresolved_mw=num(lossmw),width_count_from_pp=pct(F(n0,N)),width_count_to_pp=pct(F(n1,N)),width_count_change_pp=pct(F(n1-n0,N)),width_mw_from_pp=pct(m0/W),width_mw_to_pp=pct(m1/W),width_mw_change_pp=pct((m1-m0)/W),lower_mw_from_pct=pct(p0/W),lower_mw_to_pct=pct(p1/W),upper_mw_from_pct=pct((p0+m0)/W),upper_mw_to_pct=pct((p1+m1)/W),width_mw_direction='wider' if m1>m0 else 'narrower' if m1<m0 else 'same',width_count_direction='wider' if n1>n0 else 'narrower' if n1<n0 else 'same'))
   if al==0 and bl==3 and n0:
    # 25% of initially unresolved identities; ordering uses only baseline weight and ID.
    unk=sorted((rr for rr in rows if rr[0]['label']=='U'),key=lambda rr:(-rr[0]['w'],rr[0]['key']));k=math.ceil(len(unk)/4);chosen=unk[:k]
    total_success=sum((rr[0]['w'] for rr in unk if rr[2]['label']!='U'),F(0));chosen_success=sum((rr[0]['w'] for rr in chosen if rr[2]['label']!='U'),F(0));ideal=sum((rr[0]['w'] for rr in chosen),F(0));rand=F(k,len(unk))*total_success
    recheck.append(dict(start=st,horizon_months=h,unresolved_n=n0,review_budget=k,baseline_mw=num(W),ideal_width_reduction_pp=pct(ideal/W),later_known_selected_n=sum(rr[2]['label']!='U' for rr in chosen),later_known_selected_mw=num(chosen_success),later_known_all_mw=num(total_success),later_known_selected_weight_pp=pct(chosen_success/W),random_expected_later_known_weight_pp=pct(rand/W),top_vs_random='higher' if chosen_success>rand else 'lower' if chosen_success<rand else 'equal',scope='later readout availability only; not successful resolution of earlier vintage'))
 for (st,h,lag,group),rows in sorted(slices.items()):
  if lag not in (0,3):continue
  for unit,w in [('count',lambda r:F(1)),('MW',lambda r:r['w'])]:budgets+=budget('EIA-860M',st,h,lag,group,unit,rows,w)
 for yr in sorted({r['from_year'] for r in G}):
  rows=[r for r in G if r['from_year']==yr]; assert len({r['id'] for r in rows})==len(rows)
  for r in rows:r['label']='U' if not r['revision_days'] else '1' if F(r['revision_days'])>=180 else '0'
  budgets+=budget('UK GMPP',yr+'-'+str(int(yr)+1),'180-day later revision','annual','All','count',rows,lambda r:F(1))
 for r in S:
  if r['scope']!='technology_total':continue
  n=int(r['prospective_phase_or_unit_rows']);u=int(r['unknown_start_year']);p=int(r['known_with_start_year_le_2030']);assert 0<=p<=n-u
  rows=[{'label':'1'}]*p+[{'label':'0'}]*(n-u-p)+[{'label':'U'}]*u
  budgets+=budget('GEM',r['constituent_release_month'],'start year <=2030','snapshot',r['group'],'count',rows,lambda r:F(1))
 agg=[]
 for (h,al,bl),cells in sorted(sums.items(),key=lambda kv:(str(kv[0][0]),kv[0][1],kv[0][2])):
  for (a,b),(n,w) in sorted(cells.items()):agg.append(dict(horizon_months=h,lag_from=al,lag_to=bl,from_label=a,to_label=b,n=n,mw=num(w)))
 write('lag_transition_ledger.csv',matrix);write('lag_transition_summary.csv',agg);write('lag_window_audit.csv',lagwin);write('resolution_budget.csv',budgets);write('later_recheck.csv',recheck)
 a03=[x for x in lagwin if x['lag_from']==0 and x['lag_to']==3]; t=sums['All_horizons',0,3]
 summary=dict(eia_inherited_classifications=len(E),eia_aggregate_reconciled=len(A),fixed_cohorts=len(cohorts),baseline_window_instances=sum(map(len,cohorts.values())),unknown_at_deadline=sum(t['U',b][0] for b in '01U'),unknown_lag3=sum(t[a,'U'][0] for a in '01U'),newly_known=sum(t['U',b][0] for b in '01'),newly_unresolved=sum(t[a,'U'][0] for a in '01'),known_labels_changed=t['0','1'][0]+t['1','0'][0],newly_known_mw=num(sum(t['U',b][1] for b in '01')),newly_unresolved_mw=num(sum(t[a,'U'][1] for a in '01')),lag3_count_width_directions=dict(Counter(x['width_count_direction'] for x in a03)),lag3_mw_width_directions=dict(Counter(x['width_mw_direction'] for x in a03)),recheck_cases=len(recheck),recheck_directions=dict(Counter(x['top_vs_random'] for x in recheck)),recheck_selected_newly_known=sum(x['later_known_selected_n'] for x in recheck),resolution_budget_cells=len(budgets),scope='repeated generator-window instances, not independent projects or a pooled population rate; later labels may revise earlier labels')
 (ROOT/'outputs'/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
