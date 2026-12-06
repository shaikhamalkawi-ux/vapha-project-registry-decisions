"""R46 application verification with an independent Fraction oracle.
Requires Python 3, playwright, and Chromium. Does not access the internet.
Run from any directory: python test_application.py [--chromium PATH].
"""
from pathlib import Path
from fractions import Fraction as F
from itertools import product, combinations
from collections import Counter, defaultdict
import argparse, csv, io, json, shutil
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
HTML=(ROOT/'docs/index.html').read_text()
parser=argparse.ArgumentParser();parser.add_argument('--chromium',default=shutil.which('chromium'));parser.add_argument('--screenshots',type=Path);args=parser.parse_args()
checks=Counter()
def check(kind,got,want):
    assert got==want,(kind,got,want)
    checks[kind]+=1

def load(name):
    return list(csv.DictReader((ROOT/'data'/name).open()))
E=load('card_aggregates.csv'); GW=load('aerospace_weights.csv'); GL=load('aerospace_labels.csv'); WKEYS=['count','original_lcc','original_development']
def state(l,u,t): return 'A' if l>=t else 'B' if u<t else 'U'
def side(x,t): return 'A' if x>=t else 'B'
def fr(x): return str(x)
def oracle(p,q,m,t,g,units):
    w=p+q+m;l=p/w;u=(p+m)/w
    def req(kind):
        if kind=='positive': return ('none',F(0)) if l>=t else ('impossible',None) if u<t else ('ge',t*w-p)
        if kind=='negative': return ('none',F(0)) if u<t else ('impossible',None) if l>=t else ('gt',p+m-t*w)
        return ('none',F(0)) if m<=g*w else ('ge',m-g*w)
    out={}
    for k in ('positive','negative','width'):
        rel,val=req(k); count=None
        if rel=='none':count=0
        elif rel!='impossible' and units is not None:
            if all(x==1 for x in units):
                # Integer arithmetic independently handles strict threshold equality.
                n=val.numerator//val.denominator
                count=n+1 if rel=='gt' or F(n)<val else n
                if count>len(units):count=None
            else:
                count=next((j for j in range(len(units)+1) if any(sum(c,F(0))>val if rel=='gt' else sum(c,F(0))>=val for c in combinations(units,j))),None)
        out[k]={'relation':rel,'weight':None if val is None else fr(val),'minimum_records':count}
    return out

def points(l,u):
    return sorted({F(0),F(1),F(1,2),F(1,3),l,u,*[v for x in (l,u) for v in (x-F(1,1000000),x+F(1,1000000)) if 0<=v<=1]})

jobs=[]; expected=[]
for r in E:
    p,q,m=[F(r[k]) for k in ('P','Q','M')];w=p+q+m; l=p/w;u=(p+m)/w
    units=[F(1)]*int(m) if r['metric']=='count' else None
    for t in points(l,u):
        for g in [F(0),F(1,100),F(5,100),F(10,100)]:
            jobs.append(dict(p=fr(p),q=fr(q),m=fr(m),t=fr(t),g=fr(g),units=[fr(x) for x in units] if units is not None else None))
            expected.append((l,u,state(l,u,t),oracle(p,q,m,t,g,units)))
scenarios=sorted({(r['scenario'],r['h']) for r in GL})
for sc,h in scenarios:
    lab={r['unit']:r['state'] for r in GL if (r['scenario'],r['h'])==(sc,h)}
    for key in WKEYS:
        p,q,m=[sum((F(r[key]) for r in GW if lab[r['unit']]==s),F(0)) for s in 'PQU'];w=p+q+m;l=p/w;u=(p+m)/w
        units=[F(r[key]) for r in GW if lab[r['unit']]=='U']
        for t in points(l,u):
            for g in [F(0),F(1,100),F(5,100),F(10,100)]:
                jobs.append(dict(p=fr(p),q=fr(q),m=fr(m),t=fr(t),g=fr(g),units=[fr(x) for x in units]));expected.append((l,u,state(l,u,t),oracle(p,q,m,t,g,units)))
