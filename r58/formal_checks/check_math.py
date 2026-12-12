"""Small exhaustive formal checks. These are synthetic, not empirical replication."""
from fractions import Fraction as F
from itertools import product,combinations
from functools import lru_cache
from math import ceil
from collections import Counter
import json
C=Counter()
def check(key,ok):
 if not ok:raise AssertionError(key)
 C[key]+=1
def state(l,u,t):return 'A' if t<=l else 'B' if t>u else 'U'
def grid(xs):
 a=sorted(set(xs)|{F(0),F(1)})
 return a+[(a[i]+a[i+1])/2 for i in range(len(a)-1)]
def vals(w,ys):
 j=[i for i,y in enumerate(ys) if y==2]
 for x in product((0,1),repeat=len(j)):
  z=list(ys)
  for i,b in zip(j,x):z[i]=b
  yield tuple(z)
# Exhaustive finite cohorts, zero-weight and empty unresolved-set cases included.
for n in range(1,5):
 for w in product(range(3),repeat=n):
  W=sum(w)
  if not W:continue
  for y in product(range(3),repeat=n):
   p=sum(v for v,b in zip(w,y) if b==1); m=sum(v for v,b in zip(w,y) if b==2)
   lo,hi=F(p,W),F(p+m,W);z=list(vals(w,y));r=[F(sum(v*b for v,b in zip(w,x)),W) for x in z]
   check('hull_endpoints',min(r)==lo and max(r)==hi)
   check('hull_width',hi-lo==F(m,W))
   j=[i for i,b in enumerate(y) if b==2];u=sorted([w[i] for i in j],reverse=True);S=[sum(u[:k]) for k in range(len(u)+1)]
   # Independent direct enumeration of all sets, not a second sort.
   weights=[[sum(w[i] for i in a) for a in combinations(j,k)] for k in range(len(j)+1)]
   for k,a in enumerate(weights):check('minimum_width',F(m-S[k],W)==min(F(m-v,W) for v in a))
   if W>m:check('known_case_inside',lo<=F(p,W-m)<=hi)
   else:check('zero_resolved_weight',all(w[i]==0 for i,b in enumerate(y) if b!=2))
   for t in grid(r):
    flags={a>=t for a in r};expected='U' if len(flags)==2 else ('A' if True in flags else 'B')
    check('threshold_exact',state(lo,hi,t)==expected)
    if W>m:
     point=F(p,W-m);point_side='A' if point>=t else 'B'
     check('extra_point_domain', (point_side!=expected)==(lo<t<=hi))
    for sign in (1,0):
     cond=lambda v: F(p+v,W)>=t if sign else F(p+m-v,W)<t
     formula=next((k for k,v in enumerate(S) if cond(v)),None)
     brute=next((k for k,a in enumerate(weights) if any(cond(v) for v in a)),None)
     check('conditional_budget',formula==brute)
     if all(v==1 for v in w):
      k=max(0,ceil(t*n)-p) if sign else max(0,p+m-ceil(t*n)+1)
      check('unit_weight_closed_form',formula==(k if k<=m else None))
# Same-completion metric differences and joint binary patterns; no independence of marginal labels.
for w in product(range(3),repeat=3):
 if not sum(w):continue
 for y in product(range(3),repeat=3):
  rows=list(vals(w,y));a=[F(v,sum(w))-F(1,3) for v in w];p=sum(v for v,b in zip(a,y) if b==1);j=[i for i,b in enumerate(y) if b==2]
  d=[sum(v*b for v,b in zip(a,x)) for x in rows]
  check('coupled_extrema',(min(d),max(d))==(p+sum(min(0,a[i]) for i in j),p+sum(max(0,a[i]) for i in j)))
  r=[(F(sum(x),3),F(sum(v*b for v,b in zip(w,x)),sum(w))) for x in rows]
  for t in grid([a for x in r for a in x]):
   observed={tuple(int(a>=t) for a in x) for x in r}
   predicted=set()
   for pat in product((0,1),repeat=2):
    if t==0:
     if pat==(1,1):predicted.add(pat)
    elif any(max([F(0)]+[a for a,b in zip(x,pat) if not b])<t<=min([F(1)]+[a for a,b in zip(x,pat) if b]) for x in r):predicted.add(pat)
   check('joint_pattern_support',observed==predicted)
   marg=set(product(*[{int(a>=t) for a in col} for col in zip(*r)]))
   check('marginal_superset',predicted<=marg)
