/* Private test catalog only. No grading, account changes, network, XP or storage. */
(()=>{'use strict';
const bank=window.__ptDraftCatalogIndex;if(!bank)return;
const docs=document, names={'section-clinical-cases':'الحالات السريرية','ddi-challenge':'التداخلات الدوائية','section-patient-counseling':'الإرشاد الدوائي','section-pharmacology-therapeutics':'علم الأدوية والعلاجيات','section-adverse-effects':'الآثار الجانبية','virtual-pharmacy':'الصيدلية الافتراضية','section-prescription-analysis':'تحليل الوصفات','courses-challenge':'تحدي المعلومات الصيدلانية','calculation-practice':'الحسابات الصيدلانية','terms':'المصطلحات الطبية','sple-training':'تدريب الاختبارات المهنية'};
let token=0;const btn=docs.createElement('button');btn.type='button';btn.className='secondary';btn.textContent='بنك الأسئلة الجديد · مراجعة خاصة';
const container=docs.getElementById('path');if(!container)return;container.appendChild(btn);
function node(tag,txt){let e=docs.createElement(tag);if(txt)e.textContent=txt;return e}
btn.onclick=()=>{
 const overlay=node('div');overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.dir='rtl';
 overlay.style.cssText='position:fixed;inset:0;z-index:2147483000;overflow:auto;background:var(--bg,#fff);color:var(--text,#203e52);padding:20px;padding-top:max(20px,env(safe-area-inset-top));box-sizing:border-box';
 const close=node('button','إغلاق المراجعة');close.type='button';close.className='secondary';
 const title=node('h2','بنك الأسئلة · نسخة اختبار خاصة');
 const warn=node('p','مسودات تحتاج مراجعة صيدلانية وتعليمية؛ ليست للاستخدام السريري أو للطلاب ولا تمنح نقاطًا.');
 const count=node('p',bank.review_total.toLocaleString('ar')+' سؤالًا للمراجعة بعد استبعاد المطابق للمحتوى المثبّت');
 const select=node('select'); for(const [t,v] of Object.entries(bank.tracks)){const o=node('option',(names[t]||t)+' ('+v.count+')');o.value=t;select.appendChild(o);}
 const offset=node('input');offset.type='number';offset.min='1';offset.value='1';offset.setAttribute('aria-label','رقم السؤال');
 const go=node('button','عرض');go.type='button';const prev=node('button','السابق');prev.type='button';const next=node('button','التالي');next.type='button';
 const body=node('div');const status=node('p');status.setAttribute('role','status');
 overlay.append(close,title,warn,count,select,offset,go,prev,next,status,body);
 docs.body.appendChild(overlay); close.focus();
 let currentScript=null;
 close.onclick=()=>{token++;currentScript?.remove();overlay.remove();btn.focus();};
 function render(){let mine=++token,track=bank.tracks[select.value],n=Math.max(1,Math.min(track.count,Number(offset.value)||1));n=Math.floor(n);offset.value=n;offset.max=track.count;status.textContent='جاري القراءة…';body.replaceChildren();prev.disabled=n===1;next.disabled=n===track.count;
  currentScript?.remove();window.__ptDraftCatalogPage=null;let s=node('script');currentScript=s;s.src='pt-hub/draft-catalog/'+track.prefix+'-'+String(Math.floor((n-1)/200)).padStart(3,'0')+'.js';s.onload=()=>{
    if(mine!==token||!overlay.isConnected)return;
    let q=window.__ptDraftCatalogPage?.[(n-1)%200];window.__ptDraftCatalogPage=null;s.remove();if(!q){status.textContent='تعذر تحميل السؤال';return;}
    status.textContent=n+' / '+track.count;body.append(node('p',q.patient_context||q.patient||''),node('p',q.step_context||''),node('h3',q.question||q.text));
    let list=node('ol');for(const o of (q.options||[]))list.append(node('li',o));body.append(list);
    let detail=node('details');detail.append(node('summary','إظهار مفتاح المراجعة والمصدر'),node('p',(q.options||[])[q.correct_index]||''),node('p',q.explanation||''),node('p',typeof q.source==='string'?q.source:JSON.stringify(q.source||'')),node('small',q.canonical_id+' · '+q.status));body.append(detail);
  };s.onerror=()=>{if(mine===token)status.textContent='تعذر تحميل السؤال';s.remove();};docs.body.append(s);
 }
 select.onchange=()=>{offset.value=1;render()};go.onclick=render;prev.onclick=()=>{offset.value=Number(offset.value)-1;render()};next.onclick=()=>{offset.value=Number(offset.value)+1;render()};render();
};
})();
