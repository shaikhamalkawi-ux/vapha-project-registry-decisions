"""Compare annual commercial-operation dates with archived monthly documentary observations.
No revision of primary labels; no assumed crosswalk. Usage: python check_followup.py INPUT_DIR OUTPUT_DIR PINNED_ZIP
"""
from pathlib import Path
from collections import defaultdict, Counter
import csv,gzip,io,hashlib,json,sys,zipfile
from fractions import Fraction as F
root,out,public=Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3])
assert hashlib.sha256(public.read_bytes()).hexdigest()=='a956bcaf4f2cbae4e2b1c5dca3d6f549a43994efdef58d13c6f1a015e9facf52'
from audit_annual import write
cases=list(csv.DictReader((out/'case_reconciliation.csv').open()));exact=list(csv.DictReader((out/'exact_annual_rows.csv').open()));annual=defaultdict(list)
for x in exact:annual[x['case_plant'],x['case_generator_id']].append(x)
ledger=defaultdict(list)
with zipfile.ZipFile(public) as z:
    for p,h in [('reviewer/ledger/inputs/eia_ledger.csv.gz','6e22372298d169d4bbfcef29e028a89ce435d292b0705dc48457f57977d56d5c'),('reviewer/effect_robustness/inputs/eia_intermediate_ledger.csv.gz',None)]:
        b=z.read(p)
        if h:assert hashlib.sha256(b).hexdigest()==h
        for x in csv.DictReader(io.StringIO(gzip.decompress(b).decode())):ledger[x['plant_id'],x['generator_id']].append(x)
assert sum(map(len,ledger.values()))==59816
month=lambda y,m:int(y)*12+int(m)-1
follow=[];opcases=[];yr=[]
for c in cases:
    k=c['plant_code'],c['generator_id'];lr=ledger[k];m=c['later_inventory_month_absent'];windows=c['cohort_windows'].split('; ')
    assert len(windows)==int(c['cohort_record_instances'])
    later=[x for x in lr if x['ascertainment']>m and x['endpoint_sheet'] and x['endpoint_technology']==c['baseline_technology']]
    later_known=[x for x in later if x['label'] in ('P','N')]
    observed=sorted({(x['ascertainment'],x['endpoint_sheet'],x['endpoint_month_index']) for x in later})
    follow.append(dict(plant_code=k[0],generator_id=k[1],absence_month=m,cohort_instances=len(windows),later_comparable_rows=len(later),later_known_label_rows=len(later_known),later_comparable_observations='; '.join('|'.join(x) for x in observed),scope='only frozen cohort ledger observations, not complete monthly inventory'))
    for win in windows:
        rows=[x for x in lr if x['cohort']==win];assert len(rows)==4
        a=next(x for x in rows if x['lag']=='0');b=next(x for x in rows if x['lag']=='3');assert a['label'] in ('P','N') and b['label']=='U' and b['reason']=='absent' and b['ascertainment']==m
        for x in annual[k]:
            if x['sheet']!='Operable' or x['Status']!='OP' or not x['Operating Year'] or not x['Operating Month']:continue
            assert x['Technology']==c['baseline_technology'];date=month(x['Operating Year'],x['Operating Month']);start=month(*a['baseline'].split('-'));end=start+int(a['horizon']);new='P' if start<date<=end else 'N' if date>end else 'U'
            witnesses=sorted({(v['ascertainment'],v['endpoint_row']) for v in later if v['endpoint_sheet']=='Operating' and v['endpoint_month_index'] and int(v['endpoint_month_index'])==date})
            opcases.append(dict(plant_code=k[0],generator_id=k[1],cohort=win,baseline=a['baseline'],deadline=f'{end//12}-{end%12+1:02d}',absence_month=m,annual_source_year=x['annual_year'],annual_source_row=x['source_row'],annual_operation=f"{x['Operating Year']}-{int(x['Operating Month']):02d}",deadline_documentary_label=new,lag0_label=a['label'],lag3_label=b['label'],baseline_MW=a['baseline_mw'],later_monthly_same_date='; '.join('|'.join(v) for v in witnesses),later_monthly_witness_count=len(witnesses),admission='retrospective comparison only'))
for y in ['2024','2025','2026']:
    a=[c for c in cases if c['later_inventory_month_absent'].startswith(y)]
    yr.append(dict(absence_year=y,cases=len(a),cohort_instances=sum(int(c['cohort_record_instances']) for c in a),matched_in_same_annual_year=sum(c.get(y+'_match')=='unique_exact' for c in a) if y!='2026' else 'NOT_AVAILABLE',matched_in_either_year=sum(c['ever_exact']=='true' for c in a)))
write(out/'monthly_followup.csv',follow);write(out/'annual_operation_witnesses.csv',opcases);write(out/'absence_year_coverage.csv',yr)
q=json.loads((out/'QA.json').read_text());q.update(pinned_public_archive_sha256=hashlib.sha256(public.read_bytes()).hexdigest(),monthly_ledger_rows=59816,targeted_instances_reconciled=sum(int(c['cohort_record_instances']) for c in cases),ever_exact_matched_instances=sum(int(c['cohort_record_instances']) for c in cases if c['ever_exact']=='true'),annual_operating_ids=len({(r['plant_code'],r['generator_id']) for r in opcases}),annual_operating_witness_instances=len(opcases),annual_operating_witness_instances_agree_earlier=sum(x['deadline_documentary_label']==x['lag0_label'] for x in opcases),annual_operating_witness_instances_later_monthly_confirmed=sum(x['later_monthly_witness_count']>0 for x in opcases),cases_with_later_comparable_observations=sum(x['later_comparable_rows']>0 for x in follow),cases_with_later_known_label_rows=sum(x['later_known_label_rows']>0 for x in follow),historical_primary_labels_modified=0,case_absence_causes_confirmed=0)
(out/'QA.json').write_text(json.dumps(q,indent=2)+'\n');print(json.dumps(q,indent=2));print(opcases)
