"""Actual browser boundary audit, plus independent exact Fraction oracle.
Only deliberately constructed threshold-equality cases; not a human-error estimate.
"""
from pathlib import Path
import argparse, json, csv, collections
from fractions import Fraction as F
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--results',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
old=json.loads((a.baseline/'results/reference_cards.json').read_text());new=json.loads((a.results/'reference_cards.json').read_text());assert len(old)==len(new)==266
changes=[]
for x,y in zip(old,new):
    assert x['id']==y['id']; assert x.keys()==y.keys()
    for k in x:
        if x[k]!=y[k]:
            assert k in {'locator','support','evidence'},k
            changes.append((x['id'],k))
assert len({x['id'] for x in new})==266

def d(l,u,t):return 'AT_OR_ABOVE' if l>=t else 'BELOW' if u<t else 'UNRESOLVED'
with sync_playwright() as pw:
    b=pw.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']); page=b.new_page(viewport={'width':1280,'height':900},accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((a.baseline/'16b_VAPHA_R34_Reference_Audit_Tool.html').read_text(),wait_until='load')
    rows=page.evaluate('''()=>cards.flatMap(c=>['L','U'].map(k=>{let shownL=percent(c.L),shownU=percent(c.U),t=mul(f(percent(c[k]).slice(0,-1)),f('1/100'));return {id:c.id,endpoint:k,L:c.L,U:c.U,shownL,shownU,t:str(t),exact:dec(f(c.L),f(c.U),t),display:dec(mul(f(shownL.slice(0,-1)),f('1/100')),mul(f(shownU.slice(0,-1)),f('1/100')),t)}}))''')
    assert len(rows)==532
    for r in rows:
        assert r['exact']==d(F(r['L']),F(r['U']),F(r['t']))
        assert r['display']==d(F(r['shownL'][:-1])/100,F(r['shownU'][:-1])/100,F(r['t']))
    mismatch=[r for r in rows if r['exact']!=r['display']]
    count=collections.Counter((r['endpoint'],r['exact'],r['display']) for r in mismatch)
    assert len(mismatch)==279 and len({r['id'] for r in mismatch})==193
    page.close();page=b.new_page(viewport={'width':1280,'height':900},accept_downloads=True);page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((a.results/'tool.html').read_text(),wait_until='load')
    # exercise the actual rendered card, both bound buttons, exact display, and decimal input.
    checked=page.evaluate('''rows=>{let n=0,approx=0;for(let row of rows){let c=cards.find(x=>x.id===row.id);if($('family').value!==c.family){$('family').value=c.family;listCards()}$('card').value=c.id;render();$('threshold').value=(row.endpoint==='L'?row.shownL:row.shownU).slice(0,-1);render();if(current.calculation.decision!==row.exact||!$('exact').textContent.includes('t = '+row.t+';'))throw Error('decimal '+row.id);n++;$(row.endpoint==='L'?'useL':'useU').click();if(current.threshold!==str(norm(...f(c[row.endpoint])))||current.calculation.decision!==dec(f(c.L),f(c.U),f(c[row.endpoint])))throw Error('boundary '+row.id);if(!$('exact').textContent.includes('L = '+c.L+'; U = '+c.U))throw Error('exact display');n++;if(cmp(f(c[row.endpoint]),mul(f((100*val(f(c[row.endpoint]))).toFixed(4)),f('1/100')))!==0){if(!percent(c[row.endpoint]).startsWith('≈ '))throw Error('missing approximation');approx++}}return {n,approx}}''',rows)
    assert checked['n']==1064
    page.select_option('#family','Clinical fixed-horizon milestones');page.select_option('#card','CLM_2022-01_455');page.fill('#threshold','80');page.select_option('#purpose','SCENARIO');[page.check('#'+k) for k in page.evaluate('checks')];assert page.locator('#gate').inner_text()=='DECLARED LABELLED SCENARIO ONLY'
    invalid=['101','100/0','1/0','-1','x','1.2.3','']
    for v in invalid:
        page.fill('#threshold',v);assert page.locator('#gate').inner_text()=='HOLD INVALID INPUT';assert page.locator('#save').is_disabled();assert page.locator('#analysis').is_hidden()
    page.fill('#threshold','100/3');assert page.evaluate('current.threshold')=='1/3'
    with page.expect_download() as dl:page.click('#save')
    record=json.loads(Path(dl.value.path()).read_text());assert record['threshold']=='1/3' and record['threshold_percent_input']=='100/3' and record['version']=='R35';assert record['exact_comparison']==page.locator('#exact').inner_text()
    page.screenshot(path=str(a.out/'R35_desktop.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(a.out/'R35_mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errors;b.close()
with (a.out/'boundary_cases.csv').open('w',newline='') as fp:w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary={'cards':len(new),'rounded_endpoint_challenges':len(rows),'display_interpretation_disagreements':len(mismatch),'affected_cards':len({r['id'] for r in mismatch}),'lower_rounding_false_positive_certification':count[('L','UNRESOLVED','AT_OR_ABOVE')],'upper_rounding_lost_negative_certification':count[('U','BELOW','UNRESOLVED')],'actual_browser_R35_boundary_checks':checked['n'],'approximate_endpoints_flagged':checked['approx'],'invalid_input_hold_cases':len(invalid),'exact_fraction_export':'PASS','mobile_overflow':'PASS','engine_errors':errors,'metadata_fields_corrected':len(changes),'arithmetic_card_fields_changed':0,'scope':'Designed boundary stress, not frequency of human errors or evidence of human usability.'}
(a.out/'boundary_audit.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
