"""Frozen source-field parser extracted without private artifact IDs.
Functions copied verbatim from the admitted R22 parser; R23 missing-technology guard is in run_temporal_transfer.py.
"""

from pathlib import Path
from collections import defaultdict, Counter
from fractions import Fraction as F
from decimal import Decimal
import zipfile, xml.etree.ElementTree as ET
N="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
SHEETS=("Operating","Planned","Retired","Canceled or Postponed")

def dateindex(y,m):
 try:
  y=int(y);m=int(m)
  return 12*y+m-1 if 1900<=y<=2200 and 1<=m<=12 else None
 except (ValueError,TypeError):return None

def read_workbook(path):
 out=defaultdict(list);audit=[]
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  strings=[''.join(x.text or '' for x in a.iter(N+'t')) for a in ET.fromstring(z.read('xl/sharedStrings.xml'))]
  rels={e.attrib['Id']:e.attrib['Target'].lstrip('/') for e in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
  sheets={e.attrib['name']:rels[e.attrib[R+'id']] for e in ET.fromstring(z.read('xl/workbook.xml')).iter(N+'sheet')}
  for sheet in SHEETS:
   target=sheets[sheet];target=target if target.startswith('xl/') else 'xl/'+target
   hdr=None;num=0
   with z.open(target) as fh:
    for _,e in ET.iterparse(fh,events=('end',)):
     if e.tag!=N+'row':continue
     d={}
     for c in e:
      col=c.attrib.get('r','').rstrip('0123456789')
      if hdr is not None and col not in wanted:continue
      v=c.findtext(N+'v');t=c.attrib.get('t')
      if t=='inlineStr':v=''.join(x.text or '' for x in c.iter(N+'t'))
      if v is not None:d[col]=(strings[int(v)] if t=='s' else v).strip()
     row=int(e.attrib['r']);e.clear()
     if hdr is None:
      if {'Plant ID','Generator ID','Technology','Nameplate Capacity (MW)'}<=set(d.values()):
       hdr={v:k for k,v in d.items()};wanted={hdr.get(x) for x in ['Plant ID','Generator ID','Technology','Nameplate Capacity (MW)','Planned Operation Year','Planned Operation Month','Operating Year','Operating Month','Status']}
      continue
     get=lambda name:d.get(hdr.get(name,''),'')
     plant=get('Plant ID');gen=get('Generator ID');tech=get('Technology')
     if not plant.isdigit() or not gen:continue
     key=(str(int(plant)),gen)
     if sheet=='Planned':m=dateindex(get('Planned Operation Year'),get('Planned Operation Month'))
     elif sheet in ('Operating','Retired'):m=dateindex(get('Operating Year'),get('Operating Month'))
     else:m=None
     mw=get('Nameplate Capacity (MW)')
     try:
      raw=Decimal(mw);rounded=raw.quantize(Decimal('0.1'));capacity=F(rounded if abs(raw-rounded)<Decimal('0.00000001') else raw)
     except Exception:capacity=None
     out[key].append(dict(sheet=sheet,technology=tech,month=m,weight=capacity,raw_mw=mw,row=row,native_status=get('Status')));num+=1
   assert hdr is not None,(path,sheet)
   audit.append(dict(sheet=sheet,rows_with_key=num,headers=hdr))
 return out,audit

def classify(base,matches,s,h,a):
 if len(matches)!=1:return 'U','absent' if not matches else 'duplicate_key'
 d=matches[0]
 if d['technology']!=base['technology']:return 'U','technology_changed'
 if d['sheet'] in ('Planned','Canceled or Postponed'):return 'N',d['sheet']
 if d['sheet']=='Operating' and d['month'] is not None:
  if s<d['month']<=h:return 'P','operating_in_horizon'
  if h<d['month']<=a:return 'N','operating_after_horizon'
 return 'U','other_or_invalid_operating_date'

def decision(L,U,t):return 'AT_OR_ABOVE' if L>=t else ('BELOW' if U<t else 'UNRESOLVED')
