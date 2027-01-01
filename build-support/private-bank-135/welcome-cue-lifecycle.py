import re,sys
from pathlib import Path
root=Path(sys.argv[1])/'app/src/main/java/co/pharmatop/learning'
p=root/'PharmyWelcomeView.java';s=p.read_text()
# Remove the former narrow per-frame callback. Keep all drawing/poses unchanged.
matches=list(re.finditer(r'if\s*\(\s*!soundSent\b',s));assert len(matches)==1, len(matches)
start=matches[0].start(); brace=s.find('{',start);assert brace>=0
depth=0;end=None
for j in range(brace,len(s)):
 if s[j]=='{':depth+=1
 elif s[j]=='}':
  depth-=1
  if depth==0:end=j+1;break
assert end and 'onPharmyWave' in s[start:end]
s=s[:start]+s[end:]
insertion=r"""
    // The wave cue is owned by the visible welcome presentation, not a narrow
    // onDraw time window. A slow frame cannot silently miss its scheduled cue.
    private android.view.ViewTreeObserver.OnPreDrawListener cuePreDraw;
    private final Runnable welcomeCue = this::dispatchWelcomeCue;
    private void dispatchWelcomeCue(){
        if (soundSent || reduced || frozen || !isAttachedToWindow() || !isShown()
                || getWindowVisibility()!=android.view.View.VISIBLE) return;
        soundSent=true;
        android.content.Context c=getContext();
        while (!(c instanceof MainActivity) && c instanceof android.content.ContextWrapper) {
            android.content.Context n=((android.content.ContextWrapper)c).getBaseContext();
            if(n==c)break;
            c=n;
        }
        if(c instanceof MainActivity)((MainActivity)c).onPharmyWave();
    }
    @Override protected void onAttachedToWindow(){
        super.onAttachedToWindow();
        if(soundSent || reduced || frozen)return;
        cuePreDraw=()->{
            if(!isShown() || getWindowVisibility()!=android.view.View.VISIBLE || getWidth()<=0 || getHeight()<=0)return true;
            android.view.ViewTreeObserver v=getViewTreeObserver();
            if(v.isAlive() && cuePreDraw!=null)v.removeOnPreDrawListener(cuePreDraw);
            cuePreDraw=null;
            postDelayed(welcomeCue,1120);
            return true;
        };
        getViewTreeObserver().addOnPreDrawListener(cuePreDraw);
    }
    @Override protected void onDetachedFromWindow(){
        removeCallbacks(welcomeCue);
        android.view.ViewTreeObserver v=getViewTreeObserver();
        if(v.isAlive() && cuePreDraw!=null)v.removeOnPreDrawListener(cuePreDraw);
        cuePreDraw=null;
        super.onDetachedFromWindow();
    }
"""
assert s.count('onAttachedToWindow(')==0 and s.count('onDetachedFromWindow(')==0
i=s.rfind('}');assert i>0;s=s[:i]+insertion+s[i:];p.write_text(s)
# Do not replay the welcome cue for a recreated Activity.
p=root/'PharmyAudio.java';s=p.read_text();i=s.rfind('}');assert i>0
assert 'greeted' in s and 'suppressWelcome' not in s
s=s[:i]+'\n    void suppressWelcome(){greeted=true;}\n'+s[i:];p.write_text(s)
p=root/'MainActivity.java';s=p.read_text()
m=re.search(r'\bonCreate\s*\(\s*(?:android\.os\.)?Bundle\s+(\w+)\s*\)',s);assert m
param=m.group(1)
pattern=r'\buiAudio\s*=\s*new\s+PharmyAudio\s*\(\s*this\s*\)\s*;'
hits=list(re.finditer(pattern,s));assert len(hits)==1
j=hits[0].end();s=s[:j]+' if('+param+'!=null) uiAudio.suppressWelcome();'+s[j:];p.write_text(s)
print('WELCOME_CUE_LIFECYCLE_PATCH: first visible pre-draw, one-shot, cancel on detach, preserve reduced and muted, suppress activity recreation')
