#!/usr/bin/env python3
"""Independent arithmetic verifier; Decimal instead of Fraction, no imports from build.py."""
import csv,gzip,hashlib,json,itertools,random,math,argparse
from pathlib import Path
from collections import defaultdict,Counter
from decimal import Decimal as D, ROUND_FLOOR
R=Path(__file__).resolve().parents[1]
def read(n):
 p=R/n
 with (gzip.open(p,'rt',newline='',encoding='utf-8-sig') if p.suffix=='.gz' else p.open(newline='',encoding='utf-8-sig')) as f:return list(csv.DictReader(f))
def eq(a,b):assert abs(D(str(a))-D(str(b)))<=D('0.00000001'),(a,b)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--raw-dir',type=Path);args=parser.parse_args()
 cells=defaultdict(list); pair={}
 for r in read('inputs/eia_readout.csv.gz'):
  y=r['y'] if r['y']=='' else str(int(D(r['y'])))
  key=(r['start'],r['h'],r['key']); sub=pair.setdefault(key,{})
  assert r['lag'] not in sub;sub[r['lag']]=(y,D(r['mw']))
  if r['lag'] in ['0','3']:
   for g in ['All',r['group']]:cells['EIA-860M',r['start'],r['h'],r['lag'],g].append((y,D(r['mw'])))
 for r in read('inputs/uk_revision.csv'):
  y='' if r['revision_days']=='' else str(int(D(r['revision_days'])>=180))
  a=r['from_year']+'-'+r['to_year'];cells['UK GMPP',a,'180-day later revision','annual','All'].append((y,D(1)))
 for r in read('inputs/gem_coverage.csv'):
  if r['scope']!='technology_total':continue
  n=int(r['prospective_phase_or_unit_rows']);u=int(r['unknown_start_year']);p=int(r['known_with_start_year_le_2030'])
  cells['GEM',r['constituent_release_month'],'start year <=2030','snapshot',r['group']]=[('1',D(1))]*p+[('0',D(1))]*(n-u-p)+[('',D(1))]*u
 # independently reconstruct transition cells
 matrix=defaultdict(lambda:[0,D(0)])
 for (s,h,k),v in pair.items():
  assert sorted(v)==['0','1','3'] and len({w for y,w in v.values()})==1
  for a,b in [('0','1'),('0','3'),('1','3')]:
   ky=(s,h,a,b,v[a][0] or 'U',v[b][0] or 'U');matrix[ky][0]+=1;matrix[ky][1]+=v[a][1]
 output=read('outputs/lag_transition_ledger.csv');assert len(output)==702
 seen=set()
 for row in output:
  k=tuple(row[c] for c in ['start','horizon_months','lag_from','lag_to','from_label','to_label']);assert k not in seen;seen.add(k);c,w=matrix[k];assert c==int(row['n']);eq(w,row['mw'])
 assert seen==set(matrix)
 # all 1593 budget cells: sufficient and necessary, using largest-removable weight sums and explicit ceiling for counts.
 b=read('outputs/resolution_budget.csv');seen=set()
 for r in b:
  ky=tuple(r[c] for c in ['source','period','horizon','lag','group']); data=cells[ky]; unit=r['weight']; tol=D(r['target_width_pp']); unique=ky+(unit,str(tol));assert unique not in seen;seen.add(unique)
  w=[(y, D(1) if unit=='count' else x) for y,x in data];W=sum(x for y,x in w);M=sum(x for y,x in w if not y);P=sum(x for y,x in w if y=='1');u=sorted((x for y,x in w if not y),reverse=True);k=int(r['min_successful_resolutions']);n=len(w)
  assert n==int(r['n']) and len(u)==int(r['unresolved_n']);eq(W,r['baseline_weight']);eq(M,r['unresolved_weight']);eq(P,r['positive_weight']);eq(100*M/W,r['width_pp']);eq(100*P/W,r['lower_pct']);eq(100*(P+M)/W,r['upper_pct']);rem=M-sum(u[:k]);assert 100*rem<=tol*W and (k==0 or 100*(M-sum(u[:k-1]))>tol*W);eq(100*rem/W,r['remaining_width_pp']);
  if unit=='count':assert k==max(0,len(u)-int((tol*W/100).to_integral_value(rounding=ROUND_FLOOR)))
 assert len(b)==1593
 # exhaustive subset oracle: small random weighted sets, all cardinalities and all subsets.
 rng=random.Random(190);tests=0
 for _ in range(400):
  n=rng.randint(1,9); weights=[rng.randint(1,200) for _ in range(n)]; s=sum(weights)
  for k in range(n+1):
   optimal=max((sum(c) for c in itertools.combinations(weights,k)),default=0)
   assert optimal==sum(sorted(weights,reverse=True)[:k]);tests+=1
 # check high-level totals via direct enumeration and output decisions.
 a03=[v for v in pair.values()];u0=sum(v['0'][0]=='' for v in a03);u3=sum(v['3'][0]=='' for v in a03);g=sum(v['0'][0]=='' and v['3'][0]!='' for v in a03);l=sum(v['0'][0]!='' and v['3'][0]=='' for v in a03);c=sum(v['0'][0]!='' and v['3'][0]!='' and v['0'][0]!=v['3'][0] for v in a03)
 s=json.loads((R/'outputs/summary.json').read_text());assert [u0,u3,g,l,c]==[s[k] for k in ['unknown_at_deadline','unknown_lag3','newly_known','newly_unresolved','known_labels_changed']]
 # verify exact cardinality, selection and later-readout support in separate loop.
 recheck=read('outputs/later_recheck.csv');windows=defaultdict(list)
 for (st,h,k),v in pair.items():
  if v['0'][0]=='':windows[st,h].append((k,v['0'][1],bool(v['3'][0])))
 for row in recheck:
  arr=windows[row['start'],row['horizon_months']];k=math.ceil(len(arr)/4); top=sorted(arr,key=lambda x:(-x[1],x[0]))[:k]; W=D(row['baseline_mw']);assert len(arr)==int(row['unresolved_n']) and k==int(row['review_budget']);eq(sum(x[1] for x in top if x[2]),row['later_known_selected_mw']);eq(100*sum(x[1] for x in arr if x[2])*D(k)/D(len(arr))/W,row['random_expected_later_known_weight_pp']);eq(100*sum(x[1] for x in top)/W,row['ideal_width_reduction_pp'])
 # Recheck original source hash integrity only (not independent extraction).
 audit={'eia':0,'uk':0,'gem':0};issues=[]
 if args.raw_dir:
  for source,fn in [('eia','inputs/eia_sources.csv'),('uk','inputs/uk_sources.csv')]:
   for row in read(fn):
    p=args.raw_dir/row['filename']; assert p.is_file() and sha(p)==row['sha256'],p;audit[source]+=1
  for name,expected in [('Global Integrated Power August 2026.xlsx','8a5b3c361b195cbe1cb1430d42e6f557f765e528d4ccbe4574c0e0edd1c4a421'),('Global-Solar-Power-Tracker-February-2026.xlsx','99f44fd162faff436cbc7c1edf7a8a486c4e32746a9786778362ca4688d39959')]:
   p=args.raw_dir/name; assert p.is_file() and sha(p)==expected;audit['gem']+=1
 report=dict(status='PASS',transition_cells=len(output),budget_cells=len(b),exhaustive_cardinality_checks=tests,recheck_cells=len(recheck),baseline_windows_instances=len(pair),raw_hash_counts=audit,raw_extraction='Inherited R15/R17/R13; not independently recoded in this release',scope='arithmetic and identity check, not actual information-retrieval validation')
 (R/'outputs'/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
