const assert=require('node:assert/strict'),fs=require('fs'),zlib=require('zlib'),path=require('path');
const root=path.join(__dirname,'../app/src/main/assets'),E=require(root+'/engine.js'),topics=JSON.parse(fs.readFileSync(root+'/knowledge.json')),drugs=JSON.parse(zlib.gunzipSync(fs.readFileSync(root+'/drug-index.json.gz')));
assert.equal(topics.length,18);assert.equal(drugs.length,1070);
for(const t of topics){assert(E.safeRef(t.url));assert(t.arabic&&t.english);assert(E.local(t.en,topics,drugs).matched,t.id);assert(E.local(t.ar,topics,drugs).matched,t.id);}
for(const q of ['اشرح الربو','شرح حركية الدواء ADME','What is CBC?','السكر التراكمي','Metformin','باراسيتامول','Warfarin','ivabradine']){const r=E.local(q,topics,drugs);assert(r.matched,q);assert(r.refs.length,q);assert(r.refs.every(x=>E.safeRef(x.url)),q);}
assert(E.local('ما علاج طفلي عمره 4 سنوات؟',topics,drugs).blocked);
assert(E.local('my child has chest pain',topics,drugs).blocked);
assert(E.local('اسم المريض محمد 773123456',topics,drugs).blocked);
assert(!E.local('completely unrelated unknown topic',topics,drugs).matched);
assert(!E.safeRef('https://medlineplus.gov.evil.example/foo'));assert(!E.safeRef('javascript:alert(1)'));
assert(drugs.every(d=>/^[0-9a-fA-F-]{36}$/.test(d[5])));
console.log('PASS bilingual topics, 1070 medication labels, aliases, citations, privacy and clinical guards.');
