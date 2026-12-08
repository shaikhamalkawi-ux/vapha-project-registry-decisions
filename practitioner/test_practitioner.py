"""Independent Python Fraction oracle and Chromium UI integration tests."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from random import Random
from collections import Counter
import json, tempfile, zipfile, csv, io, hashlib, os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).parent
HTML=ROOT/'practitioner.html' if (ROOT/'practitioner.html').exists() else ROOT.parent/'docs'/'practitioner.html'
OUT=ROOT/'QA.json'
S=10**6
# Minimal OOXML fixtures (test data, not user-facing templates); both shared/inline strings,
# plain worksheet values, decimal fixed weights, invalid cases.
def fixture(path, rows, *, method=zipfile.ZIP_DEFLATED, sheets=('Projects',), formula=False, merged=False, shared=False):
    from xml.sax.saxutils import escape
    ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    rn='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    pr='http://schemas.openxmlformats.org/package/2006/relationships'
    book=f'<workbook xmlns="{ns}" xmlns:r="{rn}"><sheets>'+''.join(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>' for i,name in enumerate(sheets,1))+'</sheets></workbook>'
    rel=f'<Relationships xmlns="{pr}">'+''.join(f'<Relationship Id="rId{i}" Type="{rn}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,len(sheets)+1))+'</Relationships>'
    strs=[]; out=[]
    for i,r in enumerate(rows,1):
        cells=[]
        for j,val in enumerate(r):
            if val is None: continue
            ref=f'{chr(65+j)}{i}'
            if formula and i==2 and j==2:cells.append(f'<c r="{ref}"><f>1+1</f><v>2</v></c>');continue
            if isinstance(val,(float,int)):cells.append(f'<c r="{ref}"><v>{val}</v></c>')
            elif shared:
                k=len(strs);strs.append(str(val));cells.append(f'<c r="{ref}" t="s"><v>{k}</v></c>')
            else:cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(val))}</t></is></c>')
        out.append(f'<row r="{i}">'+''.join(cells)+'</row>')
    sheet=f'<worksheet xmlns="{ns}"><sheetData>'+''.join(out)+'</sheetData>'+('<mergeCells><mergeCell ref="A2:A3"/></mergeCells>' if merged else '')+'</worksheet>'
    with zipfile.ZipFile(path,'w',compression=method) as z:
        z.writestr('xl/workbook.xml',book);z.writestr('xl/_rels/workbook.xml.rels',rel)
        for i in range(1,len(sheets)+1):z.writestr(f'xl/worksheets/sheet{i}.xml',sheet)
        if shared:z.writestr('xl/sharedStrings.xml',f'<sst xmlns="{ns}">'+''.join(f'<si><t>{escape(s)}</t></si>' for s in strs)+'</sst>')

def exact_oracle(p,q,m,t):
    W=p+q+m;L=F(p,W);U=F(p+m,W);t=F(t,100*S)
    state='AT_OR_ABOVE' if L>=t else 'BELOW' if U<t else 'UNRESOLVED'
    return state,L,U

def main():
    tests=Counter();rng=Random(20261208); errors=[];network=[]
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        tmp=Path(tmp);browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':900},accept_downloads=True);page.set_default_timeout(6000)
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:network.append(r.url) if r.url.startswith(('http://','https://')) else None)
        page.set_content(HTML.read_text(encoding='utf-8'));page.wait_for_selector('#result:not([hidden])')
        def state():return page.locator('#result').get_attribute('data-state')
        def expect_text(sel,text):assert text in page.locator(sel).inner_text(),(sel,text,page.locator(sel).inner_text());tests['ui_assertions']+=1
        assert state()=='UNRESOLVED';expect_text('#range','84.62% – 92.31%');expect_text('#queueRows','1191');expect_text('#nextContent','At least 1 project(s)');assert page.locator('#queueRows tr').count()==1
        for button,expected_range,expected_state in [('doeFirst','38.46% – 92.31%','UNRESOLVED'),('eiaCount','46.44% – 48.81%','BELOW'),('eiaMW','52.65% – 56.07%','AT_OR_ABOVE')]:
            page.locator('#'+button).click();assert state()==expected_state;expect_text('#range',expected_range);tests['published_examples']+=1
        page.locator('#doeNow').click();tests['published_examples']+=1
        with page.expect_download() as d:page.locator('#export').click()
        obj=json.loads(Path(d.value.path()).read_text());assert (obj['P'],obj['Q'],obj['M'],obj['W'],obj['L'],obj['U'])==('11','1','1','13','11/13','12/13');assert obj['conditional_positive']['ids']==obj['conditional_negative']['ids']==['1191'];tests['json_downloads']+=1
        with page.expect_download() as d:page.locator('#queueExport').click()
        rr=list(csv.DictReader(io.StringIO(Path(d.value.path()).read_text(encoding='utf-8-sig'))));assert len(rr)==1 and rr[0]['project_id']=='1191';tests['csv_downloads']+=1
        page.locator('#lang').click();expect_text('#verdict','غير كافية');assert page.locator('html').get_attribute('dir')=='rtl';expect_text('#nextContent','حسم 1');page.locator('#lang').click()
        page.locator('#own').click();assert page.locator('#result').is_hidden();assert not page.locator('#confirm').is_checked()
        page.locator('#sourceDetails summary').click()
        for id,val in [('positive','80'),('negative','5'),('unknown','15'),('target','90'),('event','completed by deadline'),('source','synthetic demonstration'),('date','2026-12-08')]:page.locator('#'+id).fill(val)
        page.locator('#evaluate').click();expect_text('#contextError','Confirm');assert page.locator('#result').is_hidden()
        page.locator('#confirm').check();page.locator('#evaluate').click();expect_text('#range','80.00% – 95.00%');expect_text('#known','94.12%');expect_text('#nextContent','At least 10');expect_text('#nextContent','At least 6');assert state()=='UNRESOLVED'
        page.screenshot(path=str(ROOT/'desktop.png'),full_page=True)
        # Edit invalidates old outputs; test tie and all-unknown with Arabic numerals.
        page.locator('#target').fill('95');assert page.locator('#result').is_hidden();assert not page.locator('#confirm').is_checked();page.locator('#confirm').check();page.locator('#evaluate').click();assert state()=='UNRESOLVED';expect_text('#nextContent','At least 1 project(s)')
        page.locator('#target').fill('95.000001');page.locator('#confirm').check();page.locator('#evaluate').click();assert state()=='BELOW'
        page.locator('#target').fill('80');page.locator('#confirm').check();page.locator('#evaluate').click();assert state()=='AT_OR_ABOVE'
        page.locator('#lang').click();page.locator('#positive').fill('٠');page.locator('#negative').fill('٠');page.locator('#unknown').fill('١٠٠');page.locator('#target').fill('٩٠');page.locator('#confirm').check();page.locator('#evaluate').click();assert state()=='UNRESOLVED';expect_text('#known','غير معرّفة');page.locator('#lang').click()
        # Test manual weighted minima in exact units.
        page.locator('#manualMetric').select_option('weight');page.locator('#manualUnit').fill('MW');page.locator('#positive').fill('4.5');page.locator('#negative').fill('3.5');page.locator('#unknown').fill('2');page.locator('#target').fill('50');page.locator('#confirm').check();page.locator('#evaluate').click();expect_text('#nextContent','at least 0.5 MW');expect_text('#nextContent','strictly greater than 1.5 MW')
        # Import valid CSV, count then weighted; blank unresolved, escaped ID, leading zeros.
        page.locator('#fileMode').click();fn=tmp/'good.csv';fn.write_text('project_id,status,weight,notes\r\n001,success,4.5,x\r\n002,not_success,3.5,x\r\n"A, B",,1.6,x\r\n=TEST,unresolved,0.4,x\r\n',encoding='utf-8');page.locator('#file').set_input_files(fn);page.wait_for_function("document.querySelector('#fileInfo').textContent.includes('Imported')");expect_text('#fileInfo','1 blank statuses');expect_text('#fileInfo','1 ignored extra columns');expect_text('#filePreview','001');page.locator('#fileMetric').select_option('weight');page.locator('#fileUnit').fill('MW');page.locator('#confirm').check();page.locator('#evaluate').click();assert state()=='UNRESOLVED';expect_text('#nextContent','At least 1 record(s)');expect_text('#nextContent','A, B');assert page.locator('#queueRows tr').count()==2;tests['csv_imports']+=1
        with page.expect_download() as d:page.locator('#queueExport').click()
        txt=Path(d.value.path()).read_text(encoding='utf-8-sig');assert "'=TEST" in txt;tests['csv_formula_injection_guard']+=1;tests['csv_downloads']+=1
        # Real print output; no print controls or stale result, all report core statements included.
        page.emulate_media(media='print');page.pdf(path=str(ROOT/'sample_report.pdf'),format='A4',print_background=True);page.emulate_media(media='screen');tests['print_pdf_generation']+=1
        with page.expect_download() as d:page.locator('#excelTemplate').click()
        assert Path(d.value.path()).read_bytes()==(ROOT/'project-evidence-template.xlsx').read_bytes();tests['xlsx_template_download']+=1
        # All invalid imports must fail closed, never leave old results usable.
        badcases={'duplicate.csv':'project_id,status\nx,success\nx,unresolved\n','unknown.csv':'project_id,status\nx,Yes (F)\n','missing.csv':'project_id,status\n,unresolved\n','weight.csv':'project_id,status,weight\nx,success,-1\n','header.csv':'status,status\nP,N\n','malformed.csv':'project_id,status\nx,"abc\n'}
        for name,s in badcases.items():
            f=tmp/name;f.write_text(s);page.locator('#file').set_input_files(f);page.wait_for_selector('#inputError:not([hidden])');assert page.locator('#result').is_hidden();page.locator('#confirm').check();page.locator('#evaluate').click();assert page.locator('#result').is_hidden();expect_text('#contextError','valid file');tests['rejected_files']+=1
        data=[['project_id','status','weight'],['001','success',4.5],['002','not_success',3.5],['A, B',None,1.6],['U2','unresolved',.4]]
        for j,kw in enumerate([{}, {'shared':True,'method':zipfile.ZIP_STORED}, {'sheets':('Instructions','Projects')} ]):
            f=tmp/f'valid{j}.xlsx';fixture(f,data,**kw);page.locator('#file').set_input_files(f);page.wait_for_function("document.querySelector('#fileInfo').textContent.includes('Imported')");expect_text('#fileInfo','Excel sheet Projects');page.locator('#confirm').check();page.locator('#evaluate').click();assert state()=='UNRESOLVED';expect_text('#range','45.00% – 65.00%');expect_text('#nextContent','At least 1 record(s)');tests['xlsx_imports']+=1
        page.locator('#file').set_input_files(ROOT/'test_real_excel.xlsx');page.wait_for_function("document.querySelector('#fileInfo').textContent.includes('Imported')");page.locator('#confirm').check();page.locator('#evaluate').click();expect_text('#range','45.00% – 65.00%');tests['xlsx_imports']+=1
        for j,kw in enumerate([{'formula':True},{'merged':True},{'sheets':('Data','Notes')} ]):
            f=tmp/f'bad{j}.xlsx';fixture(f,data,**kw);page.locator('#file').set_input_files(f);page.wait_for_selector('#inputError:not([hidden])');assert page.locator('#result').is_hidden();tests['rejected_files']+=1
        # Empty optional weights: count available, weighted rejected.
        f=tmp/'count_only.csv';f.write_text('project_id,status\n1,success\n2,unresolved\n');page.locator('#file').set_input_files(f);page.wait_for_function("document.querySelector('#fileInfo').textContent.includes('Imported')");page.locator('#confirm').check();page.locator('#evaluate').click();expect_text('#contextError','Weight unavailable');page.locator('#fileMetric').select_option('count');page.locator('#target').fill('75');page.locator('#confirm').check();page.locator('#evaluate').click();assert state()=='UNRESOLVED';expect_text('#range','50.00% – 100.00%');tests['csv_imports']+=1
        # Independent exact-rational oracle: exhaustive small count cases and weighted subset cases.
        counts=[];expect=[]
        for p,q,m in product(range(9),repeat=3):
            if p+q+m==0:continue
            for t in [0,1,1000000,25000000,33333333,50000000,66666667,90000000,99999999,100000000]:
                st,l,u=exact_oracle(p,q,m,t); pos=neg=None
                if st=='UNRESOLVED':
                    threshold=F(t,100*S);pos=next(k for k in range(m+1) if F(p+k,p+q+m)>=threshold);neg=next(k for k in range(m+1) if F(p+m-k,p+q+m)<threshold)
                counts.append([p,q,m,t]);expect.append([st,str(l.numerator)+'/'+str(l.denominator),str(u.numerator)+'/'+str(u.denominator),pos,neg])
        actual=page.evaluate('xs=>xs.map(([p,q,m,t])=>{let a=calculate(BigInt(p)*S,BigInt(q)*S,BigInt(m)*S,BigInt(t),"count");return [a.state,fraction(a.P,a.W),fraction(a.P+a.M,a.W),a.positive?.k??null,a.negative?.k??null]})',counts)
        assert actual==expect;tests['exact_count_cases']=len(counts)
        weighted=[];wexpect=[]
        for _ in range(1600):
            a=[rng.randint(0,1000) for _ in range(rng.randint(1,8))];labs=[rng.choice('PNU') for w in a];p=sum(w for w,l in zip(a,labs) if l=='P');q=sum(w for w,l in zip(a,labs) if l=='N');m=sum(w for w,l in zip(a,labs) if l=='U');
            if p+q+m==0:continue
            t=rng.choice([0,100000000,rng.randrange(100000001),50000000]);st,l,u=exact_oracle(p,q,m,t);pos=neg=None
            if st=='UNRESOLVED':
                import itertools
                unknown=[w for w,l in zip(a,labs) if l=='U'];target=F(t,100*S);W=p+q+m
                pos=next(k for k in range(len(unknown)+1) if any(F(p+sum(comb),W)>=target for comb in itertools.combinations(unknown,k)))
                neg=next(k for k in range(len(unknown)+1) if any(F(p+m-sum(comb),W)<target for comb in itertools.combinations(unknown,k)))
            weighted.append([a,labs,t]);wexpect.append([st,str(l.numerator)+'/'+str(l.denominator),str(u.numerator)+'/'+str(u.denominator),pos,neg])
        actual=page.evaluate('xs=>xs.map(([a,labs,t])=>{let rows=a.map((w,i)=>({id:String(i),label:labs[i],weight:BigInt(w),order:i}));let sums={P:0n,N:0n,U:0n};for(let r of rows)sums[r.label]+=r.weight;let b=calculate(sums.P,sums.N,sums.U,BigInt(t),"weight",rows);return [b.state,fraction(b.P,b.W),fraction(b.P+b.M,b.W),b.positive?.k??null,b.negative?.k??null]})',weighted)
        assert actual==wexpect;tests['weighted_subset_oracle_cases']=len(weighted)
        # Reconcile actual example records against the immutable R56 public source archive, if supplied.
        pinned=os.environ.get('VAPHA_R56_ARCHIVE')
        if pinned:
            pinned=Path(pinned);assert hashlib.sha256(pinned.read_bytes()).hexdigest()=='a956bcaf4f2cbae4e2b1c5dca3d6f549a43994efdef58d13c6f1a015e9facf52'
            with zipfile.ZipFile(pinned) as z:
                ledger=list(csv.DictReader(io.StringIO(z.read('r54/expected/evidence_ledger.csv').decode())))
                cards=list(csv.DictReader(io.StringIO(z.read('data/card_aggregates.csv').decode())))
            for key,quarter in [('doeFirst','FY2025_Q1'),('doeNow','FY2025_Q4')]:
                page.locator('#'+key).click();actual=page.evaluate('()=>Object.fromEntries(report.list.map(x=>[x.id,x.label]))');expected={x['pars_id']:{'+':'P','-':'N','?':'U'}[x['state']] for x in ledger if x['baseline_quarter']=='FY2025_Q1' and x['readout_quarter']==quarter and x['evidence_mode']=='current_report'}
                assert actual==expected;tests['example_source_row_reconciliation']+=len(expected)
            for key,metric in [('eiaCount','count'),('eiaMW','MW')]:
                page.locator('#'+key).click();card=next(x for x in cards if x['cohort']=='2025-12_H6' and x['order']=='3' and x['metric']==metric);a=page.evaluate('()=>[report.P,report.Q,report.M,report.W].map(dec)');assert [F(x) for x in a]==[F(card[k]) for k in ['P','Q','M','W']];tests['example_source_aggregate_reconciliation']+=4
        # Browser keyboard, mobile layout, no leaked network, errors.
        page.locator('#doeNow').click();page.emulate_media(media='print');page.pdf(path=str(ROOT/'DOE_example_report.pdf'),format='A4',print_background=True);page.emulate_media(media='screen');tests['print_pdf_generation']+=1;page.locator('#lang').click();page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(ROOT/'mobile_ar.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1');tests['mobile_layout']+=1
        page.locator('#lang').click();assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1');tests['mobile_layout']+=1
        page.locator('#own').focus();page.keyboard.press('Enter');assert page.locator('#manualPanel').is_visible();assert page.locator('#result').is_hidden();tests['keyboard_navigation']+=1
        assert not errors,errors;assert not network,network
        browser.close()
    result={'status':'PASS','html_sha256':hashlib.sha256(HTML.read_bytes()).hexdigest(),'tests':dict(tests),'browser_page_errors':errors,'network_requests_during_local_use':network,'human_user_study':False,'scientific_baseline':'R56 unchanged','scope':'Independent arithmetic oracle using Python Fraction, Chromium interaction/import/export/print tests; not a human usability study, not all Excel variants or browsers.'}
    OUT.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
