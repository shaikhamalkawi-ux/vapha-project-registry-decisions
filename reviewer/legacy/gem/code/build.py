"""R13: GEM exact-vintage conformance and snapshot coverage. Raw files not redistributed.
Python 3.11+, lxml. Run: python code/build.py --raw-dir /path/to/raw
"""
import argparse,csv,hashlib,json,re,statistics
from collections import Counter
from datetime import date,datetime,timedelta
from decimal import Decimal,InvalidOperation
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'outputs'; OUT.mkdir(exist_ok=True)
N='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
SOURCES={
 'gipt':('Global Integrated Power August 2026.xlsx','8a5b3c361b195cbe1cb1430d42e6f557f765e528d4ccbe4574c0e0edd1c4a421'),
 'solar':('Global-Solar-Power-Tracker-February-2026.xlsx','99f44fd162faff436cbc7c1edf7a8a486c4e32746a9786778362ca4688d39959')}
COLS={
'gipt':{'id':'GEM unit/phase ID','location':'GEM location ID','type':'Type','country':'Country/area','name':'Plant / Project name','phase':'Unit / Phase name','status':'Status','year':'Start year','retired':'Retired year','capacity':'Capacity (MW)','rating':'Capacity rating (solar only)','tech':'Technology','region':'Region'},
'solar':{'id':'GEM phase ID','location':'GEM location ID','country':'Country/Area','name':'Project Name','phase':'Phase Name','status':'Status','year':'Start year','retired':'Retired year','capacity':'Capacity (MW)','rating':'Capacity Rating','tech':'Technology Type','region':'Region','research':'Date Last Researched','other_ids':'Other IDs (unit/phase)'}}
P={'announced','pre-construction','construction'}
FIELDMAP={'Coal':'coal','Oil and gas':'oil/gas','Utility-scale solar':'utility-scale solar','Wind':'wind','Nuclear':'nuclear','Hydropower':'hydropower','Bioenergy':'bioenergy','Geothermal':'geothermal'}

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def strings(z):
 # These two frozen XLSX files have shared-string indices. Fast-path simple XML
 # entries and parse any richer entry with XML, rather than infer content.
 import html
 x=z.read('xl/sharedStrings.xml'); items=re.findall(rb'<si(?:\s[^>]*)?>(.*?)</si>',x,re.S)
 expected=int(re.search(rb'uniqueCount="(\d+)"',x).group(1));assert len(items)==expected
 out=[]
 for item in items:
  m=re.fullmatch(rb'<t(?:\s[^>]*)?>(.*?)</t>',item,re.S)
  if m:
   v=m.group(1).decode('utf8');out.append(html.unescape(v) if '&' in v else v)
  else:
   e=E.fromstring(b'<si xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'+item+b'</si>');out.append(''.join(t.text or '' for t in e.iter(N+'t')))
 return out
def rows(z,sheet,ss,selected=None):
 x=z.read(f'xl/worksheets/sheet{sheet}.xml')
 rowpat=re.compile(rb'<row r="(\d+)"[^>]*>(.*?)</row>',re.S)
 # Frozen source worksheets use <c r="A1" ...><v>...</v></c>.
 # Ignore cells without value; no formula calculations are requested.
 cp=re.compile(rb'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(.*?)</c>)',re.S)
 for row in rowpat.finditer(x):
  i=int(row.group(1));d={}
  for c in cp.finditer(row.group(2)):
   k=c.group(1).decode();body=c.group(3)
   if selected is not None and i!=1 and k not in selected:continue
   if body is None:continue
   v=re.search(rb'<v>(.*?)</v>',body,re.S)
   if v is None:
    if b'inlineStr' in c.group(2):
     e=E.fromstring(b'<c xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'+body+b'</c>');d[k]=''.join(t.text or '' for t in e.iter(N+'t'))
    continue
   val=v.group(1).decode('utf8');d[k]=ss[int(val)] if b't="s"' in c.group(2) else val
  yield i,d
def clean(s):return str(s or '').strip()
def year(s):
 s=clean(s)
 if re.fullmatch(r'\d{4}',s):
  y=int(s)
  if 1800<=y<=2200:return y
 return None
def num(s):
 try:
  x=Decimal(clean(s));return x if x.is_finite() else None
 except InvalidOperation:return None
def valid_id(s):return bool(re.fullmatch(r'G1\d{11}',s))
def pct(a,b):return round(100*a/b,8) if b else ''
def csvout(name,rr):
 with (OUT/name).open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def jout(name,rr):(OUT/name).write_text(json.dumps(rr,indent=2,sort_keys=True)+'\n')
def ym(s):return (date(1899,12,30)+timedelta(days=int(s))).strftime('%Y-%m')
def monthidx(s):return int(s[:4])*12+int(s[5:7])-1

