import re,sys
from pathlib import Path
p=Path(sys.argv[1])
s=p.read_text()
hits=list(re.finditer(r'^def click\(selector[^\n]*\):\n',s,re.M));assert len(hits)==1,('click signature',len(hits));anchor=hits[0].group(0)
helper="""def current_web_bounds():
 root=ui_tree()
 for n in root.iter('node'):
  if n.get('class')=='android.webkit.WebView':
   r=bounds(n)
   if r:return r
 return None
def dock_more_bounds():
 root=ui_tree(); candidates=[];max_y=0
 for n in root.iter('node'):
  r=bounds(n)
  if not r:continue
  max_y=max(max_y,r[3])
  labels=[(n.get('text') or '').strip(),(n.get('content-desc') or '').strip()]
  if 'المزيد' in labels:candidates.append(r)
 candidates=[r for r in candidates if (r[1]+r[3])/2>=max_y*.7]
 if not candidates:return None
 # Use the currently visible bottom-labelled element, not cached WebView geometry.
 return max(candidates,key=lambda r:(r[1]+r[3])/2)
def click_native_more():
 before=visible('#ptMoreRx')
 for attempt in range(2):
  r=wait(dock_more_bounds,'visible Android dock More label',15)
  adb('shell','input','tap',str((r[0]+r[2])//2),str((r[1]+r[3])//2))
  try:
   wait(lambda:visible('#ptMoreRx')!=before,'actual More sheet transition',6)
   print('QA native visible dock More tap',attempt+1,flush=True);return
  except AssertionError:
   # Retry one physical tap only if the state is unchanged, never toggle open sheet.
   if visible('#ptMoreRx')!=before: return
   if attempt:raise
 raise AssertionError('actual More sheet failed')
"""
s=s.replace(anchor,helper+anchor+" if selector=='#ptNavMore':\n  click_native_more();return\n",1)
needle=" scale=(web_bounds[2]-web_bounds[0])/p['w']"
assert s.count(needle)==1,('coordinate anchor',s.count(needle))
s=s.replace(needle," web_bounds=wait(current_web_bounds,'current Android WebView bounds',15)\n"+needle,1)
compile(s,str(p),'exec');p.write_text(s)
print('NATIVE_QA_CURRENT_DOCK: visible Android label bounds, transition proof, one unchanged-state retry, fresh WebView geometry')
