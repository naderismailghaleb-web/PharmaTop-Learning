'use strict';
const E=window.PTEngine,$=id=>document.getElementById(id);
let topics=[],drugs=[],sessions=[],active=null,busy=false,cloud=null;
const pending=new Map();const key='pt-ai-beta-history-v1';
function parse(x,f){try{return JSON.parse(x)}catch{return f}}
function loadLocal(){try{const x=parse(localStorage.getItem(key),[]);sessions=Array.isArray(x)?x.filter(s=>s&&Array.isArray(s.messages)).slice(0,30):[]}catch{sessions=[]}}
function persist(){try{localStorage.setItem(key,JSON.stringify(sessions.slice(0,30)))}catch{}}
function start(){active=null;$('query').value='';render();$('notice').hidden=true;}
function useSession(){if(!active){active={id:Date.now().toString(36)+Math.random().toString(36).slice(2,7),title:'',date:new Date().toISOString(),messages:[]};sessions.unshift(active);}return active;}
function el(tag,classes,text){const n=document.createElement(tag);if(classes)n.className=classes;if(text!==undefined)n.textContent=text;return n;}
function shareText(m){return m.text+(m.refs?.length?'\n\n'+m.refs.map(r=>r.title+'\n'+r.url).join('\n'):'')+'\n\nPharmaTop AI — تعليمي / Beta';}
function source(r){if(!E.safeRef(r.url))return;try{if(window.PharmaAI)PharmaAI.openSource(r.url);else window.open(r.url,'_blank','noopener,noreferrer')}catch{}}
function render(){const chat=$('chat');chat.replaceChildren();$('welcome').hidden=!!active?.messages.length;chat.hidden=!active?.messages.length;
 for(const m of active?.messages||[]){
 const b=el('article','bubble '+(m.role==='user'?'question':'answer'));if(m.role==='assistant'){const h=el('div','message-head');const img=el('img');img.src='pharmy.webp';img.alt='';h.append(img,el('b','','Pharmy AI'),el('span','tag'+(m.mode==='safety'?' warning':''),m.mode==='cloud'?'نموذج سحابي · تجريبي':m.mode==='safety'?'تنبيه أمان':'بحث محلي'));b.append(h);}
 const p=el('p','',m.text);p.dir='auto';b.append(p);
 if(m.role==='assistant'){
 const refs=(m.refs||[]).filter(r=>r&&E.safeRef(r.url));if(refs.length){const box=el('div','refs');box.append(el('b','','المصادر العلمية'));for(const r of refs){const btn=el('button','ref',r.title);btn.onclick=()=>source(r);box.append(btn);}b.append(box);}
 const actions=el('div','actions');const copy=el('button','','نسخ'),share=el('button','','مشاركة');
 copy.onclick=()=>{if(window.PharmaAI)PharmaAI.copy(shareText(m));else navigator.clipboard?.writeText(shareText(m));};
 share.onclick=()=>{if(window.PharmaAI)PharmaAI.share(shareText(m));else if(navigator.share)navigator.share({text:shareText(m)}).catch(()=>{});else navigator.clipboard?.writeText(shareText(m));};
 actions.append(copy,share);b.append(actions);}
 chat.append(b);}
 if(busy)chat.append(el('div','typing','جارٍ تجهيز الإجابة…'));$('sendBtn').disabled=busy;$('query').disabled=busy;$('newBtn').disabled=busy;$('historyBtn').disabled=busy;$('settingsBtn').disabled=busy;requestAnimationFrame(()=>$('main').scrollTop=$('main').scrollHeight);}
