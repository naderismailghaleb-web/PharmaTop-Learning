from pathlib import Path
import sys
root=Path(sys.argv[1])
assets=root/'app/src/main/assets'
java=root/'app/src/main/java/co/pharmatop/learning'
def change(path,old,new):
    s=path.read_text(encoding='utf-8')
    if s.count(old)!=1: raise SystemExit(f'Unexpected source in {path.name}: {old[:100]} ({s.count(old)})')
    path.write_text(s.replace(old,new,1),encoding='utf-8')
change(assets/'app.js','let done={},cloudProgress=null,learningUid=null,progressReady=false;','let done={},cloudCompleted=new Set(),cloudProgress=null,learningUid=null,progressReady=false;')
change(assets/'app.js','return !!done[id]||!!window.ptOffline.completed?.(id)','return !!done[id]||cloudCompleted.has(id)||!!window.ptOffline.completed?.(id)')
change(assets/'app.js','cloudProgress=p; $(\'cloudProgress\')','cloudProgress=p;if(Array.isArray(p.completed_unmastered_ids)){cloudCompleted=new Set(p.completed_unmastered_ids.filter(id=>typeof id==="string"));frontierCache=new WeakMap();} $(\'cloudProgress\')')
change(assets/'app.js','trailPositions.clear();done={};cloudProgress=null;','trailPositions.clear();done={};cloudCompleted=new Set();cloudProgress=null;')
change(assets/'offline.js','const old=data?.balance.plan===b.plan?data.attempts:{};','const old=data?.attempts||{};')
change(assets/'offline-sync-config.js','// Scoped verified-key replay. Unverified events remain queued.','// Server validates all bundled lesson keys. Unknown or invalid events remain safely queued.')
change(java/'LiveContentActivity.java','status("تم التصحيح على الخادم. لا تُمنح XP لهذه الحالات بعد.");','int xp=x.optInt("xp_awarded",0);status(xp>0?"تم اعتماد "+xp+" XP في حسابك.":x.optBoolean("correct")?"تم التصحيح على الخادم. لا توجد نقاط إضافية للمحاولة المكررة.":"تم التصحيح على الخادم.");if(xp>0)auth.command("{\\"action\\":\\"refresh\\"}");')
change(java/'MainActivity.java','if(pageReady && lab!=null && !isDestroyed())lab.evaluateJavascript("if(window.ptRefreshHearts)window.ptRefreshHearts()",null);','if(pageReady && lab!=null && !isDestroyed()){lab.evaluateJavascript("if(window.ptRefreshHearts)window.ptRefreshHearts()",null);if(auth!=null)auth.command("{\\"action\\":\\"refresh\\"}");}')
change(root/'app/build.gradle','versionCode 87\n        versionName \'1.1.7\'','versionCode 88\n        versionName \'1.1.8\'')
(root/'tests/v118-xp-account.test.cjs').write_text(r"""'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {create}=require('../app/src/main/assets/offline.js');
let now=Date.parse('2026-12-15T12:00:00Z'),seq=0;
const m=new Map(),storage={getItem:k=>m.get(k)||null,setItem:(k,v)=>m.set(k,v)};
const j=create(storage,()=>now),id=()=>String(++seq);
const free={plan:'free',hearts:5,server_time:new Date(now).toISOString(),next_refill_at:null};
const plus={plan:'plus',hearts:null,unlimited:true,server_time:new Date(now).toISOString(),next_refill_at:null};
const lesson={q:[{answer:0,options:['A','B']},{answer:0,options:['A','B']}]};
j.attach('account-A',free);j.attempt('lesson',id);j.answer('lesson',lesson,0,id);
const active=j.active('lesson');j.acknowledge(j.events().map(e=>e.eventId),free);
j.attach('account-A',plus);assert.deepEqual(j.active('lesson'),active);assert.equal(j.state().plan,'plus');
j.attach('account-B',free);assert.equal(j.active('lesson'),null);assert.equal(j.pendingXP(),0);
j.attach('account-A',plus);assert.deepEqual(j.active('lesson'),active);
const app=fs.readFileSync(path.join(__dirname,'../app/src/main/assets/app.js'),'utf8');
assert(app.includes('cloudCompleted.has(id)'));assert(app.includes('p.completed_unmastered_ids'));assert(app.includes('done={};cloudCompleted=new Set();cloudProgress=null;'));
const native=fs.readFileSync(path.join(__dirname,'../app/src/main/java/co/pharmatop/learning/LiveContentActivity.java'),'utf8');
assert(native.includes('x.optInt("xp_awarded",0)'));assert(!native.includes('لا تُمنح XP لهذه الحالات بعد'));
console.log('PASS: account-owned completion, in-progress attempt retained across plan change, no cross-account XP, live Rx reward UI.');
""",encoding='utf-8')

# Retain the media regression assertions and update only the expected release version.
change(root/'tests/media-student-only.test.cjs',r"versionCode 87\s+versionName '1\.1\.7'",r"versionCode 88\s+versionName '1\.1\.8'")
