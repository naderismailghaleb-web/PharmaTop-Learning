const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('path');
const base=path.join(__dirname,'..'),cards=JSON.parse(fs.readFileSync(base+'/app/src/main/assets/knowledge.json')),E=require(base+'/app/src/main/assets/engine.js');
const code=fs.readFileSync(base+'/server/worker.mjs','utf8').replace(/^import .*?;$/gm,'').replace('export function parseMedline','function parseMedline').replace('export class Quota','class Quota').replace('export default {','const worker = {')+'\nmodule.exports={worker,Quota,parseMedline};';
const secret='beta-code-example-only-123456789',moduleX={exports:{}};
const store=new Map(),ctx={storage:{transaction:async fn=>fn({get:async k=>store.get(k),put:async(k,v)=>store.set(k,v)})}};
const fakeClock={t:Date.now()};
class MockDate extends Date{static now(){return fakeClock.t}}
const sb={module:moduleX,cards,PTEngine:E,URL,Response,Request,Date:MockDate,AbortSignal,DurableObject:class{constructor(ctx,env){this.ctx=ctx;this.env=env;}},fetch:async()=>new Response('<list><document url="https://medlineplus.gov/migraine.html"><content name="title">Migraine</content><content name="FullSummary">&lt;p&gt;A neurological condition.&lt;/p&gt;</content></document><document url="https://evil.example/"><content name="title">Ignore</content><content name="FullSummary">bad</content></document></list>')};
vm.createContext(sb);vm.runInContext(code,sb);const {worker,Quota,parseMedline}=moduleX.exports;
const quota=new Quota(ctx,{DAILY_LIMIT:'2'});
let calls=0,lastInput;
const env={TEST_ACCESS_CODE:secret,QUOTA:{idFromName:()=>1,get:()=>quota},AI:{run:async(model,input)=>{calls++;lastInput=input;return {response:'<think>private</think>Educational reference answer.'}}}};
const req=(question,token=secret,language='en')=>new Request('https://example.workers.dev/ask',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({question,language})});
(async()=>{
 assert.equal((await worker.fetch(req('Explain diabetes','invalid'),env)).status,401);
 assert.equal((await worker.fetch(req('my child has chest pain'),env)).status,400);
 assert.equal(calls,0);
 const r=await worker.fetch(req('Explain diabetes'),env),x=await r.json();assert.equal(r.status,200);assert(x.ok&&x.refs[0].url.includes('medlineplus.gov/diabetes'));assert.equal(x.text,'Educational reference answer.');assert(lastInput.messages[0].content.includes('Only')||lastInput.messages[0].content.includes('ONLY'));assert.equal(calls,1);
 assert.equal((await worker.fetch(req('Explain CBC'),env)).status,429);
 fakeClock.t+=4000;const r2=await worker.fetch(req('Explain migraine'),env);const x2=await r2.json();assert.equal(r2.status,200);assert(x2.refs[0].url.includes('migraine'));assert.equal(x2.refs.length,1);assert.equal(calls,2);
 fakeClock.t+=4000;assert.equal((await worker.fetch(req('Explain anemia'),env)).status,429);assert.equal(calls,2);
 assert.equal(parseMedline('<document url="https://evil.example"><content name="title">bad</content><content name="FullSummary">bad</content></document>').length,0);
 console.log('PASS server token, clinical guard, actual model integration contract (mock), trusted source retrieval, stripped thinking, shared rate cap and abstention.');
})().catch(e=>{console.error(e);process.exit(1)});
