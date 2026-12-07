/* Dependency-free functional checks of the actual embedded application script.
 * This uses a minimal DOM adapter; it is not a browser or visual layout test.
 */
const fs=require('fs');
const vm=require('vm');
const assert=require('assert/strict');
const htmlPath=process.argv[2]||require('path').join(__dirname,'../docs/doe-workflow.html');
const html=fs.readFileSync(htmlPath,'utf8');
const matches=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)];
assert.equal(matches.length,2);
const embedded=matches.find(m=>m[1].includes('embedded-evidence'))[2];
const application=matches.find(m=>!m[1].includes('embedded-evidence'))[2];
const elements=new Map(),downloads=[],blobs=new Map();
let printCalls=0;
class Element{
 constructor(id=''){this.id=id;this.textContent='';this.value='';this.hidden=false;this.className='';this.style={};this.events={};this.attrs={};this._html='';}
 set innerHTML(x){this._html=x;if(['report-quarter','baseline-quarter','readout-quarter'].includes(this.id)){this.optionValues=[...x.matchAll(/<option value="([^"]+)"/g)].map(m=>m[1]);this.value=this.optionValues[0]||'';}}
 get innerHTML(){return this._html;}
 setAttribute(k,v){this.attrs[k]=v;}
 addEventListener(k,f){this.events[k]=f;}
 remove(){}
 click(){if(this.href)downloads.push({name:this.download,blob:blobs.get(this.href)});if(this.events.click)this.events.click();}
 fire(k){if(this.events[k])this.events[k]();}
}
for(const match of html.matchAll(/\bid="([^"]+)"/g))elements.set(match[1],new Element(match[1]));
elements.get('embedded-evidence').textContent=embedded;
const radios=['current_report','last_observed_archive'].map(value=>{const e=new Element();e.value=value;e.checked=value==='current_report';return e;});
const document={
 getElementById(id){assert(elements.has(id),'Unknown DOM id '+id);return elements.get(id);},
 querySelector(selector){assert.equal(selector,'input[name="evidence-mode"]:checked');return radios.find(x=>x.checked);},
 querySelectorAll(selector){assert.equal(selector,'input[name="evidence-mode"]');return radios;},
 createElement(){return new Element();},body:{appendChild(){}}
};
const context=vm.createContext({document,window:{print(){printCalls++;}},Blob,URL:{createObjectURL(blob){const url='blob:'+blobs.size;blobs.set(url,blob);return url;},revokeObjectURL(){}},setTimeout(){},console});
vm.runInContext(application,context,{filename:htmlPath});
const D=JSON.parse(embedded);
const el=id=>elements.get(id);
function mode(name){radios.forEach(x=>x.checked=x.value===name);radios.find(x=>x.checked).fire('change');}
function select(id,value){assert(el(id).optionValues.includes(value),id+' option '+value);el(id).value=value;el(id).fire('change');}
function side(s){return {AT_OR_ABOVE:'At or above 90%',BELOW:'Below 90%',UNRESOLVED:'Unresolved at 90%'}[s];}
let rollingStates=0,fixedStates=0,ledgerRows=0;
for(const r of D.rolling){
 select('report-quarter',r.quarter);
 assert.equal(el('official-pct').textContent,r.official_display_percent+'%');
 assert.equal(el('official-side').textContent,side(r.official_side));
 assert.equal(el('evidence-side').textContent,side(r.side));
 assert(el('evidence-fraction').textContent.includes(r.lower_exact+' to '+r.upper_exact));
 assert.equal(el('cost-warning').hidden,r.quarter!=='FY2025_Q4');
 const width=['positive','unknown','negative'].reduce((n,k)=>n+parseFloat(el('bar-'+k).style.width),0);
 assert(Math.abs(width-100)<1e-9);
 rollingStates++;
}
for(const r of D.fixed){
 select('baseline-quarter',r.baseline_quarter);select('readout-quarter',r.readout_quarter);mode(r.evidence_mode);
 assert.equal(el('fixed-side').textContent,side(r.side));
 assert(el('fixed-exact').textContent.includes(r.lower_exact+' to '+r.upper_exact));
 const expected=D.ledger.filter(x=>x.baseline_quarter===r.baseline_quarter&&x.readout_quarter===r.readout_quarter&&x.evidence_mode===r.evidence_mode);
 assert.equal((el('roster-body').innerHTML.match(/<tr /g)||[]).length,Number(r.n));
 assert.equal((el('roster-body').innerHTML.match(/OLDER · retained statement/g)||[]).length,Number(r.retained_older_statement_count));
 assert.equal((el('roster-body').innerHTML.match(/No — ID absent/g)||[]).length,Number(r.absent_in_current_report));
 for(const x of expected){
  const row=el('roster-body').innerHTML.match(new RegExp(`<tr[^>]*data-pars-id="${x.pars_id}"[\\s\\S]*?<\\/tr>`))[0];
  if(x.admitted_source_quarter)assert(row.includes(x.admitted_source_quarter.replace('_',' ')));
  else assert(row.includes('None admitted'));
  assert(row.includes({'+':'Positive','-':'Negative','?':'Unresolved'}[x.state]));
  if(x.source_label)assert(row.includes(x.source_label));
 }
 fixedStates++;ledgerRows+=expected.length;
}
// The key archive change must retain eight explicitly dated old statements.
select('baseline-quarter','FY2024_Q4');select('readout-quarter','FY2025_Q2');mode('last_observed_archive');
assert.equal(el('fixed-range').textContent,'100%');
assert.equal((el('roster-body').innerHTML.match(/OLDER · retained statement/g)||[]).length,8);
mode('current_report');assert.equal(el('fixed-side').textContent,'Unresolved at 90%');
assert.equal((el('followup-body').innerHTML.match(/<tr>/g)||[]).length,2);
assert.equal((el('followup-body').innerHTML.match(/First unqualified: FY2025 Q2/g)||[]).length,2);
assert.equal((el('source-list').innerHTML.match(/<li>/g)||[]).length,5);
// Exercise real download and print handlers. A browser rendering check is separate.
el('download-csv').click();el('download-json').click();el('print-view').click();
assert.equal(downloads.length,2);assert.equal(printCalls,1);
assert(downloads[0].name.endsWith('current_report.csv'));
assert.equal(downloads[1].name,'R54_DOE_embedded_evidence.json');
Promise.all(downloads.map(x=>x.blob.text())).then(([csv,json])=>{
 assert.equal(csv.split('\r\n').length,19); // header + 17 records + trailing newline
 assert(csv.includes('"No statement')===false); // exports retain native empty labels
 assert.deepEqual(JSON.parse(json),D);
 assert(!/(?:fetch\s*\(|XMLHttpRequest|WebSocket|https?:\/\/[^'"\s]+\.js)/.test(application));
 const externalLoadElements=[...html.matchAll(/<(?:script|link|img|iframe|video|audio)\b[^>]*(?:src|href)=["']https?:/g)];
 assert.equal(externalLoadElements.length,0);
 console.log(JSON.stringify({status:'PASS_STATIC_FUNCTIONAL_DOM',browser_validation:false,rolling_views:rollingStates,fixed_cohort_views:fixedStates,rendered_ledger_rows:ledgerRows,download_handlers:2,print_handler:true,source_links:5,automatic_network_load_elements:0},null,2));
}).catch(e=>{console.error(e);process.exitCode=1;});
