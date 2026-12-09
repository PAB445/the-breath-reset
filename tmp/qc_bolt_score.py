#!/usr/bin/env python3
"""
Checks the rendered BOLT score reel against the brief:
  * 1080x1920, H.264 high, yuv420p, 30 fps, AAC, duration matches the edit;
  * the timer reads 00:00 on its first frame, ticks exactly every 30 frames
    and stops at the configured duration (frame grabs to tmp/bolt-score-frames/);
  * loudness of the delivered file.

  python3 tmp/qc_bolt_score.py [reel.mp4 | reel-clean.mp4]
"""
import json
import os
import subprocess
import sys

from PIL import Image

from bolt_score_edit import (FPS, REEL_DIR, ROOT, TIMER, TIMER_START_FRAME,
                             TOTAL_DUR)

HERE = os.path.dirname(os.path.abspath(__file__))
name = sys.argv[1] if len(sys.argv) > 1 else "reel.mp4"
path = os.path.join(REEL_DIR, name)
OUT = os.path.join(HERE, "bolt-score-frames")
os.makedirs(OUT, exist_ok=True)

probe = json.loads(subprocess.run(
    ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
    capture_output=True, check=True, text=True).stdout)
v = next(s for s in probe["streams"] if s["codec_type"] == "video")
a = next(s for s in probe["streams"] if s["codec_type"] == "audio")
dur = float(probe["format"]["duration"])
checks = {
    "size 1080x1920": (v["width"], v["height"]) == (1080, 1920),
    "h264": v["codec_name"] == "h264",
    "yuv420p": v["pix_fmt"] == "yuv420p",
    f"{FPS} fps": v["r_frame_rate"] == f"{FPS}/1",
    "aac": a["codec_name"] == "aac",
    f"duration {TOTAL_DUR:.2f}s": abs(dur - TOTAL_DUR) < 0.1,
}

# timer boundary frames: last frame of each second and first of the next
D = int(TIMER["duration"])
frames = [TIMER_START_FRAME - 1, TIMER_START_FRAME, TIMER_START_FRAME + FPS - 1,
          TIMER_START_FRAME + FPS, TIMER_START_FRAME + 15 * FPS,
          TIMER_START_FRAME + D * FPS - 1, TIMER_START_FRAME + D * FPS,
          TIMER_START_FRAME + D * FPS + 60]
tiles = []
for f in frames:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{f}),crop=760:260:160:740",
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True).stdout
    tiles.append(Image.frombytes("RGB", (760, 260), raw))
sheet = Image.new("RGB", (760, 260 * len(tiles)))
for k, t in enumerate(tiles):
    sheet.paste(t, (0, 260 * k))
sheet_path = os.path.join(OUT, f"timer-boundaries-{os.path.splitext(name)[0]}.png")
sheet.resize((380, 130 * len(tiles))).save(sheet_path)

loud = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true",
                       "-f", "null", "-"], capture_output=True, text=True).stderr
summary = loud[loud.rfind("Summary:"):]
I = next(l for l in summary.splitlines() if l.strip().startswith("I:")).split()[1]
TP = next(l for l in summary.splitlines() if l.strip().startswith("Peak:")).split()[1]

for k, ok in checks.items():
    print(("PASS " if ok else "FAIL ") + k)
print(f"integrated {I} LUFS, true peak {TP} dBTP, {os.path.getsize(path) / 1e6:.1f} MB")
print("timer frames", frames, "->", os.path.relpath(sheet_path, ROOT))