# Distinct sign values without attainable tie, matching the new supplement example.
check('tie_counterexample',{F(1+4*b,6)-F(1+b,3) for b in (0,1)}=={F(-1,6),F(1,6)})
# Endpoint geometry, inclusion, strictness, clipping at 0 and 1.
q=[F(i,8) for i in range(9)];intervals=list(combinations(q,2))+[(x,x) for x in q]
for (l,u),(a,b) in product(intervals,repeat=2):
 same=F(0);opposite=F(0)
 ep=sorted(set([0,1,l,u,a,b]));w=max(u,b)-min(l,a);s=max(F(0),min(a-(w-(b-a))/2,1-w))
 check('matched_abstention_contains',0<=s<=a<=b<=s+w<=1)
 for t in grid(ep):
  x,y=state(l,u,t),state(a,b,t);z=state(min(l,a),max(u,b),t)
  check('common_certificates',z==(x if x==y else 'U'))
  check('reversal_intervals',({x,y}=={'A','B'})==((u<t<=a) or (b<t<=l)))
  if (a<=l and u<=b) or (l<=a and b<=u):check('nested_no_reversal',{x,y}!={'A','B'})
 for left,right in zip(ep,ep[1:]):
  t=(left+right)/2;x,y=state(l,u,t),state(a,b,t)
  same+=(right-left)*(x==y);opposite+=(right-left)*({x,y}=={'A','B'})
 f=min(l,a)+1-max(u,b)+max(0,min(u,b)-max(l,a))
 check('same_state_measure',same==f)
 check('opposite_measure',opposite==max(0,a-u)+max(0,l-b))
# Conditional ratio under arbitrary nonempty row-specific permitted binary cost/schedule pairs.
options=list(product((0,1),repeat=2));families=[frozenset(a) for k in range(1,5) for a in combinations(options,k)]
for n in (1,2,3):
 for rows in product(families,repeat=n):
  R=[]
  for z in product(*rows):
   d=sum(c for c,s in z)
   if d:R.append(F(sum(c*(1-s) for c,s in z),d))
  forced1=sum(r=={(1,1)} for r in rows);possible0=sum((1,0) in r for r in rows)
  forced0=sum(r=={(1,0)} for r in rows);possible1=sum((1,1) in r for r in rows)
  if not R:check('ratio_undefined',possible0+possible1==0);continue
  low=F(forced0,forced0+possible1) if forced0+possible1 else F(1)
  high=F(possible0,possible0+forced1) if possible0+forced1 else F(0)
  check('conditional_ratio_extrema',(min(R),max(R))==(low,high))
# Paired Brier: compare expanded affine form to direct squared losses.
ps=(F(0),F(1,2),F(1))
for w in product((0,1,2),repeat=2):
 if not sum(w):continue
 for y in product(range(3),repeat=2):
  rows=list(vals(w,y));W=sum(w)
  for p,q in product(product(ps,repeat=2),repeat=2):
   direct=[sum(v*((a-b)**2-(c-b)**2) for v,a,c,b in zip(w,p,q,x))/W for x in rows]
   coeff=[-2*v*(a-c)/W for v,a,c in zip(w,p,q)]
   base=sum(v*(a*a-c*c)/W for v,a,c in zip(w,p,q))+sum(v for v,b in zip(coeff,y) if b==1)
   j=[i for i,b in enumerate(y) if b==2]
   check('paired_brier_extrema',(min(direct),max(direct))==(base+sum(min(0,coeff[i]) for i in j),base+sum(max(0,coeff[i]) for i in j)))
# Absolute-loss difference: extrema of a monotonic piecewise-affine function occur at attained endpoints.
for a,b in product(ps,repeat=2):
 for l,u in intervals:
  gridx=[F(i,8) for i in range(9) if l<=F(i,8)<=u];v=[abs(a-z)-abs(b-z) for z in gridx]
  check('absolute_loss_extrema',(min(v),max(v))==tuple(sorted([abs(a-l)-abs(b-l),abs(a-u)-abs(b-u)])))
# Adaptive decision depth: compare Bellman value with independent bounded-depth existence predicate.
# All Boolean functions on three binary inputs, including nonmonotone controls.
n=3;leaves=list(product((0,1),repeat=n))
for table in product((0,1),repeat=len(leaves)):
 @lru_cache(None)
 def bellman(z):
  compatible=[v for x,v in zip(leaves,table) if all(a==2 or a==b for a,b in zip(z,x))]
  if len(set(compatible))==1:return 0
  return 1+min(max(bellman(z[:i]+(b,)+z[i+1:]) for b in (0,1)) for i in range(n) if z[i]==2)
 @lru_cache(None)
 def depth_feasible(indices,remaining,h):
  if len({table[i] for i in indices})==1:return True
  if h==0:return False
  return any(all(depth_feasible(tuple(i for i in indices if leaves[i][j]==b),tuple(k for k in remaining if k!=j),h-1) for b in (0,1)) for j in remaining)
 expected=next(h for h in range(n+1) if depth_feasible(tuple(range(len(leaves))),tuple(range(n)),h))
 check('adaptive_depth',bellman((2,)*n)==expected)
print(json.dumps({'status':'PASS','checks':dict(C),'total':sum(C.values()),'scope':'Synthetic exact rational enumeration only; no new empirical analysis or proof of historical priority.'},indent=2))
