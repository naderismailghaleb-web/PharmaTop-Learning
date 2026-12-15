#!/usr/bin/env python3
"""Apply the code-82 test overlay to the untouched code-81 source archive."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
assets=root/"app/src/main/assets"
def change(path,old,new):
    text=path.read_text(encoding="utf-8")
    if text.count(old)!=1:
        raise SystemExit(f"Unexpected base in {path.name}: expected exactly one match")
    path.write_text(text.replace(old,new),encoding="utf-8")
change(root/"app/build.gradle","versionCode 81","versionCode 82")
change(root/"app/build.gradle","versionName '1.1.1'","versionName '1.1.2'")
(assets/"offline-sync-config.js").write_text("'use strict';\n// Scoped verified-key replay. Unverified events remain queued.\nconst PT_OFFLINE_SYNC_ENABLED=true;\n",encoding="utf-8")
(assets/"trial-access-config.js").write_text("'use strict';\n// Rx Decoder remains Plus-only.\nwindow.PT_FREE_RX_TRIAL=false;\n",encoding="utf-8")
change(assets/"offline-sync.js","if(s.pending&&!s.enabled)count.textContent+=","if(s.pending&&s.enabled)count.textContent+=' يعتمد الخادم المحتوى المطابق فقط، وتبقى الإجابات الأخرى محفوظة.';\n  if(s.pending&&!s.enabled)count.textContent+=")
change(assets/"offline-sync.js","if(root.ptPaintLocalHearts)root.ptPaintLocalHearts();if(client.status().pending","if(root.ptPaintLocalHearts)root.ptPaintLocalHearts();root.ptArenaRefreshXP?.();if(client.status().pending")
change(assets/"arena.js","starts:typeof raw.starts==='string'?raw.starts:''};}","starts:typeof raw.starts==='string'?raw.starts:'',previous:previousResult(raw.previous)};}\nfunction previousResult(p){if(!p||!Number.isSafeInteger(p.rank)||p.rank<1||p.rank>30||!Number.isSafeInteger(p.xp)||p.xp<0||!Number.isInteger(p.league)||p.league<1||p.league>10||!Number.isInteger(p.next_league)||p.next_league<1||p.next_league>10)return null;return {rank:p.rank,xp:p.xp,league:p.league,next_league:p.next_league};}")
change(assets/"arena.js","const mine=data.rows.find(r=>r.own);","if(data.previous){const p=data.previous;const outcome=p.next_league>p.league?'ترقية':p.next_league<p.league?'هبوط':'ثبات في الدوري';el('arenaPeriod').textContent+=' · الجولة السابقة: المركز '+p.rank+'، '+p.xp+' XP · '+outcome;}\nconst mine=data.rows.find(r=>r.own);")
change(assets/"arena.js","root.ptArenaOpen=()=>","root.ptArenaRefreshXP=()=>{lastFetch=0;if(!el('arena').hidden&&uid&&!cached&&!pending)ask('arena');};\nroot.ptArenaOpen=()=>")
change(root/"app/src/main/java/co/pharmatop/learning/PharmaAuth.java","if(data.optBoolean(\"accepted\",false)&&m.optBoolean(\"lastBatch\",false)&&acknowledged!=null&&acknowledged.length()==events.length()){","if(data.optBoolean(\"accepted\",false)&&m.optBoolean(\"lastBatch\",false)&&acknowledged!=null&&acknowledged.length()==events.length()&&(!data.has(\"progress\")||!data.has(\"mastered\"))){")
change(root/"tests/v097-rx-free-trial.test.cjs","/PT_FREE_RX_TRIAL=true/","/PT_FREE_RX_TRIAL=false/")
change(root/"tests/v097-rx-free-trial.test.cjs","/PT_OFFLINE_SYNC_ENABLED=false/","/PT_OFFLINE_SYNC_ENABLED=true/")
change(root/"tests/v097-rx-free-trial.test.cjs","/لا تُحتسب XP/","/دون نقاط XP/")
change(root/"tests/v097-rx-free-trial.test.cjs","/لم تُضف صور/","/لا توجد وصفات متاحة/")
print("Code-82 overlay applied to code-81 source; scope: verified replay and arena readback.")