def read_source(key,raw):
 fname,digest=SOURCES[key];p=raw/fname;assert sha(p)==digest,f'Unexpected source hash: {p}'
 with ZipFile(p) as z:
  assert z.testzip() is None
  ss=strings(z);about=dict(rows(z,1,ss));_,header=next(rows(z,2,ss));print('reading',key,flush=True)
  rev={v:k for k,v in header.items()};assert len(rev)==len(header);keys={k:rev[v] for k,v in COLS[key].items()};it=iter(rows(z,2,ss,set(keys.values())));next(it)
  result=[]
  for i,r in it:
   if not r:continue
   d={k:clean(r.get(c)) for k,c in keys.items()};d['row']=i
   if key=='solar':d['type']='utility-scale solar'
   d['type']=d['type'].casefold();d['status']=d['status'].casefold();d['year_num']=year(d['year'])
   if not any(d[k] for k in ['id','name','status','country']):continue
   result.append(d)
  print('read',key,len(result),flush=True);return about,result

def mk_index(records):
 c=Counter(r['id'] for r in records if valid_id(r['id']))
 return {r['id']:r for r in records if valid_id(r['id']) and c[r['id']]==1},c

def eq(a,b,f):
 if a[f]==b[f]:return True
 if f in ('year','retired'):return year(a[f]) is not None and year(a[f])==year(b[f])
 if f=='capacity':
  x,y=num(a[f]),num(b[f]);return x is not None and y is not None and abs(x-y)<=Decimal('0.0000001')
 return False

def card(label,v,release,scope):
 n=len(v);k=sum(r['year_num'] is not None for r in v);h=sum(r['year_num'] is not None and r['year_num']<=2030 for r in v)
 return {'scope':scope,'group':label,'constituent_release_month':release,'prospective_phase_or_unit_rows':n,'known_start_year':k,'unknown_start_year':n-k,'known_pct':pct(k,n),'known_with_start_year_le_2030':h,'within_horizon_pct_of_known':pct(h,k),'within_horizon_lower_pct_all':pct(h,n),'within_horizon_upper_pct_all':pct(h+n-k,n),'interpretation':'single-snapshot field coverage; NOT revision or realized probability'}

