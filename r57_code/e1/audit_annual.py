"""Read-only documentary linkage of selected EIA-860M cases to annual EIA-860.
Usage: python audit_annual.py INPUT_DIR OUTPUT_DIR
Uses OOXML directly; never modifies source files. Same-plant alternatives are screening only.
"""
import csv, hashlib, io, json, re, sys, zipfile, posixpath
from pathlib import Path
from fractions import Fraction
from collections import Counter, defaultdict
from lxml import etree as ET
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
RNS='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def sha(b):return hashlib.sha256(b).hexdigest()
def xrows(book):
    with zipfile.ZipFile(io.BytesIO(book)) as z:
        assert z.testzip() is None
        ss=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            ss=[''.join(t.text or '' for t in si.iter(NS+'t')) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(NS+'si')]
        rel={x.attrib['Id']:posixpath.normpath('xl/'+x.attrib['Target'].lstrip('/')) if not x.attrib['Target'].startswith('/') else x.attrib['Target'][1:] for x in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        for sheet in ET.fromstring(z.read('xl/workbook.xml')).iter(NS+'sheet'):
            name=sheet.attrib['name']; target=rel[sheet.attrib[RNS+'id']]
            def iterator(target=target):
                with z.open(target) as f:
                    for _,row in ET.iterparse(f,events=('end',),tag=NS+'row'):
                        d={}
                        for c in row.iterchildren(NS+'c'):
                            v=c.findtext(NS+'v',''); typ=c.get('t',''); col=re.match(r'[A-Z]+',c.get('r')).group()
                            if typ=='s':v=ss[int(v)]
                            elif typ=='inlineStr':v=''.join(t.text or '' for t in c.iter(NS+'t'))
                            d[col]=v
                        yield int(row.attrib['r']),d
                        row.clear()
                        while row.getprevious() is not None: del row.getparent()[0]
            yield name,iterator()
def norm(s):return str(s or '').strip()
def write(path,rows,fields=None):
    if fields is None: fields=list(rows[0])
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
EXPECTED={2024:'0aaae04812cd4ab87a3e346bdf93848a3cc15053fd4dc2a4cf82d2aeac95f12b',2025:'2b27929d26cc1da9ad6a530da1cac6718cd8496098ee560c4d47cfffd96d08ba'}
SELECT=['Plant Code','Plant Name','Generator ID','Technology','Nameplate Capacity (MW)','Status','Operating Month','Operating Year','Effective Month','Effective Year','Current Month','Current Year','Retirement Month','Retirement Year','Previously Canceled']
def main(root,out):
    out.mkdir(parents=True,exist_ok=True)
    casepath=root/'EIA_860M_absent_generator_examples_27.csv';assert sha(casepath.read_bytes())=='f59fca17c994cbc2045e9de8025b7ffa0aadac3aced944574ff6a5814744952d'
    cases=list(csv.DictReader(casepath.open()));keys={(c['plant_code'],c['generator_id']) for c in cases};assert len(keys)==len(cases)==27 and sum(int(c['cohort_record_instances']) for c in cases)==45
    plants={k[0] for k in keys};index=defaultdict(list);plantrows=defaultdict(list);manifest=[];counts={};layouts=[]
    for y,h in EXPECTED.items():
        p=root/f'eia860{y}.zip';assert sha(p.read_bytes())==h
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            for n in z.namelist():manifest.append(dict(year=y,archive=p.name,archive_sha256=h,member=n,size=z.getinfo(n).file_size,sha256=sha(z.read(n))))
            name=f'3_1_Generator_Y{y}.xlsx';book=z.read(name)
            for sheet,rows in xrows(book):
                header=None;count=0
                for rn,cells in rows:
                    if rn==2:
                        header={v:k for k,v in cells.items() if v};assert all(k in header for k in SELECT[:6]);continue
                    if rn<3:continue
                    d={f:norm(cells.get(header.get(f,''))) for f in SELECT};pc=d['Plant Code'];gi=d['Generator ID']
                    if not re.fullmatch(r'\d+',pc) or not gi:continue
                    count+=1
                    if pc not in plants:continue
                    row=dict(annual_year=y,workbook=name,sheet=sheet,source_row=rn,**d)
                    plantrows[y,pc].append(row);index[y,pc,gi].append(row)
                counts[f'{y}/{sheet}']=count
            for sheet,rows in xrows(z.read(f'LayoutY{y}.xlsx')):
                for rn,cells in rows:
                    vals=[v for v in cells.values() if v.strip()]
                    if any(re.search(r'generator status|status code|operating year|operating month|previously canceled|retirement year|retirement month',v,re.I) for v in vals):
                        layouts.append(dict(year=y,sheet=sheet,row=rn,text=' | '.join(vals)))
    summary=[];exact=[];alternates=[];statuses=Counter()
    for c in cases:
        pc,gi=c['plant_code'],c['generator_id'];weights={Fraction(x.strip()) for x in c['baseline_mw_values'].split(';')}
        row=dict(c)
        for y in EXPECTED:
            hits=index[y,pc,gi];sameplant=plantrows[y,pc];status='unique_exact' if len(hits)==1 else 'multiple_exact' if hits else 'absent_exact'
            row.update({f'{y}_match':status,f'{y}_sheet':'; '.join(x['sheet'] for x in hits),f'{y}_status':'; '.join(x['Status'] for x in hits),f'{y}_technology':'; '.join(x['Technology'] for x in hits),f'{y}_mw':'; '.join(x['Nameplate Capacity (MW)'] for x in hits),f'{y}_operating_date':'; '.join(f"{x['Operating Year']}-{x['Operating Month']}" if x['Operating Year'] else '' for x in hits),f'{y}_retirement_date':'; '.join(f"{x['Retirement Year']}-{x['Retirement Month']}" if x['Retirement Year'] else '' for x in hits),f'{y}_plant_rows':len(sameplant)})
            for x in hits:exact.append(dict(case_generator_id=gi,case_plant=pc,**x))
            cand=[]
            for x in sameplant:
                if x['Generator ID']==gi:continue
                tech=x['Technology']==c['baseline_technology'];cap=bool(x['Nameplate Capacity (MW)']) and Fraction(x['Nameplate Capacity (MW)']) in weights
                if tech and cap:
                    cand.append(x);alternates.append(dict(case_generator_id=gi,case_plant=pc,screen='same plant, technology and exact baseline nameplate MW; NOT identity proof',**x))
            row[f'{y}_alternative_candidates']='; '.join(x['Generator ID']+' ['+x['sheet']+']' for x in cand)
        row['ever_exact']=str(any(index[y,pc,gi] for y in EXPECTED)).lower();row['ever_exact_same_technology']=str(any(x['Technology']==c['baseline_technology'] for y in EXPECTED for x in index[y,pc,gi])).lower();summary.append(row)
    write(out/'case_reconciliation.csv',summary);write(out/'exact_annual_rows.csv',exact);write(out/'same_plant_screening_candidates.csv',alternates,fields=['case_generator_id','case_plant','screen','annual_year','workbook','sheet','source_row']+SELECT);write(out/'source_manifest.csv',manifest);write(out/'layout_locators.csv',layouts)
    qa=dict(status='PASS',input_hashes=3,zip_crc=2,annual_rows_scanned=counts,case_rows=27,cohort_record_instances=45,exact_matches_by_year={str(y):sum(bool(index[y,c['plant_code'],c['generator_id']]) for c in cases) for y in EXPECTED},ever_exact=sum(r['ever_exact']=='true' for r in summary),ever_exact_same_technology=sum(r['ever_exact_same_technology']=='true' for r in summary),exact_source_rows=len(exact),multiple_exact_cases=sum(r[f'{y}_match']=='multiple_exact' for r in summary for y in EXPECTED),same_plant_screening_rows=len(alternates),scope='retrospective annual documentary comparison; no verified crosswalk, causal explanation, or contemporaneous relabeling')
    (out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
