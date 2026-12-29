from html.parser import HTMLParser
from pathlib import Path
from collections import Counter
import re,sys
root=Path(sys.argv[1]);assets=root/'app/src/main/assets'
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.ids=[];self.sections=[];self.go=[];self.paths=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.append(a['id'])
  if tag=='section' and 'id' in a:self.sections.append(a['id'])
  if 'data-open' in a:self.go.append(a['data-open'])
  if tag in ('img','script') and 'src' in a:self.paths.append(a['src'])
  if tag=='link' and 'href' in a:self.paths.append(a['href'])
p=Scan();p.feed((assets/'index.html').read_text())
assert not [k for k,n in Counter(p.ids).items() if n>1],Counter(p.ids)
# Every link points to an existing section in the real app, not a fabricated demo route.
assert all(go in p.sections for go in p.go),(set(p.go)-set(p.sections))
assert not [f for f in p.paths if not (assets/f).is_file() and not f.startswith(('https:','data:'))]
for a in ['xp','heartCount','heartIcons','completed','streak','resume','openMedia','openLiveBooks','virtualPharmacy','rxOpen','spleTraining','ddiChallenge','drugSearch112','accountShortcut','ptHubNav','ptWelcomeContinue']:assert p.ids.count(a)==1,a
js=(assets/'app.js').read_text();assert all("'"+x+"'" in js for x in ['fieldhub','mediahub','libraryhub','morehub'])
assert 'window.ptHubBeforeScreen?.(oldScreen,id)' in js and 'window.ptHubScreen?.(id,oldScreen)' in js
native=(root/'app/src/main/java/co/pharmatop/learning/MainActivity.java').read_text();assert 'addWebMessageListener(lab,"PharmaNavigation"' in native
assert 'Collections.singleton("https://appassets.androidplatform.net")' in native
assert 'navHost.setVisibility(welcome!=null?View.GONE:(openSite||!hubReady?View.VISIBLE:View.GONE))' in native
assert 'site,"PharmaNavigation"' not in native
print('PASS: unique IDs; '+str(len(set(p.go)))+' real navigation destinations; all bundled assets; authenticated engines retained; local-only native bridge.')

# Test build trigger; no publish step.
