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
def dom_physical_bounds(selector):
 p=js("(s=>{let e=document.querySelector(s);if(!e||e.disabled||e.closest('[hidden]'))return null;let r=e.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;if(x<0||y<0||x>=innerWidth||y>=innerHeight)return null;let h=document.elementFromPoint(x,y);return h&&(h===e||e.contains(h))?{x,y,w:innerWidth}:null})("+json.dumps(selector)+")")
 wb=current_web_bounds()
 if not p or not wb:return None
 scale=(wb[2]-wb[0])/p['w'];x=round(wb[0]+p['x']*scale);y=round(wb[1]+p['y']*scale)
 if not (wb[0]<=x<wb[2] and wb[1]<=y<wb[3]):return None
 return [x-1,y-1,x+1,y+1]
def dock_more_bounds(prefer_dom=False):
 if prefer_dom:return dom_physical_bounds('#ptNavMore')
 root=ui_tree(); candidates=[];max_y=0
 for n in root.iter('node'):
  r=bounds(n)
  if not r:continue
  max_y=max(max_y,r[3])
  labels=[(n.get('text') or '').strip(),(n.get('content-desc') or '').strip()]
  if 'المزيد' in labels:candidates.append(r)
 candidates=[r for r in candidates if (r[1]+r[3])/2>=max_y*.7]
 if not candidates:return dom_physical_bounds('#ptNavMore')
 # Use the currently visible bottom-labelled element, not cached WebView geometry.
 return max(candidates,key=lambda r:(r[1]+r[3])/2)
def click_native_more():
 if visible('#ptDockExpand'):
  r=wait(lambda:dom_physical_bounds('#ptDockExpand'),'visible collapsed dock button',12)
  adb('shell','input','tap',str((r[0]+r[2])//2),str((r[1]+r[3])//2))
  wait(lambda:visible('#ptNavMore') and not visible('#ptDockExpand'),'user expanded dock',12)
 before=visible('#ptMoreRx')
 for attempt in range(2):
  r=wait(lambda:dock_more_bounds(attempt==1),'visible current dock More physical bounds',15)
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
