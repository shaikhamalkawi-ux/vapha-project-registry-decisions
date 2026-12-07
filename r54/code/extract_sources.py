#!/usr/bin/env python3
"""Re-extract DOE table cells from the five preserved original agency PDFs.

Requires pdfplumber==0.11.9. No OCR, fuzzy ID matching, inferred outcome,
or replacement of agency labels is used. Run from any directory.
"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ['quarter','pars_id','program','project_name','site','cd2_tpc_usd',
          'latest_tpc_usd','project_status','fy_completed','success_label',
          'schedule_lt5_label','schedule_gt5_label','source_file','source_page']

def norm(x):
    return ' '.join((x or '').split())

def extract():
    import pdfplumber
    manifest=json.loads((ROOT/'sources/manifest.json').read_text())
    rows=[]; summaries=[]
    for source in manifest['reports']:
        path=ROOT/source['file']
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != source['sha256']:
            raise ValueError(f'Source hash mismatch: {path.name}')
        with pdfplumber.open(path) as pdf:
            assert len(pdf.pages)==3, (path,len(pdf.pages))
            p0=norm(pdf.pages[0].extract_text())
            for phrase in ['90% of capital asset projects','original scope',
                           '110% of','CD-2 TPC']:
                assert phrase in p0, (source['quarter'],phrase)
            page=pdf.pages[1]
            tables=page.extract_tables()
            candidates=[t for t in tables if any(len(r)>1 and 'PARS II' in (r[1] or '') for r in t)]
            assert len(candidates)==1, (source['quarter'],len(candidates))
            cohort=[]
            for r in candidates[0]:
                cells=[norm(x) for x in r]
                if len(cells)!=11 or not re.fullmatch(r'\d+',cells[1]):
                    continue
                x=dict(zip(['program','pars_id','project_name','site','cd2_tpc_usd',
                            'latest_tpc_usd','project_status','fy_completed','success_label',
                            'schedule_lt5_label','schedule_gt5_label'],cells))
                for k in ['cd2_tpc_usd','latest_tpc_usd']:
                    x[k]=str(int(x[k].replace(',','')))
                x.update(quarter=source['quarter'],source_file=source['file'],source_page='2')
                cohort.append(x)
            assert len(cohort)==len({x['pars_id'] for x in cohort})>0
            st=[t for t in tables if any((r[0] or '')=='# Projects' for r in t)]
            assert len(st)==1, source['quarter']
            vals={norm(r[0]):norm(r[1]) for r in st[0] if len(r)>1}
            summary={'quarter':source['quarter'],'official_n':int(vals['# Projects']),
                     'official_success':int(vals['# Success']),
                     'official_display_percent':int(vals['% Success'].rstrip('%')),
                     'header_basis':source['header_basis'], 'target_numerator':9,'target_denominator':10}
            assert len(cohort)==summary['official_n']
            assert sum(x['success_label'].startswith('Yes') for x in cohort)==summary['official_success']
            assert '(F): (Forecast)' in norm(page.extract_text())
            rows.extend(cohort);summaries.append(summary)
    return rows,summaries

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true')
    args=ap.parse_args(); rows,summaries=extract()
    if args.check:
        with (ROOT/'data/source_rows.csv').open(newline='') as f:
            expected=list(csv.DictReader(f))
        assert rows==expected,'Extracted rows differ from frozen table'
        assert summaries==json.loads((ROOT/'data/official_summaries.json').read_text())
        print(json.dumps({'status':'PASS_RAW_PDF_EXTRACTION','reports':len(summaries),
                          'rows':len(rows),'project_ids':len({r['pars_id'] for r in rows})}))
    else:
        with (ROOT/'data/source_rows.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n');w.writeheader();w.writerows(rows)
        (ROOT/'data/official_summaries.json').write_text(json.dumps(summaries,indent=2)+'\n')
        print(f'Wrote {len(rows)} source rows and {len(summaries)} official summaries.')

if __name__=='__main__':main()
