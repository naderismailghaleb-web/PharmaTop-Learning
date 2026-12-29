"""Read-only navigation smoke test on freshly installed isolated emulator."""
import os,re,subprocess,time,xml.etree.ElementTree as ET
from pathlib import Path
qa=Path(os.environ["RUNNER_TEMP"])/"pt-qa"
qa.mkdir(exist_ok=True)
def adb(*args,timeout=40):
 return subprocess.check_output(["adb",*args],text=True,stderr=subprocess.STDOUT,timeout=timeout)
def hierarchy():
 adb("shell","uiautomator","dump","--compressed","/sdcard/pt-qa.xml",timeout=40)
 raw=adb("exec-out","cat","/sdcard/pt-qa.xml")
 return ET.fromstring(raw)
def find(term):
 for _ in range(9):
  try:
   root=hierarchy()
   for n in root.iter("node"):
    a=n.attrib
    if term in a.get("text","") or term in a.get("content-desc",""):
     xy=list(map(int,re.findall(r"\d+",a.get("bounds",""))))
     if len(xy)==4 and xy[2]>xy[0] and xy[3]>xy[1]:return ((xy[0]+xy[2])//2,(xy[1]+xy[3])//2)
  except Exception as e:
   if "device" in str(e).lower() and "not found" in str(e).lower():raise
  time.sleep(.9)
 raise RuntimeError("Missing visible UI: "+term)
def tap(term):
 x,y=find(term);adb("shell","input","tap",str(x),str(y));time.sleep(1.0)
def check(term):find(term);print("PASS:",term,flush=True)
adb("shell","am","start","-n","co.pharmatop.learning/.MainActivity")
time.sleep(7)
check("ميدان فارمي")
tap("ادخل الميدان")
check("التدريب والتحديات")
tap("التدريب والتحديات")
check("فك شفرة الروشتات")
tap("فك شفرة الروشتات")
check("عرض الوصفات التدريبية")
tap("الرئيسية");check("ادخل الميدان")
print("PASS ADB navigation on actual signed APK",flush=True)
