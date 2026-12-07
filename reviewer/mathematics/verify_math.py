"""Finite exhaustive regression checks for formal claims, not new empirical experiments."""
from fractions import Fraction as F
from itertools import product,combinations
from functools import lru_cache
from collections import Counter
import json
from pathlib import Path
C=Counter()
def check(a,kind):
    assert a,kind
    C[kind]+=1
def completions(z):
    return product(*[(0,1) if v==2 else (v,) for v in z])
def bounds(xs):return min(xs),max(xs)
def side(l,u,t): return 1 if l>=t else 0 if u<t else 2
def hull(z,w):
    W=sum(w);P=sum(v for v,x in zip(w,z) if x==1);M=sum(v for v,x in zip(w,z) if x==2)
    return F(P,W),F(P+M,W)
for n in range(1,5):
    for w in product(range(3),repeat=n):
        W=sum(w)
        if not W:continue
        for z in product(range(3),repeat=n):
            xx=list(completions(z));P=sum(v for v,x in zip(w,z) if x==1); M=sum(v for v,x in zip(w,z) if x==2); J=[i for i,x in enumerate(z) if x==2]
            ys=[sum(F(v,W)*x for v,x in zip(w,y)) for y in xx];L,U=hull(z,w)
            check(bounds(ys)==(L,U),'weighted_hull')
            check(U-L==F(M,W),'width')
            c=[F(v,W)-F(1,n) for v in w];base=sum(c[i] for i,x in enumerate(z) if x==1)
            check(bounds([sum(a*b for a,b in zip(c,y)) for y in xx])==(base+sum(min(0,c[i]) for i in J),base+sum(max(0,c[i]) for i in J)),'paired_contrast')
            p=[F((i+1)%3,2) for i in range(n)]; q=[F(i%3,2) for i in range(n)]
            actual=[sum(F(v,W)*((a-x)**2-(b-x)**2) for v,a,b,x in zip(w,p,q,y)) for y in xx]
            terms=[[F(v,W)*(a-b)*(a+b-2*x) for x in ((0,1) if k==2 else (k,))] for v,a,b,k in zip(w,p,q,z)]
            check(bounds(actual)==(sum(min(t) for t in terms),sum(max(t) for t in terms)),'paired_Brier')
            ts=sorted(set([F(0),F(1),L,U,F(1,2)]+([F(P,W-M)] if W>M else [])))
            ts+= [(a+b)/2 for a,b in zip(ts,ts[1:])]
            S=sorted([w[i] for i in J],reverse=True)
            ss=[sum(S[:k]) for k in range(len(J)+1)]
            for k in range(len(J)+1):
                ww=[sum(w[i] for i in T) for T in combinations(J,k)]
                check(max(ww)==ss[k] and F(M-max(ww),W)==F(M-ss[k],W),'minimum_width')
            for t in ts:
                expected={int(y>=t) for y in ys};d=side(L,U,t)
                check(d==(next(iter(expected)) if len(expected)==1 else 2),'threshold_boundary')
                if W>M: check((d==2)==(L<t<=U) and (d==2 or d==int(F(P,W-M)>=t)),'point_rule')
                for sign in (1,0):
                    pred=[k for k,v in enumerate(ss) if (P+v>=t*W if sign else P+M-v<t*W)]
                    got=[]
                    for k in range(len(J)+1):
                        if any((P+sum(w[i] for i in T)>=t*W if sign else P+M-sum(w[i] for i in T)<t*W) for T in combinations(J,k)):got.append(k)
                    check((min(pred) if pred else None)==(min(got) if got else None),'directional_budget')
# All nonempty allowed-pair sets on up to 3 rows. no cost-positive completions explicitly checked.
pairs=list(product((0,1),repeat=2));sets=[tuple(pairs[i] for i in range(4) if mask>>i&1) for mask in range(1,16)]
for n in range(1,4):
    for rows in product(sets,repeat=n):
        m=sum(r==((1,0),) for r in rows); h=sum(r==((1,1),) for r in rows); pm=sum((1,0) in r for r in rows); ph=sum((1,1) in r for r in rows)
        outcomes=[]
        for x in product(*rows):
            a=x.count((1,0));b=x.count((1,1))
            if a+b:outcomes.append(F(a,a+b))
        if not outcomes:check(pm+ph==0,'conditional_ratio_undefined')
        else:
            lo=F(m,m+ph) if m+ph else F(1);hi=F(pm,pm+h) if pm+h else F(0)
            check(bounds(outcomes)==(lo,hi),'conditional_ratio_sharp')
# Complete threshold partitions, including ties and zero. Test opposite and unresolved domains at an extra reading.
I=list(combinations([F(0),F(1,3),F(2,3),F(1)],2))+[(t,t) for t in [F(0),F(1,3),F(2,3),F(1)]]
ts=[F(i,6) for i in range(7)]
for i,j,k in product(I,repeat=3):
    a=min(i[0],j[0]);b=max(i[1],j[1]);L,U=k
    for t in ts:
        di,dj,dk=[side(*v,t) for v in (i,j,k)]
        check((di in(0,1) and dj in(0,1) and di!=dj)==(i[1]<t<=j[0] or j[1]<t<=i[0]),'reversal')
        check((di==dj and di in(0,1) and dk==2)==(L<t<=min(a,U) or max(b,L)<t<=U),'extra_vintage_loss')
        check((di==dj and di in(0,1) and dk==1-di)==(U<t<=a or b<t<=L),'extra_vintage_opposite')
# Exact row reachability for direct edits, not a stochastic model.
for n in range(1,4):
    zz=list(product(range(3),repeat=n))
    for u,v in product(zz,repeat=2):
        J=[i for i in range(n) if u[i]!=v[i]]
        reach={tuple(v[i] if i in S else u[i] for i in range(n)) for k in range(len(J)+1) for S in combinations(J,k)}
        for z in zz:check((z in reach)==all(x in (y,t) for x,y,t in zip(z,u,v)),'direct_edit_reachability')
# Joint decision pattern: independent enumeration vs exact threshold support.
for n in range(1,4):
    for w in product(range(1,3),repeat=n):
        for z in product(range(3),repeat=n):
            scores=[(F(sum(x),n),F(sum(a*b for a,b in zip(x,w)),sum(w)),F(sum(a*b for a,b in zip(x,w[::-1])),sum(w))) for x in completions(z)]
            tlist=sorted(set([F(0),F(1)]+[x for q in scores for x in q]));tlist+= [(a+b)/2 for a,b in zip(tlist,tlist[1:])]
            for t in tlist:
                feasible={tuple(int(x>=t) for x in q) for q in scores}
                for d in product((0,1),repeat=3):
                    pred=(d==(1,1,1)) if t==0 else any(max([F(0)]+[x for x,a in zip(q,d) if not a])<t<=min([F(1)]+[x for x,a in zip(q,d) if a]) for q in scores)
                    check((d in feasible)==pred,'joint_pattern_support')
# Explicit discrete-hull tie counterexample and budget strictness.
check(F(1,2) not in [F(0),F(1)],'hull_not_continuous')
check(side(F(1,4),F(1,2),F(1,2))==2,'upper_tie_unresolved')
check(side(F(1,2),F(3,4),F(1,2))==1,'lower_tie_certified')
check(side(F(0),F(1),F(0))==1,'zero_threshold')
print(json.dumps({'status':'PASS','scope':'exhaustive small synthetic formal checks, not new source data, empirical replication or independent human review','assertions':dict(C),'total':sum(C.values())},indent=2))
