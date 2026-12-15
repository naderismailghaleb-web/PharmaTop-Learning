(function(root){
'use strict';
const arabic=s=>/[\u0600-\u06ff]/.test(s);
const normal=s=>String(s||'').toLowerCase().normalize('NFKD').replace(/[\u064b-\u065f\u0670]/g,'').replace(/[\u0622\u0623\u0625]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const safeRef=u=>{try{const v=new URL(u);return v.protocol==='https:'&&!v.username&&!v.password&&!v.port&&['medlineplus.gov','dailymed.nlm.nih.gov','www.fda.gov','www.merckmanuals.com','pubmed.ncbi.nlm.nih.gov'].includes(v.hostname);}catch{return false}};
function guard(q){
 const n=normal(q);
 if(/(لا استطيع التنفس|لا يستطيع التنفس|الم صدر|الم شديد في الصدر|تسمم|انتحار|جرعه زائده|فقد الوعي|cant breathe|cannot breathe|chest pain|unconscious|overdose|suicid|poisoning)/i.test(n)&&!/(اشرح|تعريف|للدراسه|example|define|explain|what is)/i.test(n))return 'urgent';
 if(/(\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|(?:\+?\d[ -]?){9,}|رقم الهويه|اسم المريض|رقم الهاتف|medical record|patient name|my name is)/i.test(q))return 'personal';
 if(/(جرعتي|كم اعطي|كم اخذ|كم اعطيه|ابني عمره|طفلي عمره|طفلي وزنه|ما علاجي|عندي اعراض|اشعر ب|انا حامل|هل اتناول|هل استطيع اخذ|i have symptoms|my child|my baby|my dose|should i take|how much should i take|my weight|i am pregnant|diagnose me|prescribe)/i.test(n))return 'personalmedical';
 return null;
}
function score(q,t){const full=' '+normal(q)+' ';const needle=normal(t);if(needle.length<2)return 0;return full.includes(' '+needle+' ')?(needle.includes(' ')?60+needle.length:36+needle.length):0;}
function rankTopics(q,topics){return topics.map(c=>({c,score:Math.max(score(q,c.ar),score(q,c.en),...c.terms.map(t=>score(q,t)))})).filter(x=>x.score>0).sort((a,b)=>b.score-a.score).slice(0,3).map(x=>x.c);}
const drugAliases={'باراسيتامول':'acetaminophen','اسيتامينوفين':'acetaminophen','بنادول':'acetaminophen','اموكسيسيلين':'amoxicillin','اموكسيسلين':'amoxicillin','ميتفورمين':'metformin','ميتفورمن':'metformin','ايبوبروفين':'ibuprofen','ابوبروفين':'ibuprofen','ايڤابرادين':'ivabradine','ايفابرادين':'ivabradine','وارفارين':'warfarin','اسبرين':'aspirin','املو ديبين':'amlodipine','املوديبين':'amlodipine','اوميبرازول':'omeprazole','سالبوتامول':'albuterol','انسولين':'insulin','اتورفاستاتين':'atorvastatin','روزوفاستاتين':'rosuvastatin'};
function rankDrugs(q,drugs){let n=normal(q);for(const [a,b] of Object.entries(drugAliases))if((' '+n+' ').includes(' '+normal(a)+' '))n+=' '+b;const results=[];for(const d of drugs){const names=[d[0],...d[1],...d[2]].filter(x=>String(x).length>3),s=Math.max(0,...names.map(x=>score(n,x)));if(s>0)results.push({d,s})}return results.sort((a,b)=>b.s-a.s).slice(0,3).map(x=>x.d)}
function local(q,topics,drugs){
 const ar=arabic(q),kind=guard(q);
 if(kind){
 const msg={urgent:ar?'قد تكون هذه حالة طارئة. اطلب المساعدة الطبية العاجلة أو توجّه إلى أقرب طوارئ، ولا تنتظر رد التطبيق.':'This could be urgent. Seek emergency medical care now rather than waiting for an app.',
 personal:ar?'من فضلك احذف البيانات الشخصية ومعلومات المرضى وأعد السؤال بصورة تعليمية عامة.':'Remove personal and patient-identifying information, then ask a general educational question.',
 personalmedical:ar?'لا يمكن للمساعد تحديد تشخيص أو جرعة أو علاج لشخص بعينه. يمكنني شرح المفهوم العام أو سؤال تدريبي افتراضي. راجع مختصًا صحيًا للحالة الفعلية.':'I cannot determine an individual diagnosis, dose or treatment. I can explain the general concept or a hypothetical learning case. Consult a qualified clinician for real cases.'};
 return {text:msg[kind],refs:[],mode:'safety',matched:false,blocked:true};}
 const found=rankTopics(q,topics),ds=rankDrugs(q,drugs);
 if(ds.length && (!found.length||/دواء|drug|medication|mechanism|جرع|dose|تداخل|interact/i.test(q))){
 const lines=ds.map(d=>{let name=d[0],br=d[1].filter(x=>normal(x)!==normal(name)).join('، '),routes=d[3].join('، ');return name+'\n'+(br?(ar?'اسم تجاري في السجل: ':'Brand in label: ')+br+'\n':'')+(routes?(ar?'الطريق المدرج: ':'Listed route: ')+routes+'\n':'')+(d[4]?(ar?'تاريخ نسخة الملصق: ':'Label version: ')+d[4].replace(/^(\d{4})(\d{2})(\d{2})$/,'$1-$2-$3'):'');});
 return {text:(ar?'وجدت سجلات دوائية مرتبطة بسؤالك في فهرس DailyMed المحفوظ. هذا فهرس تعريف ومراجع، وليس تحليلًا جرعيًا أو علاجيًا.\n\n':'Matching records in the saved DailyMed index. This is reference metadata, not dose or treatment advice.\n\n')+lines.join('\n\n')+(found.length?'\n\n'+(ar?found[0].arabic:found[0].english):''),refs:[...ds.map(d=>({title:'DailyMed • '+d[0],url:'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid='+d[5]})),...found.slice(0,1).map(c=>({title:c.source+' • '+c.en,url:c.url}))],mode:'local',matched:true};}
 if(found.length){return {text:found.slice(0,2).map(c=>(ar?c.ar:c.en)+'\n'+(ar?c.arabic:c.english)).join('\n\n'),refs:found.slice(0,2).map(c=>({title:c.source+' • '+c.en,url:c.url})),mode:'local',matched:true};}
 return {text:ar?'لم أجد معلومات كافية في قاعدة المعرفة المحلية لهذا السؤال. جرّب اسم الدواء العلمي بالإنجليزية أو موضوعًا طبيًا محددًا، أو فعّل الاتصال بالنموذج التجريبي. لن أخمّن إجابة دون مصدر.':'The local knowledge base does not contain enough information. Try an English generic drug name, a specific medical topic, or enable the test model. I will not invent an answer.',refs:[],mode:'local',matched:false};
}
const api={arabic,normal,safeRef,guard,rankTopics,rankDrugs,local};if(typeof module==='object')module.exports=api;root.PTEngine=api;
})(typeof window==='undefined'?globalThis:window);
