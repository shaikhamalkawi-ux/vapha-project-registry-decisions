"""Independent lxml row extraction and baseline enumeration. No R9 extraction import.
The raw scope is the four EIA sheets used by R9, excluding Puerto Rico sheets.
"""
import argparse, csv, gzip, json, hashlib, math, zipfile, collections, calendar, concurrent.futures, posixpath, io, pickle
from pathlib import Path
from lxml import etree
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
SHEETS=('Operating','Planned','Retired','Canceled or Postponed')
FIELDS={'Plant ID','Generator ID','Technology','Nameplate Capacity (MW)','Planned Operation Year','Planned Operation Month','Operating Year','Operating Month','Plant Name'}
R14='efb2944c1fb7e0cbf59a1fe2fc7c68a5fdaf1c28acfdd0ee48e26c171c49651d'
def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def month(s):y,m=map(int,s.split('-'));return 12*y+m-1
def label(m):return f'{m//12:04d}-{m%12+1:02d}'
def intg(x):
    try:v=float(x);return int(v) if math.isfinite(v) and v.is_integer() else None
    except (ValueError,TypeError):return None
def mi(y,m):
    y,m=intg(y),intg(m);return y*12+m-1 if y is not None and m is not None and 1850<=y<=2200 and 1<=m<=12 else None
def mw(x):
    try:v=float(x);return v if math.isfinite(v) and v>=0 else None
    except (ValueError,TypeError):return None
