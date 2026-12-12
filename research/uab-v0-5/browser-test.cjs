const assert=require("node:assert/strict"), {pathToFileURL}=require("node:url"), {resolve}=require("node:path");
const pw=require(process.env.PLAYWRIGHT_PATH||"playwright");
const file=process.argv[2]||"UAB5-研究室.html";
(async()=>{
 const res=[];
 for(const name of ["chromium","webkit"]) for(const width of [375,390,1280]){
  if(process.env.ENGINE && name!==process.env.ENGINE)continue;
  const executablePath=name==="chromium"?process.env.CHROMIUM:process.env.WEBKIT;
  const browser=await pw[name].launch({headless:true,...(executablePath?{executablePath}:{}),...(name==="chromium"?{args:["--no-sandbox"]}:{})});
  try{
   const page=await browser.newPage({viewport:{width,height:800}});const bad=[];page.on("pageerror",e=>bad.push(String(e)));
   const t=async(label,f)=>{await f();res.push({name,width,label,result:"PASS"});};
   await page.goto(pathToFileURL(resolve(file)).href);
   const fill=(id,v)=>page.locator("#"+id).fill(v), click=id=>page.locator("#"+id).click(), val=id=>page.locator("#"+id).inputValue(), txt=id=>page.locator("#"+id).textContent(), select=(id,v)=>page.locator("#"+id).selectOption(v);
   await t("viewport",async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)));
   await t("assembly",async()=>{await page.getByLabel("役割の内容").fill("合成役");await page.getByLabel("目的の内容").fill("加算");await select("omit","役割");assert(!((await txt("ablate")).includes("合成役")));assert((await txt("ablate")).includes("加算"));await click("useAssembly");assert((await val("raw")).includes("合成役"))});
   await t("version save",async()=>{await fill("rid","v1");await fill("reason","初版");await click("save");assert.equal(await val("applied"),"v1")});
   await t("single-element diff",async()=>{await select("parent","v1");await fill("raw","単独草稿");await click("showDiff");assert((await txt("difference")).includes("単独草稿"))});
   await t("trial",async()=>{await fill("tid","trial1");await fill("condition","現代語・合成");await fill("round","1");await select("mode","合成試験");await select("score","0");await fill("response","回答原文");await click("add");assert((await txt("records")).includes("回答原文"));assert((await txt("metrics")).includes("合格 0"))});
   await t("theme preserves export bytes",async()=>{await page.locator("#archive details > summary").filter({hasText:"JSONを持ち出す"}).click();await click("showJson");const before=await val("exchange");await click("theme");await click("showJson");assert.equal(await val("exchange"),before);assert.equal(await page.locator("#theme").getAttribute("aria-pressed"),"true");await click("theme")});
   await t("staging",async()=>{await click("showJson");const before=await val("exchange");await fill("exchange","{bad");await click("importJson");assert((await txt("status")).includes("停止"));await click("showJson");assert.equal(await val("exchange"),before);await click("importJson");assert((await txt("status")).includes("取込・照合完了"))});
   await t("search + CSV and Markdown",async()=>{await fill("search","ないはず");assert((await txt("records")).includes("該当記録なし"));await click("showCsv");assert((await val("exchange")).includes("trial1"));await click("showMd");assert((await val("exchange")).includes("採点要約"))});
   await t("no page errors",async()=>assert.deepEqual(bad,[]));
  }finally{await browser.close()}
 }
 console.log(JSON.stringify(res));
})().catch(e=>{console.error(e);process.exitCode=1});
