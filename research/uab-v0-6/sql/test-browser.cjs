"use strict";
const assert=require("node:assert/strict"),{spawn}=require("node:child_process"),fs=require("node:fs");
const pw=require(process.env.PW||"playwright");
const engines=[
 ["chromium",process.env.CHROMIUM],
 ["webkit",process.env.WPE],
];
(async()=>{
 const server=spawn(process.env.PYTHON||"python",["lab.py","--port","0"],{cwd:__dirname,env:{...process.env,PYTHONDONTWRITEBYTECODE:"1"}});
 const url=await new Promise((ok,no)=>{
  let pending="";
  server.stdout.on("data",b=>{pending+=b;const m=pending.match(/http:\/\/127\.0\.0\.1:\d+\//);if(m)ok(m[0]);});
  server.on("error",no);server.once("exit",c=>no(Error("server exited "+c)));
 });
 const report=[];
 try {
 for(const [engine,binary] of engines) {
  if(!binary){report.push({engine,status:"NOT_TESTED"});continue}
  const b=await pw[engine].launch({executablePath:binary,headless:true,...(engine==="chromium"?{args:["--no-sandbox"]}:{})});
  try {
  for(const width of [375,390,1280]){
   const p=await b.newPage({viewport:{width,height:830}});
   p.setDefaultTimeout(5000);
   const errors=[], checks=[];
   p.on("pageerror",e=>errors.push(String(e)));
   const ck=(name,v)=>{checks.push({name,pass:!!v});assert.ok(v,name);};
   try {
    await p.goto(url);
    await p.getByText(/SQLite \d/).waitFor();
    ck("local backend metadata",/固定の合成データ/.test(await p.locator("#version").innerText()));
    await p.locator("#ac").click();
    await p.getByText("今回の行集合と合計が一致").waitFor();
    let blocks=p.locator("#compare pre");
    ck("real SQL and Python agree for A+C",/承認済みA/.test(await blocks.nth(0).innerText())&&/承認済みC/.test(await blocks.nth(0).innerText())&&(await blocks.nth(1).innerText())==="11");
    await p.locator("#b").click();
    await p.locator("#compare pre").first().getByText(/保留B/).waitFor();
    blocks=p.locator("#compare pre");
    ck("different B rows, still 11",/保留B/.test(await blocks.nth(0).innerText())&&!/承認済み/.test(await blocks.nth(0).innerText())&&(await blocks.nth(1).innerText())==="11");
    ck("execution plan separate from row evidence",(await p.locator("#compare h3").last().innerText()).includes("行の証拠ではない"));
    await p.locator("#run").click();
    await p.locator("#sql-result pre").first().waitFor();
    ck("manual SQL reports result columns and rows",/承認済みA|承認済みC/.test(await p.locator("#sql-result pre").first().innerText()));
    await p.locator("#sql").fill("SELECT missing_column FROM items");
    await p.locator("#run").click();
    await p.getByText(/許可関数・処理上限/).waitFor();
    ck("bad SQL failure not a result or plan",await p.locator("#sql-result pre").count()===0);
    ck("no horizontal spill",await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    ck("no page errors",errors.length===0);
   } catch(e){report.push({engine,width,checks,errors,error:String(e)});continue}
   finally{await p.close();}
   report.push({engine,width,checks,errors});
  }
  }finally{await b.close();}
 }
 }finally{server.kill();}
 console.log(JSON.stringify(report,null,2));
 if(report.some(r=>r.error))process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1});
