// Usage: node test-ide.cjs [path/to/index.html]
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2]||path.join(__dirname,'index.html'),'utf8');
const script=html.match(/<script>([\s\S]*?)<\/script>/i);
if(!script)throw Error('Expected embedded core');
vm.runInThisContext('(function(module){'+script[1]+'\n})')(module);

const assert=require('node:assert/strict');
const u=module.exports;const d=u.blank();
const tests=[
['canonical',()=>assert.deepEqual(u.validate(d),d)],
['keys',()=>assert.equal(u.keys.length,10)],
['substitutes',()=>assert.match(u.render(d),/確定: 8\n保留: 28\n確定: 30/)],
['canonical lint',()=>assert.deepEqual(u.inspect(d),[])],
['structural missing',()=>assert.throws(()=>u.validate({...d,sections:d.sections.slice(1)}))],
['dup section',()=>assert.throws(()=>u.validate({...d,sections:d.sections.map((x,i)=>i?x:d.sections[1])}))],
['unsafe variable names',()=>assert.throws(()=>u.validate({...d,variables:{constructor:'x'}}))],
['required absent',()=>assert(u.inspect({...d,sections:d.sections.map(x=>x.key==='報告形式'?{...x,enabled:false}:x)}).includes('必須: 報告形式'))],
['unbound',()=>assert(u.inspect({...d,variables:{}}).includes('未設定: a'))],
['literal substitution',()=>assert(u.render({...d,variables:{...d.variables,a:'$& {{c}}'}}).includes('$& {{c}}'))],
['ablation',()=>assert.equal(u.render(d,'独立審査'),u.render(d).replace('\n\n採点者は条件名を見ない。',''))],
['nonmutation',()=>{u.render(d,'独立審査');assert(d.sections[7].enabled)}],
['reorder',()=>assert(u.render({...d,sections:[...d.sections].reverse()}).startsWith('半角'))],
['diff identical',()=>assert.equal(u.compare('A','A'),'差分なし')],
['diff localized',()=>assert.equal(u.compare('A\nB\nC','A\nD\nC'),'− B\n+ D')],
['diff trailing LF',()=>assert.equal(u.compare('A','A\n'),'+ ')],
['text length',()=>assert.throws(()=>u.validate({...d,sections:d.sections.map((x,i)=>i?x:{...x,text:'A'.repeat(12001)})}))],
['state type',()=>assert.throws(()=>u.validate({...d,sections:d.sections.map((x,i)=>i?x:{...x,enabled:'false'})}))],
['duplicate exact text',()=>assert(u.inspect({...d,sections:d.sections.map((x,i)=>i?x:{...x,text:d.sections[1].text})}).some(x=>x.startsWith('完全重複')))],
['contradiction heuristic',()=>assert(u.inspect({...d,sections:d.sections.map((x,i)=>i===0?{...x,text:'説明を付けない'}:i===1?{...x,text:'説明を付ける'}:x)}).some(x=>x.startsWith('矛盾候補')))]
]; for(const [n,f] of tests){f(); console.log('PASS '+n)} console.log(tests.length+' / '+tests.length);