def read_workbook(task):
    raw,r=task;file=raw/r['filename'];assert digest(file)==r['sha256'],file.name
    out={};dup=set();counts={};m=month(r['snapshot']);yr,mo=map(int,r['snapshot'].split('-'))
    with zipfile.ZipFile(file) as z:
        ss=[''.join(t.text or '' for t in x.iter(NS+'t')) for x in etree.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
        rel={x.get('Id'):x.get('Target') for x in etree.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        paths={x.get('name'):rel[x.get(REL+'id')] for x in etree.fromstring(z.read('xl/workbook.xml')).iter(NS+'sheet')}
        def value(c):
            typ=c.get('t');v=c.findtext(NS+'v','')
            return (ss[int(v)] if typ=='s' and v else ''.join(t.text or '' for t in c.iter(NS+'t')) if typ=='inlineStr' else v).strip()
        for sheet in SHEETS:
            target=paths[sheet];target=target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/'+target)
            cols={};count=0
            with z.open(target) as f:
                for _,row in etree.iterparse(f,events=('end',),tag=NS+'row'):
                    i=int(row.get('r'))
                    if i==1:
                        title=' '.join(value(c) for c in row.iterchildren(NS+'c'));assert f'{calendar.month_name[mo]} {yr}' in title,(file.name,sheet,title)
                    elif i==3:
                        cols={c.get('r').rstrip('0123456789'):v for c in row.iterchildren(NS+'c') if (v:=value(c)) in FIELDS}
                        required={'Plant ID','Generator ID','Technology','Nameplate Capacity (MW)','Plant Name'}|({'Planned Operation Year','Planned Operation Month'} if sheet=='Planned' else {'Operating Year','Operating Month'} if sheet=='Operating' else set())
                        assert required<=set(cols.values()),(file.name,sheet,required-set(cols.values()))
                    elif i>=4:
                        d={cols[k]:value(c) for c in row.iterchildren(NS+'c') if (k:=c.get('r').rstrip('0123456789')) in cols}
                        pid=intg(d.get('Plant ID'));gid=d.get('Generator ID','')
                        if pid is not None:
                            count+=1;key=f'{pid}|{gid}'
                            if key in out or key in dup:dup.add(key);out.pop(key,None)
                            elif gid:out[key]=(sheet,d.get('Technology',''),mw(d.get('Nameplate Capacity (MW)')),mi(d.get('Planned Operation Year'),d.get('Planned Operation Month')),mi(d.get('Operating Year'),d.get('Operating Month')),d.get('Plant Name',''))
                            else:dup.add(key)
                    row.clear()
                    while row.getprevious() is not None:del row.getparent()[0]
            counts[sheet]=count
    return m,out,dup,dict(ref=r['snapshot'],filename=file.name,sha256=r['sha256'],rows=sum(counts.values()),unique_with_id=len(out),ambiguous_or_empty_ids=len(dup),**{s:counts[s] for s in SHEETS})
def classify(before,after,ambiguous,key,start,end,asc):
    if key in ambiguous:return 'ambiguous'
    if key not in after:return 'missing'
    s,t,w,p,o,n=after[key];bt=before[key][1]
    if not t or not bt or t!=bt:return 'technology_mismatch'
    if s=='Operating':
        if o is None:return 'operating_date_missing'
        if o<=start:return 'prebaseline_operating_date'
        if o>asc:return 'future_operating_date'
        return 'yes' if o<=end else 'operating_late'
    return {'Planned':'still_planned','Canceled or Postponed':'canceled_or_postponed'}.get(s,'other_unresolved')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--raw',type=Path,required=True);ap.add_argument('--ledger',type=Path,default=Path(__file__).resolve().parents[1]/'inputs/frozen_readout.csv.gz');ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--workers',type=int,default=3);ap.add_argument('--cache',type=Path,required=True);ap.add_argument('--selected',nargs='*');a=ap.parse_args();root=a.root;o=root/'outputs';o.mkdir(exist_ok=True);assert digest(a.ledger)=='90838e34082c1a951ed6843d4d845a89fc8c2d2daf225c7c92d2b7a9b1813a20'
    reg=list(csv.DictReader((root/'inputs/R9_eia_sources.csv').open()));reg=[r for r in reg if r['snapshot']>='2023-12'];assert len(reg)==35
    with gzip.open(a.ledger,'rt',encoding='utf-8') as f:
        p=list(csv.DictReader(f))
    cells=collections.defaultdict(dict)
    for r in p:
        k=(month(r['start']),int(r['h']),int(r['lag']));assert r['key'] not in cells[k];cells[k][r['key']]=r
    selected={k[0] for k in cells}|{sum(k) for k in cells};assert len(selected)<=35
    a.cache.mkdir(parents=True,exist_ok=True)
    data={};audit=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as ex:
        jobs={}
        for r in reg:
            if month(r['snapshot']) not in selected:continue
            cache=a.cache/(r['snapshot']+'_'+r['sha256']+'.pkl')
            if cache.exists():
                assert digest(a.raw/r['filename'])==r['sha256'];m,records,ambig,ar=pickle.loads(cache.read_bytes());data[m]=(records,ambig);audit.append(ar)
            elif a.selected is None or r['snapshot'] in a.selected:jobs[ex.submit(read_workbook,(a.raw,r))]=cache
        for j in concurrent.futures.as_completed(jobs):
            m,records,ambig,ar=j.result();data[m]=(records,ambig);audit.append(ar);cache=jobs[j];temp=cache.with_suffix('.tmp');temp.write_bytes(pickle.dumps((m,records,ambig,ar)));temp.replace(cache);print('replayed',ar['ref'],ar['rows'],flush=True)
    differences=[];n=0;baseline_cells=[]
    for (st,h,lag),expected in sorted(cells.items()):
        if st not in data or st+h+lag not in data:continue
        b,_=data[st];f,ambig=data[st+h+lag];keys={k for k,v in b.items() if v[0]=='Planned' and v[3] is not None and st<v[3]<=st+h}
        for key in sorted(keys^set(expected)):differences.append(dict(start=label(st),h=h,lag=lag,key=key,field='cohort_membership',raw=key in keys,archived=key in expected))
        for key in sorted(keys&set(expected)):
            r=expected[key];s,t,w,pd,od,name=b[key];actual=classify(b,f,ambig,key,st,st+h,st+h+lag);n+=1
            # Independently check inclusion, baseline technology/weight/lead and outcome.
            checks={'technology':(t,r['technology']),'lead':(pd-st,int(float(r['lead']))),'class':(actual,r['class'])}
            for field,(v,z) in checks.items():
                if v!=z:differences.append(dict(start=label(st),h=h,lag=lag,key=key,field=field,raw=v,archived=z))
            if w is None or not math.isclose(w,float(r['mw']),rel_tol=1e-10,abs_tol=1e-8):differences.append(dict(start=label(st),h=h,lag=lag,key=key,field='mw',raw=w,archived=r['mw']))
        baseline_cells.append(dict(start=label(st),h=h,lag=lag,raw_n=len(keys),archived_n=len(expected),same_keys=keys==set(expected)))
    def write(name,rows,fields=None):
        with (o/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)
    if not baseline_cells:print('No completed cohort comparisons yet.');return
    write('R15_raw_source_audit.csv',sorted(audit,key=lambda r:r['ref']));write('R15_raw_cohort_checks.csv',baseline_cells);write('R15_raw_differences.csv',differences,['start','h','lag','key','field','raw','archived'])
    summary=dict(raw_files=len(data),source_rows=sum(x['rows'] for x in audit),raw_cohort_cells=len(baseline_cells),total_cohort_cells=len(cells),row_checks=n,archived_ledger_rows=len(p),differences=len(differences),status='FAIL' if differences else 'PASS' if n==len(p) else 'PARTIAL_PASS',scope='independent extraction of available replayed R14 baseline/ascertainment workbooks, four sheets; exact key cohort, technology, baseline weight, lead, class')
    (o/'R15_raw_replay_summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary,flush=True);assert summary['status']!='FAIL'
if __name__=='__main__':main()
