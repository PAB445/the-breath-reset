#!/usr/bin/env python3
"""Original two-minute audio-first Box Breathing film, 24s + 5x16s + 16s.
Uses generated voice clips from make_box_signature_voice.py. No borrowed media.
"""
from pathlib import Path
import math,json,subprocess,wave,os
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'output/box-breathing-signature'; OUT.mkdir(exist_ok=True)
W,H,FPS,SR=1920,1080,30,48000
FONTS=ROOT/'breathing-reel/fonts'
@lru_cache(None)
def font(n,s):
 f=ImageFont.truetype(str(FONTS/n),s)
 if n=='Manrope.ttf':f.set_variation_by_axes([500])
 return f
SER=lambda s:font('InstrumentSerif-Regular.ttf',s)
ITAL=lambda s:font('InstrumentSerif-Italic.ttf',s)
SANS=lambda s:font('Manrope.ttf',s)
OFF=(228,231,221); SAGE=(160,187,172); MUTED=(134,151,145)
# A quiet, original field of colour. No footage, visual cuts, or floating particles.
yy,xx=np.mgrid[0:H,0:W]
g=np.exp(-(((xx-960)/760)**2+((yy-570)/600)**2)*2)
horizon=np.exp(-(((xx-250)/1000)**2+((yy-1050)/300)**2)*2)
base=np.zeros((H,W,3),float)
for k,(low,add) in enumerate(zip((9,17,20),(17,21,17))):base[:,:,k]=low+g*add+horizon*(8,8,4)[k]
noise=np.random.default_rng(24).normal(0,.38,(H,W))
BASE=Image.fromarray(np.clip(base+noise[:,:,None],0,255).astype('uint8')).convert('RGBA')

def text(d,xy,t,f,fill=OFF,anchor='mm'):
 assert d.textlength(t,font=f)<W-200,t
 d.text(xy,t,font=f,fill=fill,anchor=anchor)

@lru_cache(41)
def glow_sprite(level):
 amp=level/40;radius=int(110+50*amp)
 glow=Image.new('RGBA',(768,768));gd=ImageDraw.Draw(glow)
 gd.ellipse((384-radius,384-radius,384+radius,384+radius),fill=(126,166,149,45+int(20*amp)))
 return glow.filter(ImageFilter.GaussianBlur(65))