def main(raw):
 ga,g=read_source('gipt',raw);sa,s=read_source('solar',raw)
 assert ga[1]['A']=='Global Integrated Power Tracker August 2026' and sa[1]['A']=='Global Solar Power Tracker - February 2026'
 assert 'July 2026' in ga[11]['A'] and 'February 2026' in ga[18]['B']
 effective={FIELDMAP[ga[i]['A']]:ym(ga[i]['B']) for i in range(41,49)}
 print('TYPES',Counter(r['type'] for r in g),'effective',effective,flush=True)
 assert set(effective)==set(r['type'] for r in g)
 assert len(g)==182592 and len(s)==103940
 gs=[r for r in g if r['type']=='utility-scale solar'];gi,gc=mk_index(gs);si,sc=mk_index(s)
 ids=sorted(gi.keys()&si.keys());pairs=[(si[k],gi[k]) for k in ids]
 fields=['year','status','capacity','rating','tech','country','location','retired','name','phase'];checks=[]
 for f in fields:
  same=sum(eq(a,b,f) for a,b in pairs);checks.append({'field':f,'matched_unique_ids':len(pairs),'equal':same,'different':len(pairs)-same,'equality_pct':pct(same,len(pairs)),'interpretation':'same constituent vintage conformance; no elapsed-time revision claim'})
 csvout('R13_solar_same_vintage_field_conformance.csv',checks)
 sub=[(a,b) for a,b in pairs if a['status']==b['status'] and a['status'] in P];known=[(a,b) for a,b in sub if a['year_num'] is not None and b['year_num'] is not None];dy=Counter(b['year_num']-a['year_num'] for a,b in known)
 match={'solar_rows_february':len(s),'solar_rows_in_integrated_august':len(gs),'valid_unique_ids_february':len(si),'valid_unique_ids_integrated':len(gi),'duplicate_id_values_february':sum(v>1 for v in sc.values()),'duplicate_id_values_integrated':sum(v>1 for v in gc.values()),'invalid_id_rows_february':sum(not valid_id(r['id']) for r in s),'invalid_id_rows_integrated':sum(not valid_id(r['id']) for r in gs),'matched_unique_ids':len(ids),'only_february_unique_ids':len(si.keys()-gi.keys()),'only_integrated_unique_ids':len(gi.keys()-si.keys()),'same_prospective_status':len(sub),'same_prospective_status_both_start_years':len(known),'start_year_difference_counts':dict(sorted(dy.items())),'nominal_workbook_month_gap':6,'actual_constituent_release_gap_months':0,'longitudinal_admission':'REJECT — same February 2026 solar constituent release'}
 jout('R13_solar_same_vintage_match.json',match)
 clocks=[];cards=[]
 for typ,release in sorted(effective.items()):
  v=[r for r in g if r['type']==typ];ix,c=mk_index(v);p=[r for r in ix.values() if r['status'] in P];age=monthidx('2026-08')-monthidx(release)
  clocks.append({'technology':typ,'workbook_label_month':'2026-08','constituent_release_month':release,'nominal_month_gap':age,'rows':len(v),'unique_valid_id_rows':len(ix),'duplicate_id_values':sum(x>1 for x in c.values()),'invalid_id_rows':sum(not valid_id(r['id']) for r in v),'prospective_unique_valid_id_rows':len(p),'source':'GIPT About rows 40–48','longitudinal_admission':'HOLD — one constituent vintage only'})
  cards.append(card(typ,p,release,'technology_total'))
  for status in sorted(P):cards.append(card(typ+' / '+status,[r for r in p if r['status']==status],release,'technology_status'))
 csvout('R13_constituent_vintage_clocks.csv',clocks);csvout('R13_start_year_coverage.csv',cards)
 marker=Counter()
 for r in s:
  x=r['other_ids'].upper();tz=bool(re.search(r'\bTZ\s*(?:ID\b|:)' ,x));wk=bool(re.search(r'\bWKSL\s*(?:ID\b|:)' ,x));marker['all']+=1;marker['TZ ID']+=tz;marker['WKSL ID']+=wk;marker['both']+=tz and wk
 jout('R13_rights_marker_counts.json',dict(marker))
 solar_p=[r for r in si.values() if r['status'] in P]
 def tag(r):return bool(re.search(r'\b(?:TZ|WKSL)\s*(?:ID\b|:)',r['other_ids'].upper()))
 def gt20(r):
  c=num(r['capacity']);return c is not None and c>20
 def small(r):
  c=num(r['capacity']);return c is not None and 1<=c<=20
 def residual(r):return not (gt20(r) or small(r))
 scopes=[('All prospective utility-scale rows',solar_p),('Reported capacity >20 MW (native rating)',[r for r in solar_p if gt20(r)]),('Reported capacity 1–20 MW (native rating)',[r for r in solar_p if small(r)]),('Other or unavailable reported capacity',[r for r in solar_p if residual(r)]),('Without detected TZ/WKSL marker',[r for r in solar_p if not tag(r)]),('Reported capacity >20 MW without detected TZ/WKSL marker',[r for r in solar_p if gt20(r) and not tag(r)])]
 csvout('R13_solar_scope_sensitivity.csv',[card(k,v,'2026-02','solar_scope_sensitivity') for k,v in scopes])

 rp=[]
 for r in si.values():
  if r['status'] not in P:continue
  try:d=datetime.strptime(r['research'],'%Y/%m/%d').date();lag=monthidx('2026-02')-monthidx(d.strftime('%Y-%m'))
  except ValueError:lag=None
  rp.append((r['status'],r['region'],lag,r['year_num'] is not None))
 ages=[]
 for label,v in [('All',rp)]+[(k,[x for x in rp if x[0]==k]) for k in sorted(P)]:
  z=[x[2] for x in v if x[2] is not None and x[2]>=0];post=sum(x[2] is not None and x[2]<0 for x in v);older=sum(x>12 for x in z)
  ages.append({'group':label,'prospective_unique_ids':len(v),'valid_nonfuture_last_researched_month':len(z),'last_researched_after_release_month':post,'missing_or_nonconforming_date':len(v)-len(z)-post,'median_month_age':statistics.median(z) if z else '','older_than_12_months':older,'older_than_12_months_pct':pct(older,len(z)),'interpretation':'research-date age, not a project delay or measurement of change'})
 csvout('R13_solar_last_research_age.csv',ages)
 qa={'source_hashes_verified':2,'source_crc_pass':2,'raw_data_rows':len(g)+len(s),'same_vintage_matched_ids':len(ids),'field_checks':len(pairs)*len(fields),'component_clock_rows':len(clocks),'start_year_coverage_cards':len(cards),'data_admission':'single-vintage coverage / same-vintage conformance only; historical transition NOT admitted','record_level_raw_data_redistributed':False}
 jout('R13_verification.json',qa);print(json.dumps(match,indent=2));print('MARKERS',marker);print('AGES',ages);print('QA',qa)
 for c in clocks:print(c)
 for c in cards:
  if c['scope']=='technology_total':print(c)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw-dir',type=Path,required=True);main(p.parse_args().raw_dir)
