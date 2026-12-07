"""Exact derived-input replay of R47 supplementary S20. Python standard library only.
The coded witness list retains the private source-identity grouping but does not independently verify it.
"""
import csv,json,hashlib,collections,itertools
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def rows(p):
 with (ROOT/p).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def check(x,why):
 if not x:raise ValueError(why)
def strf(x):return str(x)
def comp(s):return int(s=='P'),int(s!='N')
def side(I,t):return 'A' if t<=I[0] else 'B' if t>I[1] else 'U'
# Verify manifest before loading inputs. Expected outputs are checked only after computation.
for ln in (ROOT/'SHA256SUMS.txt').read_text().splitlines():
 h,p=ln.split('  ',1);check(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,'hash mismatch: '+p)
fixed=collections.defaultdict(list);changed=collections.defaultdict(list)
for r in rows('inputs/fixed_groups.csv'):
 n=int(r['count']);w=F(r['total_mw']);s=r['label'];check(n>0 and w>=0 and s in ['P','N','U'],'invalid stable group');fixed[r['cohort']].append((s,n,w))
for r in rows('inputs/changed_groups.csv'):
 n=int(r['multiplicity']);w=F(r['unit_mw']);s=r['trajectory'];check(n>0 and w>=0 and len(s)==4 and len(set(s))>1 and set(s)<=set('PNU'),'invalid edit group');changed[r['cohort']].extend([(s,w)]*n)
coh=sorted(set(fixed)|set(changed));check(len(coh)==26,'cohort count')
result=[];cresults=[];trip=collections.Counter();bad=collections.Counter();allstats=collections.defaultdict(list);metrics_count=0;state_count=0
for c in coh:
 st=fixed[c];ed=changed[c];n=sum(x[1] for x in st)+len(ed);w=sum(x[2] for x in st)+sum(x[1] for x in ed);check(n>0 and w>0,'empty denominator')
 for s,nn,ww in st:trip[s*3]+=nn
 for s,ww in ed:
  trip[s[1:]]+=1
  if s[2] not in (s[1],s[3]):bad[c,s[1:]]+=1
 # stable records need only their aggregate count and weight; changed records retain independent choices.
 bym={};states={};all_card={}
 for metric,W,weights in [('count',F(n),[F(1)]*len(ed)),('MW',w,[x[1] for x in ed])]:
  I=[];pqm=[]
  for j in range(4):
   sums={a:sum(F(nn) if metric=='count' else ww for s,nn,ww in st if s==a)+sum(v for (s,_),v in zip(ed,weights) if s[j]==a) for a in 'PNU'}
   check(sum(sums.values())==W,'weight mismatch');I.append((sums['P']/W,(sums['P']+sums['U'])/W));pqm.append((sums['P'],sums['N'],sums['U'],W))
  bym[metric]=I;all_card[metric]=pqm
  ensembles=[]
  for a,z in [(0,1),(1,3)]:
   ds=[tuple(F(y-x)*v/W for x,y in zip(comp(s[a]),comp(s[z]))) for (s,_),v in zip(ed,weights) if s[a]!=s[z]]
   ss=[tuple(I[a][j]+sum(ds[k][j]*b for k,b in enumerate(bits)) for j in range(2)) for bits in itertools.product((0,1),repeat=len(ds))];check(I[z] in ss,'missing endpoint');ensembles.append(ss);state_count+=len(ss)
  ss=ensembles[1];states[metric]=ss;ext=(min(x[0] for x in ss),max(x[0] for x in ss),min(x[1] for x in ss),max(x[1] for x in ss));envs=[(min(x[0] for x in s),max(x[1] for x in s)) for s in ensembles];metric_ok=I[2] in ss;outside=not(ext[0]<=I[2][0]<=ext[1] and ext[2]<=I[2][1]<=ext[3]);metrics_count+=1
  cuts=sorted({F(0),F(1),*(v for b in I+envs for v in b)})
  for ref,indices,env in [('pair',[1,3],envs[1:]),('all3',[0,1,3],envs)]:
   acc=collections.Counter();miss=[]
   for a,b in zip(cuts,cuts[1:]):
    ssides={side(I[j],b) for j in indices}
    if len(ssides)!=1 or 'U' in ssides:continue
    wanted=ssides.pop();observed=side(I[2],b);actual=observed=='U';opposite=observed not in ('U',wanted);possible=any(side(E,b)!=wanted for E in env)
    acc['common']+=b-a;acc['loss']+=(b-a)*actual;acc['opposite']+=(b-a)*opposite;acc['model']+=(b-a)*possible;acc['overlap']+=(b-a)*(actual and possible);acc['missed']+=(b-a)*(actual and not possible)
    if actual and not possible:miss.append((a,b))
   t=F(1,2);sides={side(I[j],t) for j in indices};common50=len(sides)==1 and 'U' not in sides;loss50=common50 and side(I[2],t)=='U';opp50=common50 and side(I[2],t) not in ('U',next(iter(sides)))
   rec={'cohort':c,'metric':metric,'reference':ref,'I':I,'ext':ext,'metric_pair_reachable':metric_ok,'outside_coordinate_envelope':outside,'pqm':pqm,'common50':common50,'loss50':loss50,'opposite50':opp50,**{k:acc[k] for k in ('common','loss','opposite','model','overlap','missed')}};result.append(rec);allstats[ref].append(rec)
 # Same sequence of bits and edit ordering for both metrics.
 endpoint_edits=sum(s[1]!=s[3] for s,w in ed);ed12=sum(s[1]!=s[2] for s,w in ed);ed23=sum(s[2]!=s[3] for s,w in ed)
 ret=[v for s,v in ed if s[1]==s[3] and s[2]!=s[1]];third=[v for s,v in ed if len(set(s[1:]))==3];joint=(bym['count'][2],bym['MW'][2]) in set(zip(states['count'],states['MW']))
 cresults.append({'cohort':c,'N':n,'W_MW':w,'endpoint_edits':endpoint_edits,'edits_1_2':ed12,'edits_2_3':ed23,'return_excursion':len(ret),'third_state':len(third),'return_excursion_MW':sum(ret,F(0)),'third_state_MW':sum(third,F(0)),'label_state_reachable':not(ret or third),'joint_aggregate_reachable':joint,'direct_states':len(states['count'])})