function status(){const connected=!!cloud;$('modeTitle').textContent=connected?'النموذج السحابي التجريبي':'قاعدة المعرفة المحلية';$('modeDesc').textContent=connected?'متصل — مع مسار بحث محلي عند التعذر':topics.length+' مفهومًا تعليميًا و'+drugs.length.toLocaleString('en-US')+' سجلًا دوائيًا';$('setupBtn').textContent=connected?'الإعدادات':'الاتصال بالذكاء الاصطناعي';$('footerMode').textContent=connected?'● متصل بالنموذج التجريبي':'● البحث المحلي جاهز';$('cloudStatus').textContent=connected?'مُفعّل للجلسة':'غير متصل';}
function askCloud(q){
 return new Promise((resolve,reject)=>{if(!window.PharmaAI||!cloud){reject(new Error('not_configured'));return}
 const id=Date.now().toString(36)+Math.random().toString(36).slice(2,8);const timer=setTimeout(()=>{pending.delete(id);reject(new Error('timeout'))},41000);pending.set(id,{resolve,reject,timer});
 try{PharmaAI.ask(id,cloud.endpoint,cloud.code,JSON.stringify({question:q,language:E.arabic(q)?'ar':'en'}));}catch(e){clearTimeout(timer);pending.delete(id);reject(e);}
 });
}
window.ptCloudResult=(id,payload)=>{const p=pending.get(id);if(!p)return;pending.delete(id);clearTimeout(p.timer);const r=parse(payload,{});if(!r.ok||!r.text){p.reject(new Error(r.error||'invalid'));return}p.resolve({text:String(r.text).slice(0,9000),refs:Array.isArray(r.refs)?r.refs.filter(x=>x&&E.safeRef(x.url)).slice(0,5):[],mode:'cloud'});};
async function send(q){q=String(q||'').trim();if(!q||busy)return;if(q.length>600){$('notice').textContent='الحد الأعلى للسؤال 600 حرف.';$('notice').hidden=false;return;}
 const blocked=E.guard(q);const visible=blocked==='personal'?'[تم إخفاء بيانات شخصية]':q;const s=useSession();if(!s.title)s.title=visible.slice(0,65);s.messages.push({role:'user',text:visible});$('query').value='';$('notice').hidden=true;busy=true;render();
 const local=E.local(q,topics,drugs);let answer=local;
 if(!local.blocked&&cloud){try{answer=await askCloud(q);}catch(e){answer=local;$('notice').textContent=e.message==='quota'?'انتهت حصة الاختبار اليومية. تم استخدام البحث المحلي.':'تعذر الاتصال بالنموذج. تم استخدام البحث المحلي.';$('notice').hidden=false;}}
 s.messages.push({role:'assistant',text:answer.text,refs:answer.refs,mode:answer.mode});if(s.messages.length>40)s.messages=s.messages.slice(-40);busy=false;persist();render();$('query').focus();}
function history(){const box=$('historyList');box.replaceChildren();if(!sessions.length)box.append(el('p','','لا توجد محادثات محفوظة بعد.'));for(const s of sessions){const b=el('button','history-row',s.title||'محادثة');b.append(el('small','',new Date(s.date).toLocaleDateString('ar')));b.onclick=()=>{active=s;$('history').close();render()};box.append(b)}$('history').showModal();}
$('askForm').addEventListener('submit',e=>{e.preventDefault();send($('query').value)});
$('query').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send($('query').value)}});
$('query').addEventListener('input',()=>{$('query').style.height='auto';$('query').style.height=Math.min(108,$('query').scrollHeight)+'px';});
document.querySelectorAll('[data-q]').forEach(b=>b.onclick=()=>send(b.dataset.q));
$('settingsBtn').onclick=$('setupBtn').onclick=()=>{$('settings').showModal()};
$('historyBtn').onclick=history;$('newBtn').onclick=start;
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>$(b.dataset.close).close());
$('enableBtn').onclick=()=>{const endpoint=$('endpoint').value.trim(),code=$('accessCode').value.trim();let url;try{url=new URL(endpoint)}catch{};if(!url||url.protocol!=='https:'||!url.hostname.endsWith('.workers.dev')||url.username||url.password||url.port||url.pathname!=='/ask'||url.search||url.hash||code.length<24||code.length>150||!$('consent').checked){$('configMsg').textContent='أدخل رابط خادم الاختبار الصحيح ورمزًا من 24 حرفًا على الأقل ووافق على الاتصال.';return}cloud={endpoint,code};$('accessCode').value='';$('configMsg').textContent='تم تفعيل الاتصال لهذه الجلسة. يُختبر الاتصال عند إرسال أول سؤال.';status();$('settings').close();};
$('disableBtn').onclick=()=>{cloud=null;$('accessCode').value='';$('consent').checked=false;status();$('settings').close()};
$('clearBtn').onclick=()=>{if(!confirm('هل تريد حذف جميع المحادثات المحفوظة على هذا الجهاز؟'))return;sessions=[];persist();$('history').close();start();};
window.ptBack=()=>{if($('settings').open){$('settings').close();return true}if($('history').open){$('history').close();return true}if(active&&!busy){start();return true}return false};
(async()=>{if(window.PharmaAI){topics=parse(PharmaAI.knowledge(),[]);drugs=parse(PharmaAI.drugs(),[])}else{try{topics=await (await fetch('knowledge.json')).json()}catch{}}
loadLocal();status();render()})();
