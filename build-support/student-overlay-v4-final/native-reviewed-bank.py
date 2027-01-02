"""Network-disabled Android physical smoke for reviewed graded items.
No real user data. Seed only synthetic mastery so the new append-only question
becomes the next unlocked item, then all navigation and choice input via ADB."""
import sys,time,json
from pathlib import Path
SRC=Path(sys.argv[2]);source=SRC.read_text()
marker='seq=0;sock=None'
assert source.count(marker)==1
exec(source.split(marker)[0],globals(),globals())
seq=0;sock=None

def enter_exact(selector,value):
 click(selector)
 old=js("document.querySelector("+json.dumps(selector)+").value") or ''
 if old:
  adb('shell','input','keyevent','123')
  adb('shell','input','keyevent',*(['67']*len(old)))
  wait(lambda:js("document.querySelector("+json.dumps(selector)+").value")=='' ,'physical field clear',10)
 adb('shell','input','text',value)
 wait(lambda:js("document.querySelector("+json.dumps(selector)+").value")==value,'physical input',12)

def login():
 if not visible('#loginEmail'):
  click('#ptNavMore');click('#ptMoreAccount')
 enter_exact('#loginEmail','fixture@example.invalid');enter_exact('#loginPassword','FixtureTest12345')
 if b'mInputShown=true' in adb('shell','dumpsys','input_method'):
  adb('shell','input','keyevent','4');time.sleep(.5)
 click('#emailLogin')
 wait(lambda:bool(js('window.ptAccountUid')),'synthetic signed-in',40)
 wait(lambda:js('window.ptOffline.owner()===learningUid&&!!learningUid'),'UID-scoped offline journal',30)

def check_track(tid,prefix,name,attribution=False):
 global web_bounds
 t=json.dumps(tid); p=json.dumps(prefix)
 # This is an isolated synthetic user's progress fixture; no JS navigation or answer injection.
 fixture=js(f"""(()=>{{let t=ptChallengeHub.views.find(x=>x.id==={t});let j=t.lessons.findIndex(l=>l.q[0].canonical_id?.startsWith({p}));
 if(j<0||window.ptOffline.owner()!==learningUid)return null;
 syncProgress(cloudProgress,t.lessons.slice(0,j).map(l=>l.id),learningUid);
 localStorage.setItem('pt-arena-joined:'+learningUid,'yes');return {{lid:t.lessons[j].id,canonical:t.lessons[j].q[0].canonical_id,index:j}}}})()""")
 assert fixture and fixture['index']>=0,'reviewed target missing'
 # Practice cards are in the actual More > Training and Challenges Lab route,
 # not the hidden Lab section when the Learning Journey field is visible.
 if js("screen==='finish'") and visible('#home'):click('#home')
 click('#ptNavMore');click('#ptMoreLab')
 wait(lambda:visible('#lab') and js("screen==='lab'"),'physical lab route',30)
 wait(lambda:js("!document.documentElement.hasAttribute('data-pt-native-transfer')&&!document.querySelector('.pt-route-slot-flight,.pt-farmy-flight')"),'native route settled',20)
 idx=wait(lambda:js("Array.from(document.querySelector('#lab #ptJourneyPracticeTracks').children).flatMap((x,i)=>((x.querySelector('strong')?.textContent||'').trim()==="+json.dumps(name)+")?[i+1]:[])[0]||0") or None,'practice card',30)
 sel='#lab #ptJourneyPracticeTracks .trackCard:nth-child('+str(idx)+')'
 # UI scroll only; user-facing click and answer still use physical ADB taps.
 js("document.querySelector("+json.dumps(sel)+").scrollIntoView({block:'center',behavior:'instant'});true");time.sleep(.3)
 click(sel)
 wait(lambda:visible('#playChallenge'),'graded track control',25);click('#playChallenge')
 wait(lambda:visible('#options .option'),'graded answers',30)
 actual=js("({lid:lesson.id,canonical:lesson.q[0].canonical_id,correct:lesson.q[0].answer,order:ptGradedDisplayOrder(track,lesson,0,attemptId,learningUid)})")
 assert actual['lid']==fixture['lid'] and actual['canonical']==fixture['canonical'],'wrong graded question opened'
 assert sorted(actual['order'])==list(range(len(actual['order']))),'invalid canonical mapping'
 slot=actual['order'].index(actual['correct'])
 click('#options .option:nth-child('+str(slot+1)+')')
 wait(lambda:visible('#feedback'),'graded feedback',20)
 if attribution:
  wait(lambda:'Courtesy of the U.S. National Library of Medicine' in text('#feedback'),'source attribution',20)
 evt=wait(lambda:js("window.ptOffline.batch(20).find(e=>e.lessonId==="+json.dumps(actual['lid'])+"&&e.questionIndex===0)||null"),'offline graded event',20)
 assert evt['option']==actual['correct'] and evt['contentVersion']=='2026-12-14.1','canonical grade/sync mismatch'
 assert visible('#next'),'next control missing'
 click('#next')
 # One-question challenge alias must award standard perfect-lesson XP and not expose private review catalog.
 wait(lambda:visible('#result') and '50 XP' in text('#result') and not visible('#options .option'),'perfect lesson 50 XP result',25)
 assert not js("!!document.querySelector('script[src*=draft-catalog]')"),'private catalog route'
 snap(tid);print('NATIVE_REVIEWED_GRADED_PASS',tid,flush=True)

try:
 assert adb('shell','settings','get','global','airplane_mode_on').decode().strip()=='1'
 adb('shell','am','force-stop',pkg);adb('shell','pm','clear',pkg)
 t=time.monotonic();adb('shell','am','start','-n',pkg+'/.MainActivity')
 web_bounds=wait(native_ready,'native welcome dismissed',90)
 sock=wait(connect,'actual account WebView',90)
 wait(lambda:visible('#ptNavHome'),'home',60)
 print('NATIVE_FIRST_HOME_SECONDS',round(time.monotonic()-t,2),flush=True)
 login()
 if js("window.ptReviewedStatus") not in (None,'ready'):
  click('#ptNavField')
  wait(lambda:js("window.ptReviewedStatus==='ready'") or 'جارٍ تجهيز' in js("document.body.innerText"),'intentional first route loading state',20)
 wait(lambda:js("window.ptReviewedStatus==='ready'"),'deferred reviewed content readiness',75)
 print('NATIVE_REVIEWED_LOAD_METRICS',js('window.ptReviewedMetrics'),flush=True)
 check_track('challenge-terms','pt-mesh2027-','المصطلحات الطبية',True)
 check_track('challenge-calculation-practice','pt-advanced-lab-','الحسابات الصيدلانية')
 (out/'native-reviewed-result.json').write_text(json.dumps({'success':True,'synthetic':True,'checks':['reviewed_mesh_grade','reviewed_math_grade','canonical_option','offline_event','nlm_attribution','no_draft_catalog']}))
except BaseException:
 snap('reviewed-grade-failure');raise
finally:
 if sock:
  try:sock.close()
  except Exception:pass
 try:adb('forward','--remove','tcp:9229')
 except Exception:pass
