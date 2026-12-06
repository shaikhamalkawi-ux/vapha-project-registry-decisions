"""Derived-input replay, Python 3 standard library. Not original-source extraction."""
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict,Counter
from itertools import product,combinations
from functools import lru_cache
from statistics import median
import csv,json,hashlib
R=Path(__file__).resolve().parent; I=R/'data'; O=R/'results'; E=R/'expected';O.mkdir(exist_ok=True)
read=lambda p:list(csv.DictReader(p.open(newline='',encoding='utf-8-sig')))
def write(name,rows):
 with (O/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def check(name,rows):
 write(name,rows); a=read(O/name); b=read(E/name);assert a==b,(name,len(a),len(b),next(((x,y) for x,y in zip(a,b) if x!=y),None));return len(a)
def pp(x):return f'{100*float(x):.8f}'
def avg(x):return sum(x,F(0))/len(x)
def dec(l,u,t):return 'A' if l>=t else 'B' if u<t else 'U'
# Verify frozen input and expected reference digests, not just expected outputs.
for line in (R/'frozen_SHA256SUMS.txt').read_text().splitlines():
 h,n=line.split('  ',1);assert hashlib.sha256((R/n).read_bytes()).hexdigest()==h,n
cards=read(I/'card_aggregates.csv');assert len(cards)==len({c['card'] for c in cards})==156
paths=defaultdict(dict);groups=defaultdict(list)
for c in cards:
 p,q,m,w=(F(c[k]) for k in ('P','Q','M','W'));assert p+q+m==w and p>=0 and q>=0 and m>=0 and w>m
 c.update(L=p/w,U=(p+m)/w,K=p/(w-m));groups[c['group']].append(c)
 if c['path']:paths[c['path'],c['metric']][int(c['order'])]=c
same=[]
for g,cs in sorted(groups.items()):
 widths=[c['U']-c['L'] for c in cs];pos=[c['K']-c['L'] for c in cs]
 same.append(dict(group=g,cards=len(cs),cards_nonzero_width=sum(x>0 for x in widths),mean_point_only_domain_pp=pp(avg(widths)),median_point_only_domain_pp=pp(median(widths)),min_pp=pp(min(widths)),max_pp=pp(max(widths)),mean_positive_extra_pp=pp(avg(pos)),mean_negative_extra_pp=pp(avg(widths)-avg(pos))))
qa={'same_vintage_summary_rows':check('same_vintage_summary.csv',same),'card_arithmetic':len(cards)}
rows=[];fields=[a+'_'+b for a in ['extra','issued'] for b in ['same','opposite','unresolved']]
for (path,metric),cs in sorted(paths.items()):
 b=cs[max(cs)];g=b['group'];end=max(cs);primary=0 if g.startswith('EIA') else 455
 assert set(cs)==({0,1,3} if g.startswith('EIA') else {365,395,455,545,730});assert len({F(c['W']) for c in cs.values()})==1
 for start,a in sorted(cs.items()):
  if start==end:continue
  l,u,l1,u1=a['L'],a['U'],b['L'],b['U']
  for pol,p in [('known_case',a['K']),('lower',l),('midrange',(l+u)/2),('upper',u)]:
   measures=dict.fromkeys(fields,F(0));cuts=sorted({F(0),F(1),l,u,l1,u1,p})
   for x,y in zip(cuts,cuts[1:]):
    t=(x+y)/2;early=dec(l,u,t);late=dec(l1,u1,t);pred='A' if t<=p else 'B';pre='extra' if early=='U' else 'issued';rel='unresolved' if late=='U' else 'same' if pred==late else 'opposite';measures[pre+'_'+rel]+=y-x
   assert sum(measures.values())==1 and sum(measures[k] for k in fields[:3])==u-l
   r=dict(group=g,path=path,metric=metric,start=start,end=end,design='PRIMARY' if start==primary else 'SENSITIVITY',policy=pol,early_L=str(l),early_U=str(u),early_point=str(p),later_L=str(l1),later_U=str(u1),extra_domain=str(u-l),issued_domain=str(1-u+l));r.update({k:str(v) for k,v in measures.items()});rows.append(r)
assert len(paths)==52;qa['temporal_paths']=len(paths);qa['policy_comparisons']=check('temporal_path_comparison.csv',rows)
summary=[];fs=['extra_domain','issued_domain']+fields
for g,start,pol in sorted({(r['group'],r['start'],r['policy']) for r in rows}):
 rs=[r for r in rows if (r['group'],r['start'],r['policy'])==(g,start,pol)];sums={k:sum((F(r[k]) for r in rs),F(0)) for k in fs};n=len(rs)
 r=dict(group=g,start=start,end=rs[0]['end'],design=rs[0]['design'],policy=pol,paths=n,paths_extra_opposite=sum(F(r['extra_opposite'])>0 for r in rs),paths_issued_opposite=sum(F(r['issued_opposite'])>0 for r in rs));r.update({k+'_mean_pp':pp(v/n) for k,v in sums.items()});r.update({k+'_share_of_extra_pct':pp(sums[k]/sums['extra_domain']) if sums['extra_domain'] else '' for k in fields[:3]});r['point_total_opposite_mean_pp']=pp((sums['issued_opposite']+sums['extra_opposite'])/n);summary.append(r)
qa['temporal_summary_rows']=check('temporal_summary.csv',summary)
# Additional reported EIA findings from the same aggregates (not new observations).
widths=Counter();persistent=0;rev=0
for (path,metric),cs in paths.items():
 if 0 not in cs or not cs[0]['group'].startswith('EIA'):continue
 a,b=cs[0],cs[3];d=(b['U']-b['L'])-(a['U']-a['L']);
 if metric=='MW':widths['wider' if d>0 else 'narrower' if d<0 else 'equal']+=1
 rev+=int(b['L']>a['U'] or a['L']>b['U'])
 if metric=='count':
  other=paths[path,'MW'];persistent+=int(max(cs[i]['U'] for i in cs)<min(other[i]['L'] for i in other) or max(other[i]['U'] for i in other)<min(cs[i]['L'] for i in cs))
assert dict(widths)=={'wider':18,'narrower':5,'equal':3} and persistent==12 and rev==9
qa['eia_width_change']=dict(widths);qa['eia_persistent_opposition_cohorts']=persistent;qa['eia_metric_reversal_paths']=rev
# Aerospace uses the 2026-only locked label table, no historic sources.
metrics=('count','original_lcc','original_development');weights={r['unit']:tuple(F(r[k]) for k in metrics) for r in read(I/'aerospace_weights.csv')};held={r['unit'] for r in read(I/'aerospace_weights.csv') if r['cancellation_hold']=='1'};names=sorted(weights);W=tuple(sum(weights[p][i] for p in names) for i in range(3));assert len(names)==18 and len(held)==1
led=defaultdict(dict)
for r in read(I/'aerospace_labels.csv'):led[r['scenario'],int(r['h'])][r['unit']]=r['state']
bounds=[];contrasts=[];joints=[];resolution=[];ncompletion=0
for (scenario,h),labs in led.items():
 assert set(labs)==set(names);u=[p for p in names if labs[p]=='U'];ps=[p for p in names if labs[p]=='P'];P=tuple(sum((weights[p][i] for p in ps),F(0)) for i in range(3));M=tuple(sum((weights[p][i] for p in u),F(0)) for i in range(3));L=tuple(P[i]/W[i] for i in range(3));U=tuple((P[i]+M[i])/W[i] for i in range(3))
 vals=[tuple((P[i]+sum((weights[p][i]*b for p,b in zip(u,bits)),F(0)))/W[i] for i in range(3)) for bits in product((0,1),repeat=len(u))];ncompletion+=len(vals)
 for i,k in enumerate(metrics):
  assert (min(v[i] for v in vals),max(v[i] for v in vals))==(L[i],U[i]);bounds.append(dict(scenario=scenario,threshold_months=h,weight=k,N=18,P=len(ps),Q=18-len(ps)-len(u),U=len(u),weight_sum=str(W[i]),known_positive_weight=str(P[i]),unknown_weight=str(M[i]),L_exact=str(L[i]),U_exact=str(U[i]),L_pct=pp(L[i]),U_pct=pp(U[i]),decision_at_half={'A':'at_or_above','B':'below','U':'unresolved'}[dec(L[i],U[i],F(1,2))]))
 for i,j in [(0,1),(0,2),(1,2)]:
  ds=[v[j]-v[i] for v in vals];inter=f'({U[i]},{L[j]}]' if U[i]<L[j] else f'({U[j]},{L[i]}]' if U[j]<L[i] else '';contrasts.append(dict(scenario=scenario,threshold_months=h,first=metrics[i],second=metrics[j],contrast_L_pp=pp(min(ds)),contrast_U_pp=pp(max(ds)),opposing_threshold_interval=inter))
 def pat(v,t):return ''.join('A' if x>=t else 'B' for x in v)
 def sets(t):
  actual={pat(v,t) for v in vals};naive={''.join(x) for x in product(*[('A',) if l>=t else ('B',) if z<t else ('A','B') for l,z in zip(L,U)])};assert actual<=naive;return actual,naive
 cuts=sorted({F(0),F(1)}|{v for vs in vals for v in vs});bad=extra=ad=nd=gd=F(0);maxex=0
 for a,b in zip(cuts,cuts[1:]):
  ex,na=sets((a+b)/2);assert sets(b)==(ex,na);d=b-a;bad+=d*bool(na-ex);extra+=d*len(na-ex);maxex=max(maxex,len(na-ex));ad+=d*bool(ex-{'AAA','BBB'});nd+=d*bool(na-{'AAA','BBB'});gd+=d*(not bool(ex&{'AAA','BBB'}))
 ex,na=sets(F(1,2));joints.append(dict(scenario=scenario,h=h,unknowns=len(u),completions=len(vals),cells=len(cuts)-1,spurious_domain_pct=pp(bad),possible_disagreement_exact_pct=pp(ad),possible_disagreement_independent_pct=pp(nd),guaranteed_disagreement_pct=pp(gd),max_spurious_patterns=maxex,integrated_spurious_pattern_count=f'{float(extra):.10f}',exact_patterns_at_half=';'.join(sorted(ex)),naive_patterns_at_half=';'.join(sorted(na)),spurious_patterns_at_half=';'.join(sorted(na-ex))))
 if not u:continue
 for regime in ['ideal_all_six','EPFD_unresolved']:
  available=[p for p in u if regime=='ideal_all_six' or p not in held];fixed=set(u)-set(available);n=len(available);full=list(product((0,1),repeat=n));allstates=list(product((-1,0,1),repeat=n));blank=(-1,)*n
  @lru_cache(None)
  def d(st):
   lo=tuple((P[i]+sum((weights[p][i] for p,b in zip(available,st) if b==1),F(0)))/W[i] for i in range(3));hi=tuple(lo[i]+(sum((weights[p][i] for p,b in zip(available,st) if b==-1),F(0))+sum((weights[p][i] for p in fixed),F(0)))/W[i] for i in range(3));return ''.join(dec(l,z,F(1,2)) for l,z in zip(lo,hi))
  for metric,inds in [('count',(0,)),('lcc',(1,)),('development',(2,)),('joint',(0,1,2))]:
   get=lambda st:''.join(d(st)[i] for i in inds);term={b:get(b) for b in full};hist=Counter()
   for bits,t in term.items():
    if 'U' in t:continue
    for k in range(n+1):
     if any(get(tuple(bits[i] if i in ix else -1 for i in range(n)))==t for ix in combinations(range(n),k)):hist[k]+=1;break
   @lru_cache(None)
   def opt(st):
    if len({t for bits,t in term.items() if all(x==-1 or x==y for x,y in zip(st,bits))})==1:return 0
    return 1+min(max(opt(st[:i]+(b,)+st[i+1:]) for b in (0,1)) for i,x in enumerate(st) if x==-1)
   def fixedok(ix):
    seen={}
    for b,t in term.items():
     key=tuple(b[i] for i in ix)
     if key in seen and seen[key]!=t:return False
     seen[key]=t
    return True
   fmin=next(k for k in range(n+1) if any(fixedok(ix) for ix in combinations(range(n),k)))
   resolution.append(dict(scenario=scenario,h=h,regime=regime,metric=metric,available=n,formal_assignments=len(full),fully_certified=sum('U' not in t for t in term.values()),terminal_counts=json.dumps(dict(sorted(Counter(term.values()).items())),sort_keys=True),certificate_size_hist=json.dumps(dict(sorted(hist.items()))),best_certificate_min=min(hist) if hist else '',best_certificate_max=max(hist) if hist else '',optimal_adaptive_worst_case=opt(blank),minimum_fixed_queries=fmin))
qa['aerospace_completions']=ncompletion;assert ncompletion==579
for name,rs in [('bounds.csv',bounds),('contrasts.csv',contrasts),('joint_summary.csv',joints),('resolution_summary.csv',resolution)]:qa[name]=check(name,rs)
qa['status']='PASS_DERIVED_INPUT_REPLAY_ONLY';qa['scope']='EIA and GAO derived inputs only; no raw-source reacquisition, identity reconciliation, independent outcome validation, or whole-manuscript replay.'
(O/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
