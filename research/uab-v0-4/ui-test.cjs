const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const pw=require(process.env.PW||'playwright-core');
(async()=>{
let checks=0;
for(const [type,exe] of [[pw.chromium,process.env.CHROMIUM],[pw.webkit,process.env.WPE]]){
 if(!exe)continue;
 const browser=await type.launch({executablePath:exe,headless:true,...(type===pw.chromium?{args:['--no-sandbox']}:{})});
 try{
 for(const width of [375,390,1280]){
 const page=await browser.newPage({viewport:{width,height:850}}), errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 const ck=(x,s)=>{assert.ok(x,s);checks++};
 await page.goto(pathToFileURL(require('node:path').resolve(process.argv[2]||'UAB4-研究室.html')).href);
 ck(await page.locator('#parts details').count()===12,'12 parts');
 ck(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'viewport fit');
 await page.locator('#theme').click();
 ck(await page.locator('body').evaluate(e=>e.classList.contains('arcane')),'theme');
 await page.locator('#omit').selectOption('禁止事項');await page.locator('#ablate').click();
 ck((await page.locator('#variant').innerText()).includes('禁止事項を除去'),'ablation');
 await page.locator('#original').fill('変更前');await page.locator('#save').click();
 ck((await page.locator('#status').innerText()).includes('v2'),'version saved');
 await page.locator('#original').fill('差分');await page.locator('#save').click();
 ck((await page.locator('#status').innerText()).includes('衝突'),'same id cannot overwrite');
 await page.locator('summary').filter({hasText:'封印保管庫'}).click();
 await page.locator('#export').click();
 ck(JSON.parse(await page.locator('#transfer').inputValue()).records.at(-1).original==='変更前','persisted source not overwritten');
 await page.locator('#transfer').fill('{"schema":"uab4-revisions/1","records":[null]}');await page.locator('#import').click();
 ck((await page.locator('#status').innerText()).includes('停止'),'invalid import refused');
 await page.locator('#step').click();
 ck((await page.locator('#alt-result').innerText()).includes('1/6'),'instruction step');
 await page.locator('#run').click();
 ck((await page.locator('#alt-result').innerText()).includes('0x82=11'),'normal Altair');
 await page.locator('#deposit').selectOption('same');await page.locator('#run').click();
 ck((await page.locator('#alt-result').innerText()).includes('0x82=4'),'wrong deposit');
 await page.locator('#deposit').selectOption('next');await page.locator('#address').selectOption('131');await page.locator('#run').click();
 ck((await page.locator('#alt-result').innerText()).includes('0x83=11'),'wrong destination');
 ck(errors.length===0,'page errors');
 console.log(type.name(),browser.version(),width,'13/13');
 await page.close();}
 }finally{await browser.close()}
}
console.log('browser checks',checks);if(!checks)process.exitCode=2;
})().catch(e=>{console.error(e);process.exit(1)});
