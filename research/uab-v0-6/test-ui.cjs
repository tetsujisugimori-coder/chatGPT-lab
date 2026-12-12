const {chromium,webkit}=require(process.env.PLAYWRIGHT_PATH||'playwright');
const path=require('node:path'),{pathToFileURL}=require('node:url'),a=require('node:assert/strict');
const url=pathToFileURL(path.join(__dirname,'UAB6-研究室.html')).href;
(async()=>{
 const results=[];
 for(const [name,engine,exe,args] of [['Chromium',chromium,'chromium',['--no-sandbox']],['WPE',webkit,'webkit-2336/pw_run.sh',[]]]){
  const b=await engine.launch({executablePath:name==='Chromium'?process.env.CHROMIUM:process.env.WPE,args});
  for(const width of [375,390,1280]){
   const p=await b.newPage({viewport:{width,height:900}});const errors=[], remote=[];
   p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(!r.url().startsWith('file:'))remote.push(r.url())});
   await p.goto(url);
   const cases=await p.locator('#scenario option').count();a.equal(cases,12);
   for(let i=0;i<cases;i++){await p.selectOption('#scenario',String(i));a.equal(await p.locator('#layers .card').count(),6);a.match(await p.textContent('#outcome'),/合成対照/);}
   await p.selectOption('#scenario','1');a.equal(await p.textContent('#truth'),'PASS');a.equal(await p.textContent('#execution'),'FAIL');a.match(await p.textContent('#layers'),/解釈：FAIL/);
   await p.selectOption('#scenario','2');a.equal(await p.textContent('#truth'),'FAIL');a.equal(await p.textContent('#execution'),'PASS');
   const state=await p.textContent('#layers');await p.click('#theme');a.equal(await p.textContent('#layers'),state);
   a.equal(await p.locator('#forbidden button').count(),8);await p.locator('#forbidden button').nth(7).click();a.equal(await p.locator('#scenario').inputValue(),'11');
   await p.click('#freeze');await p.click('#export');let first=await p.locator('#data').inputValue();a.equal(JSON.parse(first).versions.length,1);
   await p.fill('#objective','別の下書き');a.match(await p.textContent('#versions'),/10 と 15/);
   await p.click('#import');a.match(await p.textContent('#ide-status'),/重複/);a.equal(await p.locator('#versions details').count(),1);
   await p.fill('#data','{');await p.click('#import');a.match(await p.textContent('#ide-status'),/取込み拒否/);
   await p.fill('#data',first.replace('"id":1','"id":2'));await p.click('#import');a.equal(await p.locator('#versions details').count(),2);
   await p.click('#export');a.equal(JSON.parse(await p.locator('#data').inputValue()).versions.length,2);
   a.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   a.deepEqual(errors,[]);a.deepEqual(remote,[]);
   results.push({name,version:b.version(),width,result:'PASS',controlCases:12,themeAndIDE:true});
   await p.close();
  }
  await b.close();
 }
 console.log(JSON.stringify(results,null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
