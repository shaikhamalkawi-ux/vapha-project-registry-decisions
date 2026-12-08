from pathlib import Path
from zipfile import ZipFile
import csv, io, json, hashlib, base64, os
from fractions import Fraction as F
ROOT=Path(__file__).parent
ARCHIVE=Path(os.environ.get('VAPHA_R56_ARCHIVE',str(ROOT/'R56_Public_Archive_Pinned_46478afa.zip')))
UX1=Path(os.environ.get('VAPHA_UX1_HTML',str(ROOT/'practitioner.html' if (ROOT/'practitioner.html').exists() else ROOT.parent.parent/'docs'/'practitioner.html')))
assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()=='a956bcaf4f2cbae4e2b1c5dca3d6f549a43994efdef58d13c6f1a015e9facf52'
assert hashlib.sha256(UX1.read_bytes()).hexdigest()=='732bd72f0c2414285580db826f7e31d56ea543debcf00303ed1e2053d9c69577'
with ZipFile(ARCHIVE) as z:
 def read(n):return list(csv.DictReader(io.StringIO(z.read(n).decode())))
 ledger=read('r54/expected/evidence_ledger.csv');raw=read('r54/data/original_source_rows.csv');cards=read('data/card_aggregates.csv')
 sources={q:next(r['source_url'] for r in raw if r['quarter']==q) for q in ['FY2025_Q1','FY2025_Q4']}
 rows={}
 for q in sources:
  rows[q]=[dict(id=r['pars_id'],raw=r['source_label'],label={'+':'P','-':'N','?':'U'}[r['state']],weight='1') for r in ledger if r['baseline_quarter']=='FY2025_Q1' and r['readout_quarter']==q and r['evidence_mode']=='current_report']
 assert len(rows['FY2025_Q1'])==len(rows['FY2025_Q4'])==13
 assert {r['id'] for r in rows['FY2025_Q1']}=={r['id'] for r in rows['FY2025_Q4']}
 for q in rows:
  for r in rows[q]:
   orig=[a for a in raw if a['quarter']==q and a['pars_id']==r['id']]
   assert (not orig and r['raw']=='') or (len(orig)==1 and orig[0]['success_label']==r['raw'])
 eia={m:{k:next(x[k] for x in cards if x['cohort']=='2025-12_H6' and x['order']=='3' and x['metric']==m) for k in ('P','Q','M','W')} for m in ('count','MW')}
 assert eia['count']==dict(P='274',Q='302',M='14',W='590')
 assert F(eia['MW']['W'])==49221
 for k,v in eia['MW'].items(): eia['MW'][k]=str(float(F(v))) if F(v).denominator!=1 else str(F(v).numerator)
 simple=[dict(id=f'P{i:02}',raw=('completion certificate' if i<=7 else 'late completion recorded' if i==8 else 'forecast only' if i==9 else 'absent from update'),label='P' if i<=7 else 'N' if i==8 else 'U',weight='1') for i in range(1,11)]
 weighted=[dict(id=f'G{i+1}',raw=raw,label=lab,weight=str(w)) for i,(raw,lab,w) in enumerate([('completion certificate','P',40),('completion certificate','P',10),('late completion recorded','N',20),('forecast only','U',25),('absent from update','U',5)])]
 data={'doe':rows,'sourceUrls':sources,'simple':simple,'weighted':weighted,'eia':eia}
 (ROOT/'scenario_data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
 for name,r in [('DOE_FY2025_Q1_roster_Q1',rows['FY2025_Q1']),('DOE_FY2025_Q1_roster_Q4',rows['FY2025_Q4']),('training_10_projects',simple),('training_weighted_5_projects',weighted)]:
  with (ROOT/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
   w=csv.writer(f);w.writerow(['project_id','status','weight']);w.writerows([[x['id'],{'P':'success','N':'not_success','U':'unresolved'}[x['label']],x['weight']] for x in r])
 # Reuse the actual pinned arithmetic engine, byte-exact function block (not a new algorithm).
 src=UX1.read_text();engine=src[src.index('function parseDecimal('):src.index('function parseCSV(')]
 assert 'function calculate(' in engine and 'function percent(' in engine
 (ROOT/'engine_reference.js').write_text(engine)
 template=(ROOT/'guide_template.html').read_text()
 html=template.replace('/*__ENGINE__*/',engine).replace('/*__DATA__*/',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')).replace('/*__XLSX__*/',base64.b64encode((ROOT/'DOE_Q4_example.xlsx').read_bytes()).decode('ascii'))
 (ROOT/'start.html').write_text(html)
 print('generated',len(html),'chars; all 26 DOE rows reconciled; EIA',eia)