# User-defined aggregates: do not infer record counts from aggregate weights.
for p,q,m in [(F(45),F(35),F(20)),(F(0),F(0),F(1)),(F(1,3),F(1,7),F(11,13)),(F(1),F(0),F(0)),(F(0),F(1),F(0)),(F(4),F(5),F(0))]:
    w=p+q+m;l=p/w;u=(p+m)/w
    for t in points(l,u):
        for g in [F(0),F(1,100),F(5,100),F(10,100)]:
            jobs.append(dict(p=fr(p),q=fr(q),m=fr(m),t=fr(t),g=fr(g),units=None));expected.append((l,u,state(l,u,t),oracle(p,q,m,t,g,None)))

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.chromium,args=['--no-sandbox']);context=browser.new_context(viewport={'width':1280,'height':1000},accept_downloads=True)
    page=context.new_page();errors=[];remote=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r: remote.append(r.url) if r.url.startswith(('http:','https:')) else None);page.set_content(HTML)
    def audit():return page.evaluate('VAPHA.getAudit()')
    # Browser engine vs independent Python exact arithmetic across the entire released input subset.
    for start in range(0,len(jobs),250):
        ans=page.evaluate('''jobs=>jobs.map(j=>{const v=VAPHA, m=v.metric('check',v.parse(j.p),v.parse(j.q),v.parse(j.m),'weight'), t=v.parse(j.t),g=v.parse(j.g),b=v.resolution(m,t,g,j.units===null?null:j.units.map(v.parse));return {l:v.str(m.L),u:v.str(m.U),s:v.state(m.L,m.U,t),b:{positive:b.positive,negative:b.negative,width:b.width}}})''',jobs[start:start+250])
        for got,(l,u,d,b) in zip(ans,expected[start:start+250]):
            check('exact_bounds_and_threshold', (got['l'],got['u'],got['s']), (fr(l),fr(u),d));check('positive_budget',got['b']['positive'],b['positive']);check('negative_budget',got['b']['negative'],b['negative']);check('width_budget',got['b']['width'],b['width'])
    # All qualified scenarios: original exact joint patterns and shared-label contrasts.
    for sc,h in scenarios:
        lab={r['unit']:r['state'] for r in GL if (r['scenario'],r['h'])==(sc,h)};un=[r for r in GW if lab[r['unit']]=='U'];vs=[]
        for x in product([0,1],repeat=len(un)):
            assign=dict(zip((r['unit'] for r in un),x));vs.append([sum((F(r[k]) for r in GW if lab[r['unit']]=='P' or assign.get(r['unit'])==1),F(0))/sum(F(r[k]) for r in GW) for k in WKEYS])
        for t in (F(0),F(1,3),F(1,2),F(3,4),F(1)):
            want=sorted({''.join(side(v,t) for v in row) for row in vs});got=page.evaluate('''([s,h,t])=>{const v=VAPHA,g=v.gao(s,h);return v.patterns(g.vs,g.ms,v.parse(t)).actual}''',[sc,h,fr(t)]);check('joint_patterns',got,want)
    # Worked examples and reset behavior.
    page.click('#preset-opposition'); a=audit();check('ui_default',[m['threshold_decision'] for m in a['metrics']],['B','A']);check('ui_width_count',a['evidence_requirements'][0]['width']['minimum_records'],9);check('ui_no_mw_record_count',a['evidence_requirements'][1]['width']['minimum_records'],None);check('ui_vintages',len(a['vintage_comparison']),3)
    if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(args.screenshots/'electricity.png'),full_page=True)
    page.click('#preset-reversal');a=audit();check('ui_reversal',[a['vintage_comparison'][i]['metrics'][1]['decision'] for i in [0,2]],['B','A']);check('ui_reversal_threshold',a['threshold_fraction'],'14/25')
    page.click('#preset-custom');a=audit();check('ui_custom',[a['metrics'][0]['lower'],a['metrics'][0]['upper'],a['metrics'][0]['known_case'],a['metrics'][0]['threshold_decision']],['9/20','13/20','9/16','U']);check('ui_custom_positive',a['evidence_requirements'][0]['positive']['weight'],'5');check('ui_custom_negative',a['evidence_requirements'][0]['negative']['relation'],'gt');check('ui_custom_width',a['evidence_requirements'][0]['width']['weight'],'15')
    # Real exports from the actual interface, including exact strings.
    for button,typ in [('#export','json'),('#export-csv','csv')]:
        with page.expect_download() as d:page.click(button)
        dl=d.value;raw=Path(dl.path()).read_text()
        if typ=='json':check('json_export',json.loads(raw),a)
        else: check('csv_export',list(csv.DictReader(io.StringIO(raw)))[0]['lower'],'9/20')
    if args.screenshots:page.screenshot(path=str(args.screenshots/'custom.png'),full_page=True)
    # Invalid values must prevent stale exports and recover after reset.
    for field,value in [('#t','101'),('#t','-1'),('#t','1/0'),('#p','bad'),('#q','-3'),('#m','1/0')]:
        page.click('#preset-custom');page.fill(field,value);page.click('#run');check('invalid_input',audit(),None);check('invalid_hides_results',page.locator('#out').is_hidden(),True);check('invalid_disables_exports',page.locator('#export').is_disabled() and page.locator('#export-csv').is_disabled(),True)
    page.click('#preset-custom');page.fill('#t','100/3');page.click('#run');check('exact_fraction_input',audit()['threshold_fraction'],'1/3');page.locator('#tslider').evaluate("el=>{el.value='65';el.dispatchEvent(new Event('input',{bubbles:true}))}");check('slider',audit()['threshold_fraction'],'13/20')
    # For the primary GAO example, exhaust all 3^5 assignments to resolvable units.
    page.click('#preset-gao');a=audit();base=a['metrics'];check('gao_primary_patterns',a['joint']['attainable'],['AAA','BAA','BAB','BBA','BBB']);page.locator('#sim-panel summary').click();lab={r['unit']:r['state'] for r in GL if r['scenario']=='qualified_original' and r['h']=='6'};un=[r for r in GW if lab[r['unit']]=='U'];active=[r['unit'] for r in un if r['cancellation_hold']!='1'];check('cancel_held',page.locator('.sim-control').count(),len(active))
    assignments=[dict(zip(active,x)) for x in product('UPQ',repeat=len(active))]
    for start in range(0,len(assignments),30):
        got=page.evaluate('''cases=>cases.map(a=>{for(const [k,v] of Object.entries(a)){const el=document.querySelector('[data-unit="'+k+'"]');el.value=v;el.dispatchEvent(new Event('change',{bubbles:true}))}return {base:VAPHA.getAudit().metrics,h:VAPHA.getAudit().hypothetical}})''',assignments[start:start+30]);
        for assign,r in zip(assignments[start:start+30],got):
            check('hypothetical_preserves_baseline',r['base'],base);resolved={k:v for k,v in assign.items() if v!='U'};rem=[w for w in un if w['unit'] not in resolved];vs=[]
            for x in product([0,1],repeat=len(rem)):
                possible=dict(zip((z['unit'] for z in rem),x));vs.append([sum((F(z[k]) for z in GW if lab[z['unit']]=='P' or resolved.get(z['unit'])=='P' or possible.get(z['unit'])==1),F(0))/sum(F(z[k]) for z in GW) for k in WKEYS])
            h=r['h'];check('hypothetical_completions',h['formal_completions'],len(vs));check('hypothetical_patterns',h['attainable_patterns'],sorted({''.join(side(v,F(1,2)) for v in row) for row in vs}));check('hypothetical_bounds',[(v['lower'],v['upper'],v['decision']) for v in h['metrics']],[(fr(min(row[i] for row in vs)),fr(max(row[i] for row in vs)),state(min(row[i] for row in vs),max(row[i] for row in vs),F(1,2))) for i in range(3)])
    page.click('#sim-reset');check('hypothetical_reset',audit()['hypothetical']['assumptions'],[])
    if args.screenshots:page.screenshot(path=str(args.screenshots/'aerospace.png'),full_page=True)
    # Responsive layout check and static output visual inspection assets.
    for width in (390,768):
        page.set_viewport_size({'width':width,'height':844})
        for case in ('opposition','gao','custom'):
            page.click('#preset-'+case);check('responsive_no_horizontal_scroll',page.evaluate('document.documentElement.scrollWidth <= innerWidth'),True)
    if args.screenshots:page.set_viewport_size({'width':390,'height':844});page.click('#preset-opposition');page.screenshot(path=str(args.screenshots/'mobile.png'),full_page=True)
    check('javascript_errors',errors,[]);check('remote_requests',remote,[]);browser.close()
report={'status':'PASS','app_version':'0.2','checks':dict(checks),'total_assertions':sum(checks.values()),'oracle_cases':len(jobs),'hypothetical_assignments':len(assignments),'eia_cards':len(E),'gao_scenario_threshold_cells':len(scenarios),'browser':'Chromium / Playwright, local HTML content','scope':'Exact derived-input arithmetic and browser functionality; not live-site testing, human usability, source reacquisition or outcome validation.'}
(ROOT/'APP_QA.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
