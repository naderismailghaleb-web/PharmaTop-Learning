from pathlib import Path
import re,sys
p=Path(sys.argv[1])/'app/src/main/java/co/pharmatop/learning/PharmyAudio.java'
s=p.read_text()
# Actual native136 log: stored-muted relaunch only prepared buffers on re-enable;
# SoundPool took >3 seconds, then 160ms short-cue pending guard expired.
# Warm buffers on launch even if muted; play() still gates on enabled/paused.
pat=r'\bif\s*\(\s*(?:enabled\s*\|\|\s*!known|!known\s*\|\|\s*enabled)\s*\)\s*(?:\{\s*prepare\s*\(\s*\)\s*;\s*\}|prepare\s*\(\s*\)\s*;)'
hits=list(re.finditer(pat,s));assert len(hits)==1,('unexpected constructor warmup',len(hits))
s=re.sub(pat,'prepare();',s,count=1)
assert 'enabled' in s and 'greeted' in s and 'pending' in s
p.write_text(s)
print('AUDIO_WARMUP_PATCH: preload existing buffers even when known muted; existing play guard, pending expiry, lifecycle unchanged')
