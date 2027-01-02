#!/usr/bin/env python3
"""Patch only frozen V4 local loader scheduling. Content/chunks/keys unchanged."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
source_sha=hashlib.sha256(p.read_bytes()).hexdigest()
expected='35ff5ba6d46e555c34514e51ade2841187b4f40e1bce5095d0d49216a30a2710'
assert source_sha==expected,('exact V4 loader mismatch',source_sha)
def once(a,b):
 global s
 assert s.count(a)==1,('loader anchor mismatch',a[:75])
 s=s.replace(a,b,1)
once("let index=0,active=false,retried=false,handle=null,started=0;","let index=0,active=false,retried=false,handle=null,handleKind=null,started=0,requestCheck=null;")
once("window.ptReviewedMetrics={appliedChunks:0,maxChunkMs:0,elapsedMs:0};","window.ptReviewedMetrics={appliedChunks:0,maxChunkMs:0,elapsedMs:0,priorityChunks:0};")
a=""" function schedule(delay=0){
  if(window.ptReviewedStatus==='ready'||window.ptReviewedStatus==='error'||active)return;
  if(handle!==null)return;
  if(delay){handle=setTimeout(()=>{handle=null;schedule()},delay);return;}
  const run=()=>{handle=null;if(busy()){schedule(120);return;}loadNext();};
  if(typeof requestIdleCallback==='function')handle=requestIdleCallback(run,{timeout:240});
  else handle=setTimeout(run,16);
 }"""
b=""" // drawTracks() also runs on initial Home while its journey section is hidden.
 // Only an actually visible training route gets priority; leaving it restores
 // idle scheduling. Count one bounded local script per timer, never a tight loop.
 function waitingRoute(){
  try{return typeof screen==='string'&&['clinicalsections','lab','track'].includes(screen)&&
    document.getElementById(screen)?.hidden===false;}catch(_){return false;}
 }
 function cancelScheduled(){
  if(handle===null)return;
  if(handleKind==='idle'&&typeof cancelIdleCallback==='function')cancelIdleCallback(handle);
  else clearTimeout(handle);
  handle=null;handleKind=null;
 }
 function schedule(delay=0){
  if(window.ptReviewedStatus==='ready'||window.ptReviewedStatus==='error'||active)return;
  if(handle!==null)return;
  if(delay){handleKind='timer';handle=setTimeout(()=>{handle=null;handleKind=null;schedule()},delay);return;}
  const run=()=>{handle=null;handleKind=null;if(busy()){schedule(waitingRoute()?80:120);return;}if(waitingRoute())window.ptReviewedMetrics.priorityChunks++;loadNext();};
  if(waitingRoute()){handleKind='timer';handle=setTimeout(run,4);}
  else if(typeof requestIdleCallback==='function'){handleKind='idle';handle=requestIdleCallback(run,{timeout:240});}
  else{handleKind='timer';handle=setTimeout(run,16);}
 }"""
once(a,b)
once("retried=false;schedule(16);","retried=false;schedule(waitingRoute()?0:16);")
once("window.ptReviewedRequest=()=>schedule();","""window.ptReviewedRequest=()=>{
  if(window.ptReviewedStatus==='ready'||window.ptReviewedStatus==='error')return;
  // Navigation may call drawClinical before show() assigns the new screen.
  // Check on the next task, then replace any queued background idle handle.
  if(requestCheck!==null)return;
  requestCheck=setTimeout(()=>{
   requestCheck=null;
   if(waitingRoute()&&!active){cancelScheduled();schedule();}
   else schedule();
  },0);
 };""")
p.write_text(s)
print('patched reviewed loader priority, source',source_sha,'output',hashlib.sha256(p.read_bytes()).hexdigest())
