#!/usr/bin/env python3
"""Box Breathing final exports. Reuses the original practice animation/audio.
Run python3 tmp/render_box_breathing.py; CARDS_ONLY=1 previews the cards.
Source time 16s starts an unobscured inhale; trim only whole 16s cycles.
"""
from pathlib import Path
import os, subprocess, json
import numpy as np
from PIL import Image, ImageDraw
import render_reel as r
import make_reel_cards as c

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'output/box-breathing'
OUT.mkdir(parents=True, exist_ok=True)
ENC = ['-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-ar','44100','-movflags','+faststart']

def run(args):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y'] + list(map(str,args)), check=True)

def cards(kind):
    portrait = kind == 'instagram'
    W,H = (1080,1920) if portrait else (1920,1080)
    L = r.make_layout(dict(W=W,H=H))
    base = Image.fromarray(r.build_base(L).astype(np.uint8)).convert('RGBA')
    def image():
        im = base.copy()
        logo = c.load_logo(110 if portrait else 80)
        im.alpha_composite(logo, (W//2-logo.width//2, 270 if portrait else 70))
        d = ImageDraw.Draw(im)
        d.text((W//2,440 if portrait else 205),'The Breath Reset',font=r.serif(46),fill=r.OFF,anchor='mm')
        r.brand_pillars(d,W//2,1690 if portrait else 980,'relax',22,4)
        return im,d
    def line(d,y,text,size=36,color=r.OFF,serif=False,italic=False):
        f = r.serif(size,italic) if serif else r.manrope(size,500)
        assert d.textlength(text,font=f) < W-120, text
        d.text((W//2,y),text,font=f,fill=color,anchor='mm')
    im,d=image()
    line(d,660 if portrait else 330,'BOX BREATHING',26,r.CLAY)
    line(d,790 if portrait else 430,'For when your mind feels',76 if portrait else 82,serif=True)
    line(d,885 if portrait else 525,'scattered',94,r.SAGE_T,True,True)
    line(d,1065 if portrait else 665,'Breathe in 4 · Hold 4',38)
    line(d,1130 if portrait else 725,'Breathe out 4 · Hold 4',38)
    line(d,1230 if portrait else 805,'Keep the breath and holds gentle.',28,r.MUTED)
    line(d,1340 if portrait else 875,'90-second reset' if portrait else '5-minute reset',30,r.MUTED)
    im.convert('RGB').save(OUT/f'{kind}-cover.png')
    im,d=image()
    line(d,650 if portrait else 330,'Before we begin',76,serif=True)
    rows = ['Sit comfortably. Soften your shoulders.',
            'Breathe gently through your nose if comfortable.',
            'Keep the holds soft. No straining.',
            'If uncomfortable or dizzy, breathe normally.']
    for i,text in enumerate(rows):
        line(d,(850 if portrait else 460)+i*(90 if portrait else 70),text,32 if portrait else 36,r.OFF if i<3 else r.MUTED)
    line(d,1340 if portrait else 815,'Follow the light. Begin with the next inhale.',30,r.SAGE_T)
    im.convert('RGB').save(OUT/f'{kind}-instructions.png')
    im,d=image()
    line(d,780 if portrait else 440,'Let your breath return to normal.',58 if portrait else 72,serif=True)
    line(d,880 if portrait else 545,'Notice how you feel.',60 if portrait else 72,r.SAGE_T,True,True)
    line(d,1130 if portrait else 745,'Save this for when you need a moment.',32,r.MUTED)
    im.convert('RGB').save(OUT/f'{kind}-end.png')
    # Replace the draft duration subtitle with a format-independent rhythm.
    overlay = Image.new('RGBA',(W,H))
    band = (0,201,W,260) if portrait else (0,108,W,160)
    overlay.paste(base.crop(band),band[:2])
    d=ImageDraw.Draw(overlay)
    d.text((W//2, L['sub_y']), 'In 4 · Hold 4 · Out 4 · Hold 4',font=r.manrope(L['sub_size'],400),fill=r.MUTED,anchor='ma')
    overlay.save(OUT/f'{kind}-overlay.png')

def render(kind):
    portrait = kind=='instagram'
    # 5 complete cycles for the Reel; 18 for YouTube. Total includes guidance.
    intro1,intro2,practice,end = (5,0,80,5) if portrait else (6,0,288,6)
    source = ROOT / ('assets/social/instagram/practices/box-breathing/reel.mp4' if portrait else 'assets/social/youtube/long/box-breathing/youtube.mp4')
    archived_source = OUT / 'original-social-assets' / source.relative_to(ROOT / 'assets/social')
    if archived_source.exists():
        source = archived_source
    segments=[]
    for name,dur in [('cover',intro1),('end',end)]:
        dst=OUT/f'.{kind}-{name}.mp4'
        run(['-loop','1','-framerate','30','-i',OUT/f'{kind}-{name}.png','-stream_loop','-1','-i',ROOT/'breathing-reel/audio/ambient-box-breathing.mp3','-af',f'volume=0.35,afade=t=in:d=0.6,afade=t=out:st={dur-0.7}:d=0.7','-t',dur,'-an']+ENC+[dst])
        segments.append(dst)
    body=OUT/f'.{kind}-practice.mp4'
    # One clean complete cycle, repeated without cutting a phase or showing source cards.
    cycle=OUT/f'.{kind}-cycle.mp4'
    run(['-ss','16','-i',source,'-i',OUT/f'{kind}-overlay.png','-filter_complex',
         '[0:v][1:v]overlay=0:0[v]', '-map','[v]','-an','-t',16]+ENC+[cycle])
    run(['-stream_loop',int(practice/16)-1,'-i',cycle,'-t',practice,'-c','copy',body])
    concat=OUT/f'.{kind}-concat.txt'
    concat.write_text(''.join(f"file '{p}'\n" for p in [segments[0],body,segments[1]]))
    dst=OUT/('box-breathing-instagram-reel.mp4' if portrait else 'box-breathing-youtube-5min.mp4')
    run(['-f','concat','-safe','0','-i',concat,'-c:v','copy','-an','-t',intro1+intro2+practice+end,'-movflags','+faststart',dst])
    from soften_box_music import render as finish_audio
    finish_audio(dst.name, intro1+practice+end, intro1, int(practice/16))
    print('Saved',dst,flush=True)

if __name__=='__main__':
    for kind in ([os.environ['BOX_FORMAT']] if os.getenv('BOX_FORMAT') else ['instagram','youtube']):
        cards(kind)
        if not os.getenv('CARDS_ONLY'): render(kind)
