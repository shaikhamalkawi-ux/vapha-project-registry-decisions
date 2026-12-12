"""Exact aggregate calculation helpers for the original-source replay.
Run reproduce.py, not this module directly.
"""
from pathlib import Path
from zipfile import ZipFile
import sys,hashlib,json,csv,io,importlib.util,tempfile,collections
from fractions import Fraction as F
from itertools import product

def sha(b):return hashlib.sha256(b).hexdigest()
def check(z):
 assert z.testzip() is None
 names=z.namelist(); assert len(names)==len(set(names))
 return names
def manifest(z,n):
 for line in z.read(n).decode().splitlines():
  h,p=line.split(maxsplit=1); assert sha(z.read(p.strip().lstrip('*')))==h,p

def decision(L,U):return 'A' if L>=F(1,2) else 'B' if U<F(1,2) else 'U'
def label(r,strict=False,hold=False):
 y=r['outcome_year'];s=r['outcome_status']
 if not y:return 'U'
 y=int(y)
 if s in ('Operational','Decommissioned','Decommisioned'):
  return 'U' if hold and y<2023 else 'P' if y<=2023 else 'N'
 if not strict and s in ('FID','Under construction','FID/Construction','Feasibility study','Concept') and y>2023:return 'N'
 return 'U'
def calc(rows,strict,hold):
 n=len(rows);weights=[F(r['baseline_mwel']) for r in rows];W=sum(weights);labels=[label(r,strict,hold) for r in rows]; idx=[i for i,l in enumerate(labels) if l=='U']; c=[w/W-F(1,n) for w in weights]; p=sum(x for x,l in zip(c,labels) if l=='P');lo=p+sum(min(0,c[i]) for i in idx);hi=p+sum(max(0,c[i]) for i in idx)
 if len(idx)<=10:
  vals=[p+sum(c[i]*b for i,b in zip(idx,bits)) for bits in product((0,1),repeat=len(idx))];assert (min(vals),max(vals))==(lo,hi)
 ans={'counts':dict(collections.Counter(labels)), 'paired_pp':[float(100*lo),float(100*hi)],'metrics':{}}
 for metric,w in [('count',[F(1)]*n),('baseline_MWel',weights)]:
  t=sum(w); P=sum(x for x,l in zip(w,labels) if l=='P');N=sum(x for x,l in zip(w,labels) if l=='N');M=sum(x for x,l in zip(w,labels) if l=='U');L=P/t;U=1-N/t;assert U==(P+M)/t
  def budget(pos):
   b=P if pos else N; cond=lambda x:x>=t/2 if pos else x>t/2
   if cond(b):return 0
   for k,i in enumerate(sorted(idx,key=lambda i:(-w[i],rows[i]['id'])),1):
    old=b;b+=w[i]
    if cond(b):assert not cond(old);return k
   return None
  ans['metrics'][metric]={'P':str(P),'N':str(N),'M':str(M),'W':str(t),'L':str(L),'U':str(U),'lower_pct':float(100*L),'upper_pct':float(100*U),'at_50':decision(L,U),'positive_budget':budget(True),'negative_budget':budget(False)}
 return ans

