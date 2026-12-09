from pathlib import Path
import sys,wave,subprocess
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from soften_box_music import cue,SR
OUT=Path(__file__).resolve().parent.parent/'output/box-breathing/hold-options'
t=np.arange(int(1.6*SR))/SR

def shape(x,decay,attack=.025):
 return x*(1-np.exp(-t/attack))*np.exp(-t/decay)*np.clip((1.6-t)/.2,0,1)
# Distinct alternatives, all intentionally rounded and free of sharp attacks.
sounds={
 '1-warm-wood':shape(np.sin(2*np.pi*240*t)+.35*np.sin(2*np.pi*389*t),.16,.012),
 '2-soft-bowl':shape(np.sin(2*np.pi*220*t)+.18*np.sin(2*np.pi*440*t)+.06*np.sin(2*np.pi*660*t),.65,.08),
 '3-airy-hush':None,
 '4-two-note-chime':None,
}
rng=np.random.default_rng(52)
noise=rng.normal(0,1,len(t))
from scipy.signal import butter,sosfilt
noise=sosfilt(butter(3,[500,2200],btype='bandpass',fs=SR,output='sos'),noise)
sounds['3-airy-hush']=noise*np.sin(np.pi*np.clip(t/1.3,0,1))**2*(t<1.3)
a=shape(np.sin(2*np.pi*329.63*t),.32,.04)
u=np.maximum(0,t-.42)
b=np.sin(2*np.pi*261.63*u)*(1-np.exp(-u/.04))*np.exp(-u/.4)*(t>=.42)
sounds['4-two-note-chime']=a+.8*b
# Match RMS over the cue window to the current cue; limit transient peaks.
reference=cue('hold');level=np.sqrt(np.mean(reference**2))
for name,s in sounds.items():
 s=s*level/np.sqrt(np.mean(s*s))
 if max(abs(s))>.045:s*=.045/max(abs(s))
 sounds[name]=s

def write(name,x):
 p=OUT/(name+'.wav')
 with wave.open(str(p),'w') as w:
  w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR)
  w.writeframes((np.column_stack([x,x])*32767).astype(np.int16).tobytes())
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(p),'-c:a','libmp3lame','-q:a','2',str(p.with_suffix('.mp3'))],check=True)
for name,s in sounds.items():
 # Six seconds: natural inhale for four seconds, followed by the proposed hold cue.
 x=np.zeros(6*SR);x[:4*SR]=cue('inhale');x[4*SR:4*SR+len(s)]=s
 tt=np.arange(len(x))/SR
 bed=.024*np.sin(2*np.pi*130.8128*tt)+.012*np.sin(2*np.pi*196*tt+.7)+.006*np.sin(2*np.pi*261.6256*tt+1.2)
 fade=np.minimum(tt/.4,1)*np.minimum((6-tt)/.5,1)
 write(name,(x+bed)*fade)
print('Four previews saved; no video files changed.')
