"""Read-only original XLSX parser; verified on three pinned source workbooks in R58.
No network or workbook modification.
"""
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import hashlib, sys, csv, posixpath
from fractions import Fraction
ROOT=Path(__file__).resolve().parent
SPECS={
 '2022':('IEA_Hydrogen_Projects_Database_2022_quality_checked.xlsx','413bcb1f0a9b5bb2ad3459226f49883161756913',702992,1482),
 '2023':('IEA_Hydrogen_Projects_Database_2023_quality_checked.xlsx','870fc05a810db8fc428fe61905d45ed2c13193b9',975026,2005),
 'out':('IEA_Hydrogen_Projects_Database_2023_only2023_outcome.xlsx','5d029143937911590f9f6298e4e3055bb521ae29',473279,128)}
N={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','p':'http://schemas.openxmlformats.org/package/2006/relationships'}
def q(tag):return '{'+N['x']+'}'+tag
def load(root,spec):
 name,sha,size,maxrow=spec; path=root/name;b=path.read_bytes()
 assert len(b)==size and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==sha, name
 with ZipFile(path) as z:
  assert z.testzip() is None
  wb=ET.fromstring(z.read('xl/workbook.xml'));rl=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
  sh=next(s for s in wb.findall('.//x:sheet',N) if s.get('name')=='Projects');rid=sh.get('{'+N['r']+'}id')
  target=next(r.get('Target') for r in rl if r.get('Id')==rid)
  target=target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/'+target)
  ss=[''.join(t.text or '' for t in si.iter(q('t'))) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall(q('si'))] if 'xl/sharedStrings.xml' in z.namelist() else []
  rows=[]
  for row in ET.fromstring(z.read(target)).iter(q('row')):
   r=int(row.get('r'))
   if not 5<=r<=maxrow:continue
   d={'row':r}
   for c in row.findall(q('c')):
    col=''.join(k for k in c.get('r','') if k.isalpha())
    if col not in {'A','B','C','D','E','F','G','AA'}:continue
    v=c.find(q('v'));val=v.text if v is not None else ''
    if c.get('t')=='s' and val:val=ss[int(val)]
    elif c.get('t')=='inlineStr':val=''.join(t.text or '' for t in c.iter(q('t')))
    d[col]=val or ''
   if d.get('A') and d['A']!='0':rows.append(d)
 return rows

