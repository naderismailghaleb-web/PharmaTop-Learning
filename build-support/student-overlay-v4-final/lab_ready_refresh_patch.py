#!/usr/bin/env python3
"""Exact V4 Lab-only pending/ready feedback. No data or route changes."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
def one(rel,expected,changes):
 path=root/rel;b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==expected,('unexpected exact source',str(path))
 s=b.decode()
 for old,new in changes:
  assert s.count(old)==1,('source anchor mismatch',str(path),old[:80])
  s=s.replace(old,new,1)
 path.write_text(s);print(rel,hashlib.sha256(path.read_bytes()).hexdigest())
one('app.js','433cd70c04ec7c77efd95145f86252f3680a822ac30b2bc96aaa60d7f4109f71',[
 ("else if(screen==='path'||screen==='clinicalsections'){stats();drawTracks();}else stats();};","else if(screen==='path'||screen==='clinicalsections'||screen==='lab'){stats();drawTracks();}else stats();};")
])
one('index.html','a13b9164895606257f0efd6860295c16a3d22e82a6d407cccf60b3f7c8a970b1',[
 ('<div id="ptJourneyPracticeTracks">','<p id="ptReviewedLabLoading" class="sub" aria-live="polite" hidden>جارٍ تجهيز التدريبات…</p><div id="ptJourneyPracticeTracks">')
])
one('pt-hub/journey-units-v150.js','e94383b11e82a6aaa3920a78563323d255f71bcae9bd1397b4f3ad79fdfd1dab',[
 ("placementButton=el('ptPlacementStart');","placementButton=el('ptPlacementStart'),labLoading=el('ptReviewedLabLoading');"),
 ("if(practiceHost)practiceHost.hidden=true;if(resumeButton)","if(practiceHost)practiceHost.hidden=true;if(labLoading){labLoading.hidden=false;labLoading.textContent=window.ptReviewedStatus==='error'?'تعذر تجهيز التدريبات. أعد فتح التطبيق.':'جارٍ تجهيز التدريبات…';}if(resumeButton)"),
 ("if(practiceHost)practiceHost.hidden=false;if(placementButton)","if(practiceHost)practiceHost.hidden=false;if(labLoading)labLoading.hidden=true;if(placementButton)")
])
