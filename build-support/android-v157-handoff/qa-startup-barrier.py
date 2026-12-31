#!/usr/bin/env python3
"""Precisely patch only the isolated v157 physical native journey/motion QA."""
import sys
from pathlib import Path
journey,motion=map(Path,sys.argv[1:3])
def once(s,a,b):
 assert s.count(a)==1, ('Unexpected exact QA anchor',s.count(a),a)
 return s.replace(a,b,1)
def barrier(kind):
 return f''' def handoff_trace():
  # Filter the current process; the workflow also clears logcat before start.
  pid=adb('shell','pidof',pkg).decode().strip().split()
  assert len(pid)==1,('expected one app main process',pid)
  trace=adb('logcat','-d','--pid='+pid[0],'-v','brief','-s','PTPharmyHandoff:I','*:S').decode(errors='replace')
  (out/'v157-{kind}-handoff-log.txt').write_text(trace)
  return trace
 def released():
  log=handoff_trace()
  expected=('target-ready','held','welcome-fade-start','welcome-fade-complete','landing-held','released')
  messages=[line.rsplit(': ',1)[-1].strip() for line in log.splitlines()]
  if not all(x in messages for x in expected):return False
  assert all(messages.count(x)==1 for x in expected),messages
  assert [messages.index(x) for x in expected]==sorted(messages.index(x) for x in expected),messages
  return log
 # Frame-paced transfer can take longer than nominal 1700 ms on software
 # emulators. Require native compositor release, not an arbitrary sleep.
 wait(released,'native flight + fade + landing released',75)
 wait(lambda:js("!document.documentElement.hasAttribute('data-pt-native-transfer')"),'WebView native transfer state cleared',12)
 web_bounds=wait(native_ready,'post-release physical WebView bounds',15)
'''
s=journey.read_text()
s=once(s," adb('shell','am','start','-n',pkg+'/.MainActivity')\n web_bounds=wait(native_ready,'cold welcome completed',90)",""" # Fresh log buffer on isolated network-disabled QA emulator only.
 adb('logcat','-c')
 adb('shell','am','start','-n',pkg+'/.MainActivity')
 web_bounds=wait(native_ready,'cold WebView present',90)""")
s=once(s," wait(lambda:visible('#ptNavHome'),'home ready',75)\n time.sleep(3)\n click('#ptNavMore');click('#ptMoreAccount')", " wait(lambda:visible('#ptNavHome'),'home DOM ready',75)\n"+barrier('journey')+" click('#ptNavMore');click('#ptMoreAccount')")
m=motion.read_text()
m=once(m," time.sleep(1.2)\n assert not visible('#ptWelcomeContinue'), 'first welcome Continue absent'",barrier('motion')+" assert not visible('#ptWelcomeContinue'), 'first welcome Continue absent'")
# Existing old-class check cannot await new route-slot compositor. Keep existing
# requirement and also wait for actual new flight to complete before reading data.
m=once(m,"  wait(lambda:not js(\"!!document.querySelector('.pt-farmy-flight[data-motion-kind=tab]')\"),'flight settled '+screen,15)","""  wait(lambda:not js("!!document.querySelector('.pt-farmy-flight[data-motion-kind=tab],.pt-route-slot-flight')"),'flight settled '+screen,15)""")
for p,body in [(journey,s),(motion,m)]:compile(body,str(p),'exec')
for p,body in [(journey,s),(motion,m)]:p.write_text(body)
print('Applied v157 real physical journey/motion native-release barriers and current route-flight selector. No app or grading changes.')