def frame(t):
 im=BASE.copy(); d=ImageDraw.Draw(im)
 text(d,(120,92),'THE BREATH RESET',SANS(22),MUTED,'lm')
 text(d,(1800,92),'BOX BREATHING  /  02:00',SANS(22),MUTED,'rm')
 if t<24:
  text(d,(960,300),'A moment to return.',SER(88))
  text(d,(960,405),'Box breathing · guided by sound',SANS(26),SAGE)
  # Same four-sided motif prepares the eye for the practice.
  d.rounded_rectangle((864,495,1056,687),radius=6,outline=(82,111,101),width=2)
  d.ellipse((950,581,970,601),fill=SAGE)
  if t<5.4: lines=['Sit comfortably.','Let your shoulders soften.']
  elif t<11.2: lines=['Close your eyes if you like.',"I'll guide each breath."]
  elif t<17: lines=['Keep it gentle.','If uncomfortable, breathe normally.']
  else: lines=['In · hold · out · pause. Four seconds each.','Let your breath out softly.']
  for i,s in enumerate(lines):text(d,(960,800+i*51),s,SANS(32),OFF if i==0 else MUTED)
 elif t<104:
  u=(t-24)%16; ph=int(u//4); p=(u%4)/4
  s=.5-.5*math.cos(math.pi*p)
  amp=[s,1,1-s,0][ph]
  # Breathing light expands on inhale, stays still on holds, and releases on exhale.
  im.alpha_composite(glow_sprite(round(amp*40)),(960-384,530-384))
  d=ImageDraw.Draw(im)
  text(d,(960,240),'Stay with this breath.',ITAL(48),MUTED)
  pts=[(735,755),(735,305),(1185,305),(1185,755)]
  d.line(pts+[pts[0]],fill=(58,81,75),width=2)
  a,b=pts[ph],pts[(ph+1)%4]
  point=(a[0]+(b[0]-a[0])*p,a[1]+(b[1]-a[1])*p)
  d.line([a,point],fill=SAGE,width=3)
  x,y=point
  d.ellipse((x-7,y-7,x+7,y+7),fill=(202,220,205))
  label=['Breathe in','Hold softly','Breathe out','Pause'][ph]
  text(d,(960,510),label,SER(70))
  text(d,(960,581),'4 seconds',SANS(23),MUTED)
  for i in range(4):
   x=912+i*32
   d.ellipse((x-4,643,x+4,651),fill=SAGE if i<=int(p*4) else (60,80,74))
  text(d,(960,865),'Easy breath. Soft shoulders.',SANS(26),MUTED)
 else:
  text(d,(960,465),'Take your time.',ITAL(92),OFF)
  lines=['Let your breath find its own rhythm.','Notice how you feel.']
  for i,s in enumerate(lines):text(d,(960,610+i*53),s,SANS(30),SAGE if i==0 else MUTED)
 text(d,(960,1004),'Nothing to force. Nowhere else to be.',SANS(21),MUTED)
 return im.convert('RGB')

EVENTS=[(.8,'settle'),(5.4,'eyes'),(11.2,'comfort'),(17,'pattern')]
for c in range(5):
 for k,name in enumerate(['in','hold','out','pause']):EVENTS.append((24+c*16+k*4,name))
EVENTS += [(104,'return'),(110,'notice'),(116,'end')]

def sound():
 n=120*SR; tt=np.arange(n)/SR
 # Slow, consonant pad; no beat, sudden bells, or stereo-dependent instructions.
 bed=np.zeros(n)
 for f,gain in [(130.8128,.007),(196.0,.004),(261.6256,.002)]:
  bed+=gain*np.sin(2*np.pi*f*tt+.12*np.sin(2*np.pi*.035*tt))*(.92+.08*np.sin(2*np.pi*.027*tt))
 bed*=np.minimum(tt/3,1)*np.minimum((120-tt)/5,1)
 voice=np.zeros(n); meta=[]
 for at,name in EVENTS:
  raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(OUT/'voice'/f'{name}.mp3'),'-af','highpass=f=85,lowpass=f=9500','-ar',str(SR),'-ac','1','-f','f32le','-'])
  clip=np.frombuffer(raw,np.float32).astype(float)
  active=np.where(np.abs(clip)>.002)[0]
  clip=clip[max(0,active[0]-int(.025*SR)):min(len(clip),active[-1]+int(.12*SR))]
  clip*=.48/max(abs(clip))
  # Tiny edge ramps prevent edits clicking without softening consonants.
  edge=int(.008*SR);clip[:edge]*=np.linspace(0,1,edge);clip[-edge:]*=np.linspace(1,0,edge)
  if name in ['in','hold','out','pause']:assert len(clip)/SR<2.5
  start=int(at*SR); voice[start:start+len(clip)]+=clip
  meta.append({'start':at,'end':at+len(clip)/SR,'cue':name})
 for prev,nxt in zip(meta,meta[1:]):assert prev['end']<=nxt['start'],(prev,nxt)
 mix=voice+bed
 assert max(abs(mix))<.95
 with wave.open(str(OUT/'master.wav'),'w') as w:
  w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR)
  w.writeframes((np.column_stack([mix,mix])*32767).astype(np.int16).tobytes())
 (OUT/'timing.json').write_text(json.dumps(meta,indent=2))
 # Exact transcript follows the spoken timing, including every practice cue.
 words=json.loads((OUT/'voice/script.json').read_text())
 def stamp(t):
  ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
 (OUT/'box-breathing.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(e["start"])} --> {stamp(e["end"])}\n{words[e["cue"]]}' for i,e in enumerate(meta))+'\n')

def render():
 sound()
 path=OUT/'box-breathing-a-moment-to-return.mp4'
 writer=imageio_ffmpeg.write_frames(str(path),(W,H),fps=FPS,codec='libx264',pix_fmt_in='rgb24',pix_fmt_out='yuv420p',macro_block_size=1,audio_path=str(OUT/'master.wav'),audio_codec='aac',output_params=['-crf','18','-preset','fast','-b:a','192k','-movflags','+faststart'],ffmpeg_log_level='error')
 writer.send(None)
 # All visuals and voice events share one exact timeline.
 for fi in range(120*FPS):
  t=fi/FPS
  writer.send(np.asarray(frame(t)).tobytes())
  if fi%600==0:print(f'{t:.0f}s / 120s',flush=True)
 writer.close()
 print(path,flush=True)
if __name__=='__main__':
 for t in [2,12,25,29,33,37,110]:frame(t).save(OUT/f'preview-{t}.jpg',quality=92)
 frame(2).save(OUT/'cover.png')
 if not os.getenv('STILLS_ONLY'):render()