# Compare exact regenerated values with independently preserved references.
G={(r['cohort'],r['metric']):r for r in rows('expected/metric_threshold_geometry.csv')};C={(r['cohort'],r['metric'],r['reference']):r for r in rows('expected/model_loss_coverage.csv')};E={r['cohort']:r for r in rows('expected/cohort_reachability.csv')};O={(r['cohort'],r['metric'],int(r['order'])):r for r in rows('expected/original_public_cards.csv')}
assert len(G)==52 and len(C)==104 and len(E)==26 and len(O)==156
checks=collections.Counter()
for a in cresults:
 for k,v in a.items():
  if k=='cohort':continue
  check(str(v)==E[a['cohort']][k],f'cohort {a["cohort"]}: {k}');checks['cohort_fields']+=1
for a in result:
 c,m,ref=a['cohort'],a['metric'],a['reference'];g=G[c,m];cv=C[c,m,ref]
 if ref=='pair':
  for j,I in enumerate(a['I']):
   check(I==(F(g['L'+str(j)]),F(g['U'+str(j)])),'hull mismatch');checks['hulls']+=1
   if j!=2:
    check(a['pqm'][j]==tuple(F(O[c,m,j][k]) for k in ('P','Q','M','W')),'public card mismatch');checks['original_public_cards']+=1
  for v,k in zip(a['ext'],('direct_min_L','direct_max_L','direct_min_U','direct_max_U')):check(v==F(g[k]),'extrema mismatch');checks['extrema']+=1
  for k in ('metric_pair_reachable','outside_coordinate_envelope'):check(str(a[k])==g[k],'reachability mismatch');checks['metric_reachability']+=1
 for k in ('common','loss','opposite'):check(a[k]==F(g[ref+'_'+k]),'geometry mismatch');checks['geometry']+=1
 for k in ('common50','loss50','opposite50'):check(str(a[k])==g[ref+'_'+k],'50% mismatch');checks['threshold_50']+=1
 for k,field in [('loss','actual_loss_exact'),('model','model_possible_loss_exact'),('overlap','overlap_exact'),('missed','missed_loss_exact')]:check(a[k]==F(cv[field]),'coverage mismatch');checks['coverage']+=1
check(trip==collections.Counter({r['triplet']:int(r['instances']) for r in rows('expected/label_triplets.csv')}),'triplet count');checks['triplet_categories']=len(trip)
wit=rows('inputs/off_model_coded.csv');check(collections.Counter((r['cohort'],r['lag1_to_3']) for r in wit)==bad,'coded witnesses disagree with trajectories');check(len({(r['cohort'],r['coded_generator']) for r in wit})==len(wit),'duplicate witness');distinct=len({r['coded_generator'] for r in wit});check(distinct==6,'coded identity count mismatch')
summary={}
for ref,a in allstats.items():
 loss=sum(r['loss'] for r in a);miss=sum(r['missed'] for r in a);summary[ref]={'paths':len(a),'loss_paths':sum(r['loss']>0 for r in a),'mean_loss_pp':float(100*loss/len(a)),'missed_paths':sum(r['missed']>0 for r in a),'missed_share_pct':float(100*miss/loss),'opposite_paths':sum(r['opposite']>0 for r in a),'common50':sum(r['common50'] for r in a),'loss50':sum(r['loss50'] for r in a),'opposite50':sum(r['opposite50'] for r in a)}
qa={'status':'PASS','scope':'Derived-input arithmetic and formal endpoint-model replay; not raw source ingestion, independent identity validation, or operational failure rates.','cohorts':len(coh),'baseline_instances':sum(r['N'] for r in cresults),'label_instances_four_lags':4*sum(r['N'] for r in cresults),'stable_groups':sum(map(len,fixed.values())),'changed_records':sum(map(len,changed.values())),'enumerated_metric_states':state_count,'off_model_instances':sum(bad.values()),'coded_distinct_off_model_keys':distinct,'cohorts_label_incompatible':sum(not x['label_state_reachable'] for x in cresults),'cohorts_joint_unreachable':sum(not x['joint_aggregate_reachable'] for x in cresults),'metric_pairs_unreachable':sum(not x['metric_pair_reachable'] for x in result if x['reference']=='pair'),'outside_coordinate_envelope':sum(x['outside_coordinate_envelope'] for x in result if x['reference']=='pair'),'checks':dict(checks),'summary':summary}
(ROOT/'replayed_QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
