"""
Shared timeline logic for the Retrain "BOLT score" reel.

Loads edit.json from the reel folder and answers what every other script
needs to know:

  * where a moment in the source lands in the finished video (and back) --
    the timeline is clips of source played at normal speed, laid end to end,
    with gaps (silence under the practice screen) between some of them;
  * when the breath-hold timer starts and ends (its gap sizes itself from
    timer.duration, so changing the duration re-times everything after it);
  * how the source is framed at a given moment (crop zoom + offset).

Stdlib only, so it imports from both the system python and the DSP venv.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REEL_DIR = os.environ.get(
    "BOLT_REEL_DIR",
    os.path.join(ROOT, "assets", "social", "instagram", "practices", "bolt-score"))
EDIT_PATH = os.path.join(REEL_DIR, "edit.json")
CAPTIONS_PATH = os.path.join(REEL_DIR, "captions.srt")
WORDS_PATH = os.path.join(HERE, "bolt-score-words.json")

with open(EDIT_PATH) as f:
    EDIT = json.load(f)

SOURCE = os.path.normpath(os.path.join(REEL_DIR, EDIT["source"]))
SRC_DUR = float(EDIT["source_duration"])
FPS = int(EDIT["fps"])
TAIL = EDIT["tail"]
TIMER = EDIT["timer"]
PRACTICE = EDIT["practice"]

SRC_W, SRC_H = 1620, 1080
BASE_CW = SRC_H * 9 / 16          # 607.5
FACE_X = float(EDIT["face"]["x"])
FACE_Y = float(EDIT["face"]["y"])


# ------------------------------------------------------------- time mapping
def _build():
    """[(src0, src1, out0)] for clips and [(out0, out1)] for gaps."""
    clips, gaps, out = [], [], 0.0
    items = EDIT["timeline"]
    timer_start = None
    for k, it in enumerate(items):
        if "from" in it:
            a, b = float(it["from"]), float(it["to"])
            clips.append((a, b, out))
            if a <= TIMER["start_src"] <= b:
                timer_start = out + TIMER["start_src"] - a
            out += b - a
        elif it["gap"] == "timer":
            if timer_start is None:
                raise ValueError("timer gap comes before the clip holding timer.start_src")
            end = timer_start + float(TIMER["duration"]) + float(TIMER["after"])
            if end <= out:
                raise ValueError("timer is shorter than the speech inside it")
            gaps.append((out, end))
            out = end
        else:
            gaps.append((out, out + float(it["gap"])))
            out += float(it["gap"])
    return clips, gaps, timer_start, out


CLIPS, GAPS, TIMER_START, SPEECH_OUT_END = _build()
TIMER_END = TIMER_START + float(TIMER["duration"])
# The timer is counted in whole frames so the display is exact real time.
TIMER_START_FRAME = int(round(TIMER_START * FPS))
HOLD_END = SPEECH_OUT_END + TAIL["hold"]
END_CARD_START = HOLD_END
TOTAL_DUR = round(END_CARD_START + TAIL["end_card"], 3)

PRACTICE_IN = None          # set below once out_time exists
PRACTICE_OUT = None


def out_time(s):
    """Source seconds -> finished-video seconds. Source moments that were cut
    snap to the nearest kept edge."""
    best = None
    for a, b, o in CLIPS:
        if a <= s <= b:
            return o + s - a
        edge = (o, a - s) if s < a else (o + b - a, s - b)
        if best is None or edge[1] < best[1]:
            best = edge
    return best[0]


def src_time(t):
    """Finished-video seconds -> (source seconds, True) inside a clip, or
    (last frame of the previous clip, False) inside a gap / after the end.
    Gaps only ever sit under the practice screen, so that frame is hidden."""
    held = CLIPS[0][0]
    for a, b, o in CLIPS:
        if o - 1e-9 <= t <= o + (b - a) + 1e-9:
            return a + t - o, True
        if o + (b - a) < t:
            held = b
    return held, False


def in_gap(t):
    return any(g0 <= t < g1 for g0, g1 in GAPS)


PRACTICE_IN = out_time(PRACTICE["in"])
PRACTICE_OUT = CLIPS[-1][2]        # the talking head returns with the last clip


def timer_seconds(frame):
    """Whole seconds shown on the timer at output frame index `frame`."""
    n = frame - TIMER_START_FRAME
    if n < 0:
        return None
    return min(int(TIMER["duration"]), n // FPS)


# ------------------------------------------------------------------ framing
SHOTS = sorted(EDIT["shots"], key=lambda s: s["at"])


def _ease_io(x):
    x = min(1.0, max(0.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def framing(t):
    """(zoom, dx) at finished-video time t. Push-ins ease over the shot's
    duration in output time."""
    s, _ = src_time(t)
    i = 0
    for k, shot in enumerate(SHOTS):
        if shot["at"] <= s + 1e-6:
            i = k
    shot = SHOTS[i]
    o0 = out_time(shot["at"])
    o1 = out_time(SHOTS[i + 1]["at"]) if i + 1 < len(SHOTS) else HOLD_END
    u = (t - o0) / max(1e-6, o1 - o0)
    z0, z1 = shot["zoom"]
    z = z0 + (z1 - z0) * (0.75 * min(1.0, max(0.0, u)) + 0.25 * _ease_io(u))
    return z, float(shot.get("dx", 0))


def crop_box(zoom, dx):
    """Source-pixel box (x0, y0, x1, y1) for a zoom about the face."""
    cw, ch = BASE_CW / zoom, SRC_H / zoom
    base_x0 = FACE_X + dx - BASE_CW / 2
    u = (FACE_X - base_x0) / BASE_CW
    v = FACE_Y / SRC_H
    x0 = FACE_X - u * cw
    y0 = FACE_Y - v * ch
    x0 = min(max(0.0, x0), SRC_W - cw)
    y0 = min(max(0.0, y0), SRC_H - ch)
    return (x0, y0, x0 + cw, y0 + ch)


if __name__ == "__main__":
    print(f"total {TOTAL_DUR:.2f}s ({int(TOTAL_DUR // 60)}:{TOTAL_DUR % 60:05.2f}); "
          f"speech ends {SPEECH_OUT_END:.2f}s, end card {END_CARD_START:.2f}s")
    print(f"practice screen {PRACTICE_IN:.2f} -> {PRACTICE_OUT:.2f}s; "
          f"timer {TIMER_START:.3f} (frame {TIMER_START_FRAME}) -> {TIMER_END:.3f}s")
    for a, b, o in CLIPS:
        print(f"  clip src {a:7.2f}-{b:7.2f} -> out {o:7.2f}-{o + b - a:7.2f}")
    for g0, g1 in GAPS:
        print(f"  gap  out {g0:7.2f}-{g1:7.2f} ({g1 - g0:.2f}s)")
