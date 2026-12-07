"""Unchanged classification functions from the frozen milestone replay."""
import argparse, calendar, collections, csv, datetime as dt, hashlib, json, re, zipfile
from pathlib import Path
from fractions import Fraction
D=dt.date.fromisoformat
T=dt.timedelta
DAYS=(365,395,455,545,730)

def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(p.read_text())
def date_interval(s):
    if not isinstance(s,str):return None
    try:
        if re.fullmatch(r'\d{4}',s):return D(s+'-01-01'),D(s+'-12-31')
        if re.fullmatch(r'\d{4}-\d{2}',s):
            y,m=map(int,s.split('-'));return dt.date(y,m,1),dt.date(y,m,calendar.monthrange(y,m)[1])
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}',s):return D(s),D(s)
    except ValueError: return None
    return None

def eligible(v):
    p=v.get('primary_completion_date') or {}
    return v.get('study_type')=='INTERVENTIONAL' and p.get('type')=='ESTIMATED' and date_interval(p.get('date')) is not None

def fixed(v,s):
    if not eligible(v):return False
    a,b=date_interval(v['primary_completion_date']['date']);return s<a<=b<=s+T(days=365)

def select(vs,cut,mode,exclude):
    def date(v):return D(v['last_update_post']['date'] if mode=='post' else v['last_update_submit_date'])
    c=[v for v in vs if date(v)<=cut and (not exclude or not v['review_flag'])]
    return max(c,key=lambda v:(date(v),v['version'])) if c else None

def classify(v,s,t):
    if v is None or v.get('study_type')!='INTERVENTIONAL':return '?'
    p=v.get('primary_completion_date') or {};iv=date_interval(p.get('date'))
    if p.get('type')!='ACTUAL' or not iv:return '?'
    a,b=iv;h=s+T(days=365);cut=s+T(days=t)
    if s<a<=b<=h:return '+'
    if h<a<=b<=cut:return '-'
    return '?'

def classify_enum(v,s,t):
    if v is None or v.get('study_type')!='INTERVENTIONAL':return '?'
    p=v.get('primary_completion_date') or {};iv=date_interval(p.get('date'))
    if p.get('type')!='ACTUAL' or not iv:return '?'
    a,b=iv;res=set()
    for i in range((b-a).days+1):
        n=(a+T(days=i)-s).days
        res.add('+' if 0<n<=365 else '-' if 365<n<=t else '?')
    return res.pop() if len(res)==1 else '?'

def revision(v,b,threshold):
    if v is None or v.get('study_type')!='INTERVENTIONAL':return '?'
    p=v.get('primary_completion_date') or {};iv=date_interval(p.get('date'))
    if p.get('type')!='ESTIMATED' or not iv:return '?'
    return '+' if (iv[0]-b[1]).days>=threshold else '-' if (iv[1]-b[0]).days<threshold else '?'

def csvout(p,rows):
    if not rows:return
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

