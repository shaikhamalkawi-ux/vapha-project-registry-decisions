"""Independent standard-library OOXML reader: full exact-key scan of C/G columns,
then compare source-row locators and selected values to primary extraction.
Usage: python verify_exact_rows.py INPUT_DIR OUTPUT_DIR
"""
import csv,sys,zipfile,io,xml.etree.ElementTree as E,hashlib,json
from pathlib import Path
from collections import Counter
root,out=Path(sys.argv[1]),Path(sys.argv[2]); n='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
cases=list(csv.DictReader((root/'EIA_860M_absent_generator_examples_27.csv').open())); keys={(x['plant_code'],x['generator_id']) for x in cases}; actual=[]; counts={}
for year in (2024,2025):
 with zipfile.ZipFile(root/f'eia860{year}.zip') as a,zipfile.ZipFile(io.BytesIO(a.read(f'3_1_Generator_Y{year}.xlsx'))) as w:
  ss=[''.join(x.text or '' for x in si.iter(n+'t')) for si in E.fromstring(w.read('xl/sharedStrings.xml')).findall(n+'si')]
  names=[s.attrib['name'] for s in E.fromstring(w.read('xl/workbook.xml')).iter(n+'sheet')];assert names==['Operable','Proposed','Retired and Canceled']
  for i,name in enumerate(names,1):
   with w.open(f'xl/worksheets/sheet{i}.xml') as f:
    c=0; hdr={}
    for _,row in E.iterparse(f,events=('end',)):
     if row.tag!=n+'row':continue
     rn=int(row.attrib['r']); vals={}
     for cell in row.findall(n+'c'):
      col=cell.attrib['r'].rstrip('0123456789');v=cell.findtext(n+'v',''); typ=cell.get('t');vals[col]=(ss[int(v)] if typ=='s' else v).strip()
     if rn==2:hdr={v:k for k,v in vals.items() if v};assert hdr['Plant Code']=='C' and hdr['Generator ID']=='G'
     if rn>=3:
      key=(vals.get('C',''),vals.get('G',''))
      if key[0].isdigit() and key[1]:c+=1
      if key in keys:
       get=lambda x:vals.get(hdr.get(x,''),'')
       actual.append((str(year),name,str(rn),*key,get('Technology'),get('Nameplate Capacity (MW)'),get('Status'),get('Operating Year'),get('Operating Month')))
     row.clear()
    counts[f'{year}/{name}']=c
expected=[tuple(x[k] for k in ['annual_year','sheet','source_row','Plant Code','Generator ID','Technology','Nameplate Capacity (MW)','Status','Operating Year','Operating Month']) for x in csv.DictReader((out/'exact_annual_rows.csv').open())]
assert sorted(actual)==sorted(expected)
q=json.loads((out/'QA.json').read_text());assert q['annual_rows_scanned']==counts and len(actual)==32
q.update(independent_exact_row_check='PASS',independent_exact_rows=len(actual),independent_row_counts_reconciled=6)
(out/'QA.json').write_text(json.dumps(q,indent=2)+'\n');print('PASS: 32 exact rows and all six annual sheet counts')
