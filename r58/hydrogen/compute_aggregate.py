"""Read the three pinned source files (not bundled), output only aggregate results.
Usage: python reproduce.py ORIGINALS_DIR OUTPUT_JSON
Original workbooks: see source_manifest.json. No network or inferred data.
"""
import sys,json,collections,hashlib
from pathlib import Path
from fractions import Fraction as F
from raw_reader import SPECS,load
from verify_hydrogen import calc
root=Path(sys.argv[1]);out=Path(sys.argv[2]);manifest=json.loads((Path(__file__).parent/'source_manifest.json').read_text());
for a in manifest['sources']:
 p=root/a['name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==a['sha256']
D={k:load(root,v) for k,v in SPECS.items()};assert [len(D[k]) for k in ('2022','2023','out')]==[1471,1994,124]
maps={k:collections.defaultdict(list) for k in D}
for k,rs in D.items():
 for x in rs:maps[k][x['A']].append(x)
planned={'FID','Under construction','FID/Construction','Feasibility study','Concept'};rows=[]
for b in D['2023']:
 if b.get('D')!='2023' or b.get('F') not in planned or not b.get('G') or b['G']=='NG w CCUS' or not b.get('AA'):continue
 try:w=F(b['AA'])
 except ValueError:continue
 if w<=0:continue
 assert len(maps['2023'][b['A']])==len(maps['out'].get(b['A'],[]))==1
 o=maps['out'][b['A']][0];assert b.get('C') and o.get('C')==b.get('C') and o.get('G')==b.get('G')
 rows.append(dict(id=b['A'],baseline_mwel=b['AA'],outcome_year=o.get('D',''),outcome_status=o.get('F','')))
assert len(rows)==len({r['id'] for r in rows})==78
assert sum(F(r['baseline_mwel']) for r in rows)==F('601.939681465669714177')
res={name:calc(rows,s,h) for name,s,h in [('statement',False,False),('operation_dates',True,False),('statement_hold_prebaseline',False,True),('operation_dates_hold_prebaseline',True,True)]}
expected=Path(__file__).parent/'expected_aggregate.json'
if expected.is_file():
 assert res==json.loads(expected.read_text())
else:
 print('NOTE: computation from pinned sources; no comparison to a frozen expected file.')
out.write_text(json.dumps(res,indent=2)+'\n');print('Computed aggregates from three pinned original source workbooks; expected-output comparison only if supplied.')
