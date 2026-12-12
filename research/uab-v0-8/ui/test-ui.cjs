const fs=require('node:fs'),vm=require('node:vm'),a=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/UAB8-研究室.html','utf8');
const ids=new Map(); let count=0;
class E{constructor(tag){this.tagName=tag;this.children=[];this.value='';this.attributes={};this.textContent='';}
get firstChild(){return this.children[0]} append(...x){this.children.push(...x)} replaceChildren(...x){this.children=x;this.textContent=''} setAttribute(k,v){this.attributes[k]=v} click(){this.onclick?.()}}
const document={getElementById(id){if(!ids.has(id))ids.set(id,new E(id));return ids.get(id)},createElement:t=>new E(t)};
const $=document.getElementById;
$('scenario').value='-1';
$('embedded-bench').textContent=html.match(/id="embedded-bench">([^<]*)<\/script>/)[1];
const ctx=vm.createContext({document,URL,Blob,setTimeout:(f)=>f()});new vm.Script(html.split('<script>').at(-1).split('</script>')[0]).runInContext(ctx);
function verify(ok,detail){a.ok(ok,detail);count++;console.log('PASS',detail)}
function next(){ $('next').click() }
for(let i=0;i<9;i++){
 $('scenario').value=''+i;$('scenario').onchange();
 verify($('scores').hidden&&$('step').children.length===2,'#'+i+' blind answer only');next();
 next();verify($('flow').children[1].attributes['aria-current']==='step','provisional gate');
 $('judgment').value='PASS';$('judgment').onchange();next();
 for(let j=2;j<8;j++)next();
 $('judgment').value='UNKNOWN';$('judgment').onchange();next();
 verify(!$('scores').hidden&&$('scores').children[1].children.length===7,'7 separate axes');
 verify($('step').children[1].textContent.includes('PASS')&&$('step').children[1].textContent.includes('UNKNOWN'),'personal decision drift');}
$('record').click();verify($('record-status').textContent.includes('両方'),'reject missing reply');
$('prompt-txt').value='業務文';$('answer-txt').value='11';$('series').value='指示形式';
$('record').click();verify($('record-list').children.length===1,'pair captured');
$('prompt-txt').value='第2版';$('env').value='別環境';$('record').click();verify($('record-diff').textContent.includes('単一要因'),'mixed condition warning');verify(ctx.textDelta('前あ後','前い後').includes('− あ\n＋ い'),'same-length text diff');
$('clear-records').click();verify($('record-list').children.length===0&&$('record-diff').hidden,'clear in-memory only');
verify($('bench-list').children.length===13,'13 source-attributed embedded metric rows');
$('bench-filter').value='SWE-bench';$('bench-filter').onchange();verify($('bench-list').children.length===10,'limit filter to matching benchmark');
verify(ctx.benchRead([]).length===0,'valid empty benchmark');
a.throws(()=>ctx.benchRead([{}]),/不正/);count++;
verify(!/\bfetch\s*\(|<script[^>]+src=/.test(html),'no network runtime');
console.log(count+'/'+count+' Node VM DOM-stub logic; not a real browser/device trial.');
