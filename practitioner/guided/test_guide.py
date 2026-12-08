"""Independent exact-rational and real-browser checks for R56-UX2."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product, combinations
import json, csv, io, hashlib, tempfile, os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).parent
HTML=ROOT/'start.html' if (ROOT/'start.html').exists() else ROOT.parent.parent/'docs'/'start.html'
UX1=Path(os.environ.get('VAPHA_UX1_HTML',str(ROOT/'practitioner.html' if (ROOT/'practitioner.html').exists() else ROOT.parent.parent/'docs'/'practitioner.html')))
DATA=json.loads((ROOT/'scenario_data.json').read_text())
engine=(ROOT/'engine_reference.js').read_text()
assert hashlib.sha256(UX1.read_bytes()).hexdigest()=='732bd72f0c2414285580db826f7e31d56ea543debcf00303ed1e2053d9c69577'
assert engine in UX1.read_text() and engine in HTML.read_text()

def oracle(rows,t,m,assignment=None):
    a=assignment or {}; totals={x:F(0) for x in 'PNU'}; u=[]
    for x in rows:
        l=a.get(x['id'],x['label']); w=F(x['weight']) if m=='weight' else F(1); totals[l]+=w
        if l=='U':u.append((x['id'],w))
    P,Q,M=[totals[x] for x in 'PNU'];W=P+Q+M;L=P/W;U=(P+M)/W
    side='AT_OR_ABOVE' if L>=t else 'BELOW' if U<t else 'UNRESOLVED'
    k1=k2=None
    if side=='UNRESOLVED':
        k1=next(k for k in range(len(u)+1) if any((P+sum(w for _,w in c))/W>=t for c in combinations(u,k)))
        k2=next(k for k in range(len(u)+1) if any((P+M-sum(w for _,w in c))/W<t for c in combinations(u,k)))
    return P,Q,M,W,L,U,side,k1,k2

def check(js,expected):
    assert tuple(F(js[k]) for k in ['P','Q','M','W','L','U'])==expected[:6],(js,expected)
    assert (js['state'],js['positive'],js['negative'])==expected[6:],(js,expected)

def main():
    qa={'scenario_variants':0,'exact_hypothetical_assignments':0,'ui_scenario_checks':0,'csv_downloads_and_roundtrip':0,'xlsx_roundtrip':0,'audit_downloads':0,'responsive_checks':0,'print_pdf_outputs':0,'errors':[],'automatic_http_requests':[],'human_usability_study':False,'scientific_baseline':'R56 unchanged','engine_byte_exact':True}
    with sync_playwright() as p,tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1366,'height':900},accept_downloads=True)
        page.on('pageerror',lambda e:qa['errors'].append(str(e)));page.on('request',lambda r:qa['automatic_http_requests'].append(r.url) if r.url.startswith(('http://','https://')) else None)
        page.set_content(HTML.read_text());page.wait_for_selector('#verdict[data-state]')
        def select(k,q=None,m='count'):
            page.locator(f'[data-case="{k}"]').click()
            if k=='doe':page.locator('#q1' if q=='FY2025_Q1' else '#q4').click()
            if k in ['weighted','eia']:page.locator('#metricWeight' if m=='weight' else '#metricCount').click()
        def v():return page.evaluate('()=>summarize(model())')
        def sim():return page.evaluate('()=>summarize(model(true))')
        def validate_variant(k,rows,t,q=None,m='count'):
            select(k,q,m);check(v(),oracle(rows,t,m));qa['scenario_variants']+=1
            unknown=[r['id'] for r in rows if r['label']=='U'];allcases=list(product('PNU',repeat=len(unknown)))
            results=page.evaluate('args=>args.map(a=>{hyp=Object.fromEntries(a);return summarize(model(true))})',[[[id,label] for id,label in zip(unknown,labs)] for labs in allcases]);
            for actual,labs in zip(results,allcases):check(actual,oracle(rows,t,m,dict(zip(unknown,labs))))
            qa['exact_hypothetical_assignments']+=len(allcases);page.locator('#reset').click();check(v(),oracle(rows,t,m));check(sim(),oracle(rows,t,m))
            assert page.locator('#rows tr').count()==len(rows)
        validate_variant('doe',DATA['doe']['FY2025_Q1'],F(9,10),'FY2025_Q1');validate_variant('doe',DATA['doe']['FY2025_Q4'],F(9,10),'FY2025_Q4');validate_variant('simple',DATA['simple'],F(4,5));validate_variant('weighted',DATA['weighted'],F(7,10),m='count');validate_variant('weighted',DATA['weighted'],F(7,10),m='weight')
        # EIA source-conditioned aggregates: exact values (no invented records).
        for m in ['count','weight']:
            select('eia',m=m);x=DATA['eia']['count' if m=='count' else 'MW'];r=v();P,Q,M,W=[F(x[k]) for k in ['P','Q','M','W']];check(r,(P,Q,M,W,P/W,(P+M)/W,'BELOW' if m=='count' else 'AT_OR_ABOVE',None,None));assert page.locator('#simulation').is_hidden() and page.locator('#downloadCsv').is_hidden();qa['scenario_variants']+=1
        # Real user interactions: hypothetical evidence changes never mutate the observed baseline/export.
        select('doe','FY2025_Q4');baseline=v();assert page.locator('#range').inner_text()=='84.62% – 92.31%';page.locator('#sim-1191').select_option('P');assert sim()['state']=='AT_OR_ABOVE' and sim()['L']=='12/13';assert v()==baseline;page.locator('#sim-1191').select_option('N');assert sim()['state']=='BELOW' and sim()['L']=='11/13';assert v()==baseline;qa['ui_scenario_checks']+=2
        with page.expect_download() as d:page.locator('#audit').click()
        audit=json.loads(Path(d.value.path()).read_text());assert audit['result']==baseline and not audit['hypothetical'] and audit['rows'][0]['label']=='U';qa['audit_downloads']+=1
        select('simple');page.locator('#sim-P09').select_option('N');assert sim()['state']=='UNRESOLVED' and sim()['U']=='4/5';page.locator('#sim-P10').select_option('N');assert sim()['state']=='BELOW';page.locator('#reset').click();page.locator('#sim-P09').select_option('P');assert sim()['state']=='AT_OR_ABOVE' and sim()['L']=='4/5';qa['ui_scenario_checks']+=3
        select('weighted',m='weight');page.locator('#sim-G5').select_option('P');assert sim()['state']=='UNRESOLVED';page.locator('#reset').click();page.locator('#sim-G4').select_option('P');assert sim()['state']=='AT_OR_ABOVE' and sim()['L']=='3/4';page.locator('#sim-G4').select_option('N');assert sim()['state']=='BELOW' and sim()['U']=='11/20';qa['ui_scenario_checks']+=3
        # Roundtrip downloaded records through the unchanged practitioner calculator.
        calc=b.new_page(viewport={'width':1280,'height':900},accept_downloads=True);calc.on('pageerror',lambda e:qa['errors'].append(str(e)));calc.on('request',lambda r:qa['automatic_http_requests'].append(r.url) if r.url.startswith(('http://','https://')) else None);calc.set_content(UX1.read_text());calc.wait_for_selector('#result:not([hidden])')
        def load_file(path,metric,target):
            calc.locator('#own').click();calc.locator('#fileMode').click();calc.locator('#file').set_input_files(path);calc.wait_for_function("document.querySelector('#fileInfo').textContent.includes('Imported')");calc.locator('#fileMetric').select_option(metric)
            if metric=='weight':calc.locator('#fileUnit').fill('MW')
            calc.locator('#target').fill(str(target));calc.locator('#event').fill('Worked scenario only');calc.locator('#confirm').check();calc.locator('#evaluate').click();assert not calc.locator('#result').is_hidden();return calc.evaluate('()=>({P:dec(report.P),Q:dec(report.Q),M:dec(report.M),W:dec(report.W),L:fraction(report.P,report.W),U:fraction(report.P+report.M,report.W),state:report.state,positive:report.positive?.k??null,negative:report.negative?.k??null})')
        for k,q,m,n,t,rows in [('doe','FY2025_Q1','count','DOE_FY2025_Q1_roster_Q1',90,DATA['doe']['FY2025_Q1']),('doe','FY2025_Q4','count','DOE_FY2025_Q1_roster_Q4',90,DATA['doe']['FY2025_Q4']),('simple',None,'count','training_10_projects',80,DATA['simple']),('weighted',None,'weight','training_weighted_5_projects',70,DATA['weighted'])]:
            select(k,q,m)
            with page.expect_download() as d:page.locator('#downloadCsv').click()
            path=tmp/(n+'.csv');d.value.save_as(path);assert path.read_bytes()==(ROOT/(n+'.csv')).read_bytes();check(load_file(path,m,t),oracle(rows,F(t,100),m));qa['csv_downloads_and_roundtrip']+=1
        select('doe','FY2025_Q4')
        with page.expect_download() as d:page.locator('#xlsxLink').click()
        f=tmp/'DOE_Q4_example.xlsx';d.value.save_as(f);assert f.read_bytes()==(ROOT/'DOE_Q4_example.xlsx').read_bytes();check(load_file(f,'count',90),oracle(DATA['doe']['FY2025_Q4'],F(9,10),'count'));qa['xlsx_roundtrip']+=1
        # Both languages, phone/desktop and real printed guide. Simulated changes never enter print.
        for lang in ['ar','en']:
            if page.locator('html').get_attribute('lang')!=lang:page.locator('#lang').click()
            for width in [390,1366]:
                page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1');qa['responsive_checks']+=1
                if lang=='ar' and width==390:page.screenshot(path=str(ROOT/'mobile_ar.png'),full_page=True)
            page.screenshot(path=str(ROOT/f'desktop_{lang}.png'),full_page=True)
            page.emulate_media(media='print');page.pdf(path=str(ROOT/f'DOE_worked_example_{lang}.pdf'),format='A4',print_background=True,margin={'top':'13mm','bottom':'13mm','left':'13mm','right':'13mm'});page.emulate_media(media='screen');qa['print_pdf_outputs']+=1
        assert not qa['errors'],qa['errors'];assert not qa['automatic_http_requests'],qa['automatic_http_requests'];b.close()
    qa.update(status='PASS',html_sha256=hashlib.sha256(HTML.read_bytes()).hexdigest(),scope='Actual Chromium guided interactions, independent Fraction/subset checks, exact file downloads and roundtrip through original calculator; not human usability or cross-browser certification.')
    (ROOT/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
if __name__=='__main__':main()
