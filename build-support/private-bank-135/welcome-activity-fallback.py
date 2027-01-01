from pathlib import Path
import re,sys
p=Path(sys.argv[1])/'app/src/main/java/co/pharmatop/learning/MainActivity.java'
s=p.read_text()
marker=list(re.finditer(r'\bframe\s*\.\s*addView\s*\(\s*welcome\s*,[^;]+;',s))
assert len(marker)==1,len(marker)
j=marker[0].end()
s=s[:j]+' scheduleVisibleWelcomeCue(welcome,welcomeFarm);'+s[j:]
method=r"""
    // Fallback for an attached welcome whose onPreDraw listener was skipped
    // by startup compositor scheduling. The audio engine's onWave is idempotent;
    // this never plays a second cue or plays after the welcome is dismissed.
    private void scheduleVisibleWelcomeCue(final android.view.View presentation, final PharmyWelcomeView mascot){
        if(presentation==null || mascot==null || mascot.reduced || uiAudio==null)return;
        final long deadline=android.os.SystemClock.uptimeMillis()+4500;
        frame.postDelayed(new Runnable(){
            @Override public void run(){
                if(welcome!=presentation || welcomeFarm!=mascot || welcomeSkip || mascot.reduced || isFinishing() || isDestroyed())return;
                if(android.os.SystemClock.uptimeMillis()>deadline)return;
                if(presentation.isAttachedToWindow() && presentation.isShown()
                    && presentation.getWindowVisibility()==android.view.View.VISIBLE
                    && mascot.isShown() && mascot.getWidth()>0 && mascot.getHeight()>0
                    && hasWindowFocus()){
                    onPharmyWave();
                    return;
                }
                frame.postDelayed(this,150);
            }
        },1120);
    }
"""
assert 'private void scheduleVisibleWelcomeCue' not in s
i=s.rfind('}');assert i>0;p.write_text(s[:i]+method+s[i:])
print('WELCOME_ACTIVITY_FALLBACK: same visible attached presentation, 1120ms, 4500ms expiry, focused, idempotent')
