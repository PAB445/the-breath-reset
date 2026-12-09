#!/usr/bin/env python3
"""Replace original Box Breathing music with a quiet continuous pad.
Keep the original encoded video and phase-cue sounds/timing. No voiceover.
"""
from pathlib import Path
import subprocess, wave, json
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'output/box-breathing'
SR=44100

def cue(name):
 if name=='hold':
  t=np.arange(int(1.6*SR))/SR
  # Approved option 2: identical synthesis and level to the soft-bowl preview.
  envelope=(1-np.exp(-t/.08))*np.exp(-t/.65)*np.clip((1.6-t)/.2,0,1)
  out=(np.sin(2*np.pi*220*t)+.18*np.sin(2*np.pi*440*t)+.06*np.sin(2*np.pi*660*t))*envelope
  out*=0.008157004761030052/np.sqrt(np.mean(out*out))
  if max(abs(out))>.045:out*=.045/max(abs(out))
  return out
 # Real breath takes already used by the Coherent/Extended Exhale videos.
 # Resampling continuous air avoids phase-vocoder/overlap-add repetition artifacts.
 # These are unvoiced breaths: the small downward spectral shift softens the air.
 from scipy.signal import resample_poly
 from math import gcd
 source=ROOT/'assets/social/instagram/practices/coherent/breathing_sounds.m4a'
 begin,end={'inhale':(.10,3.00),'exhale':(4.20,8.00)}[name]
 raw=subprocess.check_output(['ffmpeg','-v','error','-ss',str(begin),'-t',str(end-begin),'-i',str(source),
  '-af','highpass=f=100,lowpass=f=5500', '-ar',str(SR),'-ac','1','-f','f32le','-'])
 original=np.frombuffer(raw,np.float32).astype(float)
 target=4*SR; divisor=gcd(target,len(original))
 out=resample_poly(original,target//divisor,len(original)//divisor)
 assert len(out)==target
 # Gentle edges, no synthetic oscillator, echo or metallic overtones.
 attack=int(.15*SR);release=int(.3*SR)
 out[:attack]*=np.sin(np.linspace(0,np.pi/2,attack))**2
 out[-release:]*=np.cos(np.linspace(0,np.pi/2,release))**2
 target_rms={'inhale':.008,'exhale':.006}[name]
 out*=target_rms/np.sqrt(np.mean(out*out))
 if max(abs(out))>.065:out*=.065/max(abs(out))
 return out

def render(filename,duration,start,cycles):
 t=np.arange(duration*SR)/SR
 # Stable consonant tones, gently shaped. No detuned throbbing or pitch sweeps.
 bed=np.zeros(len(t))
 for freq,gain,phase in [(130.8128,.024,0),(196.0,.012,.7),(261.6256,.006,1.2),(329.6276,.0025,.3)]:
  envelope=.94+.06*np.sin(2*np.pi*t/53+phase)
  bed+=gain*envelope*np.sin(2*np.pi*freq*t+phase)
 fade=np.sin(np.clip(t/5,0,1)*np.pi/2)**2
 fade*=np.sin(np.clip((duration-t)/7,0,1)*np.pi/2)**2
 mix=bed*fade
 cues={name:cue(name) for name in ['inhale','exhale','hold']}
 for k in range(cycles*4):
  name=['inhale','hold','exhale','hold'][k%4]
  c=cues[name]; i=round((start+k*4)*SR)
  mix[i:i+len(c)]+=c
 assert np.max(np.abs(mix))<.3
 wav=OUT/(Path(filename).stem+'-calm-audio.wav')
 with wave.open(str(wav),'w') as w:
  w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR)
  w.writeframes((np.column_stack((mix,mix))*32767).astype(np.int16).tobytes())
 src=OUT/filename
 backup=OUT/'previous-music'/filename
 backup.parent.mkdir(exist_ok=True)
 if not backup.exists():
  import shutil
  shutil.copy2(src,backup)
 temp=OUT/('calm-'+filename)
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(src),'-i',str(wav),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(duration),'-movflags','+faststart',str(temp)],check=True)
 # Bit-identical encoded visuals, including every timing instruction and card.
 def video_hash(p):
  return subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:v','-c','copy','-f','hash','-hash','sha256','-']).decode().strip()
 assert video_hash(src)==video_hash(temp)
 temp.replace(src)
 subprocess.run(['ffmpeg','-v','error','-i',str(src),'-f','null','-'],check=True)
 print(filename, 'verified; unchanged video; peak',round(float(max(abs(mix))),4),flush=True)

if __name__=='__main__':
 render('box-breathing-instagram-reel.mp4',90,5,5)
 render('box-breathing-youtube-5min.mp4',300,6,18)
