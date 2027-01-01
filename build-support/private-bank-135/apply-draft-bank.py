import collections,gzip,hashlib,json,re,sys,unicodedata
from pathlib import Path
root=Path(sys.argv[1]); bank=Path(sys.argv[2]); a=root/'app/src/main/assets'
assert hashlib.sha256(bank.read_bytes()).hexdigest()=='c01f1426bba42719140b288c6109f1dedba9861797a3981f3c11a1e07e9a94b4'
d=json.load(gzip.open(bank,'rt')); rows=d['items']; assert len(rows)==67378 and len({r['canonical_id'] for r in rows})==len(rows)
assert all(r['publish'] is False and r['xp_enabled'] is False for r in rows)
def norm(s):
 s=unicodedata.normalize('NFKC',str(s)).casefold(); s=''.join(c for c in s if not unicodedata.combining(c));return re.sub(r'[^\w]','',s).replace('_','')
def full(r):
 return ' '.join(str(r.get(k,'')) for k in ('patient_context','step_context','question')) if r.get('track')=='virtual-pharmacy' and r.get('patient_context') else r.get('question','')
oldq=set(); oldid=set()
def walk(v):
 if isinstance(v,dict):
  for k,w in v.items():
   if k in ('q','question','text','stem','prompt','en','ar') and isinstance(w,str):oldq.add(norm(w))
   elif k in ('canonical_id','id') and isinstance(w,str):oldid.add(w)
   elif isinstance(w,(dict,list)):walk(w)
 elif isinstance(v,list):
  for w in v:walk(w)
for p in a.rglob('*'):
 if p.suffix not in ('.js','.json') or 'drug-labels-v112' in p.parts:continue
 s=p.read_text(errors='ignore')
 if p.relative_to(a).as_posix() in ('legacy-bank-data.js','pt-hub/bank-review-data.js','sple-data.js'):
  candidates=[s.find(k) for k in ('={','=[','= {','= [') if s.find(k)>=0]
  if candidates:walk(json.JSONDecoder().raw_decode(s[min(candidates)+1:].lstrip())[0])
 for mt in re.finditer(r'(?:"(?:question|q|prompt|stem)"|\b(?:question|q|prompt|stem))\s*:\s*("(?:[^"\\]|\\.)*")',s):
  try:oldq.add(norm(json.loads(mt[1])))
  except ValueError:pass
 for mt in re.finditer(r'"(?:canonical_id|id)"\s*:\s*("(?:[^"\\]|\\.)*")',s):
  try:oldid.add(json.loads(mt[1]))
  except ValueError:pass
dest=a/'pt-hub/draft-catalog';dest.mkdir(exist_ok=False)
groups=collections.defaultdict(list); skipped=collections.Counter(); exact_new=set()
for j,r in enumerate(rows):
 t=r['track']; k=norm(full(r))
 if r['canonical_id'] in oldid or (k and k in oldq):
  skipped[t]+=1
  if j>=26424: raise AssertionError(('new bank overlap with exact current assets',r['canonical_id']))
  continue
 # Preserve distinct cases even where a baseline used identical generic question stems.
 groups[t].append(r)
summary={'standalone_total':len(rows),'new_additions':len(rows)-26424,'installed_exact_question_fields':len(oldq),'excluded_installed_overlap':sum(skipped.values()),'review_total':sum(map(len,groups.values())),'tracks':{}}
for ix,(t,rs) in enumerate(groups.items()):
 prefix='t%02d'%ix;pages=(len(rs)+199)//200
 summary['tracks'][t]={'count':len(rs),'prefix':prefix,'pages':pages,'excluded':skipped[t]}
 for pg in range(pages):
  path=dest/('%s-%03d.js'%(prefix,pg)); batch=rs[pg*200:(pg+1)*200]
  lines=[]
  for r in batch:
   line=json.dumps(r,ensure_ascii=False,separators=(',',':'))
   assert json.loads(line)==r
   lines.append(line)
  path.write_text('window.__ptDraftCatalogPage=[\n'+',\n'.join(lines)+'\n];\n',encoding='utf8')
assert summary['review_total']+summary['excluded_installed_overlap']==len(rows)
(dest/'index.js').write_text('window.__ptDraftCatalogIndex='+json.dumps(summary,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
(dest/'manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(summary,ensure_ascii=False))
# This private test-only view is separate from existing lessons and never writes account state.
p=a/'index.html';s=p.read_text();assert '</body>' in s
p.write_text(s.replace('</body>','<script src="pt-hub/draft-catalog/index.js"></script><script src="pt-hub/draft-catalog/review.js"></script></body>',1))
