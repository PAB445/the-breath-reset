#!/usr/bin/env python3
"""
Retrain "BOLT score" -- vertical talking-head reel with a guided breath-hold.

  tmp/.venv-dsp/bin/python tmp/make_bolt_score_audio.py   # audio first
  python3 tmp/make_bolt_score_captions.py --force         # after a re-cut only
  python3 tmp/render_bolt_score.py                  # full 1080x1920 render
  BOLT_CLEAN=1 python3 tmp/render_bolt_score.py     # same, no burned-in captions
  BOLT_PREVIEW=1 python3 tmp/render_bolt_score.py   # fast 540x960 proof
  BOLT_STILLS=1 python3 tmp/render_bolt_score.py    # check stills
  BOLT_STILLS=4.5,99.8 python3 tmp/render_bolt_score.py   # stills at times
  BOLT_COVER=1 python3 tmp/render_bolt_score.py     # Instagram cover.png

Everything editorial lives next to the footage, not in here:
  edit.json      timeline (clips + gaps), timer, shots, graphics timings,
                 copy, grade, music settings
  captions.srt   caption text + timing; <i>...</i> marks a highlighted line

Visual system: the reflection reels (warm-black scrims, Instrument Serif with
a sage italic turn, tracked Manrope caps, the same start screen and end card)
for the talking head; the guided-practice orb from render_reel.py for the
safety card, the breath and the timer. Science colour code as quiet
breathing: O2 = sage, CO2 = clay. Layout bands in the 1080x1920 frame:
  face        y ~280-960     never covered
  graphics    y ~990-1400    upper chest, over a deeper scrim
  captions    y ~1420-1540   above Instagram's caption UI
  x 90-950                   clear of the Reels action column

Source is 1620x1080 (3:2); each frame is cropped (full-height 9:16 at zoom 1)
about the face with a sub-pixel box and upscaled.
"""
import math
import os
import re
import subprocess
import sys
import time
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import render_reel as R
from bolt_score_edit import (CAPTIONS_PATH, EDIT, END_CARD_START, FPS,
                             HOLD_END, PRACTICE, PRACTICE_IN, PRACTICE_OUT,
                             REEL_DIR, ROOT, SOURCE, SPEECH_OUT_END, SRC_DUR,
                             SRC_H, SRC_W, TAIL, TIMER, TIMER_END, TIMER_START,
                             TIMER_START_FRAME, TOTAL_DUR, crop_box, framing,
                             out_time, src_time, timer_seconds)

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = bool(os.environ.get("BOLT_CLEAN"))
FINAL = os.path.join(REEL_DIR, "reel-clean.mp4" if CLEAN else "reel.mp4")
COVER = os.path.join(REEL_DIR, "cover.png")
MIX = os.path.join(HERE, "bolt-score-mix.wav")
STILL_DIR = os.path.join(HERE, "bolt-score-frames")

W, H = 1080, 1920
CX = W // 2

# palette -- warm-black system (styles.css / founder video / reflection reels)
BG = (16, 13, 11)
BG_DEEP = (10, 8, 7)
OFF = (239, 231, 217)
MUTED = (198, 190, 176)
SAGE = (143, 165, 138)
SAGE_BRIGHT = (179, 199, 172)
SAGE_DARK = (95, 116, 94)
CLAY = (209, 144, 115)
O2_COL = (198, 218, 190)        # quiet-breathing science colours, lifted
CO2_COL = (236, 172, 140)       # to hold up over the pale shirt

SUB_Y = 1478               # centre of a plain caption
HERO_Y = 1452              # centre of a highlighted line
GRID_TOP = 285             # Instagram 4:5 profile-grid crop is y 285..1635

FONTS = os.path.join(ROOT, "breathing-reel", "fonts")


# ------------------------------------------------------------------- fonts
@lru_cache(maxsize=None)
def manrope(size, weight=600):
    f = ImageFont.truetype(os.path.join(FONTS, "Manrope.ttf"), int(size))
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


@lru_cache(maxsize=None)
def serif(size, italic=False):
    name = "InstrumentSerif-Italic.ttf" if italic else "InstrumentSerif-Regular.ttf"
    return ImageFont.truetype(os.path.join(FONTS, name), int(size))


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def env(t, start, end, fin=0.45, fout=0.45):
    if t < start or t >= end:
        return 0.0
    a = smooth((t - start) / fin) if fin > 0 else 1.0
    b = smooth((end - t) / fout) if fout > 0 else 1.0
    return a * b


def O(s):
    return out_time(s)


# ----------------------------------------------------------------- sprites
HALO_PAD = 28


def with_halo(content, strength=0.55, blur=11):
    """Dark blurred copy of the content's own alpha underneath it -- holds
    type up over the pale shirt."""
    halo = Image.new("RGBA", content.size, BG_DEEP + (0,))
    halo.putalpha(content.getchannel("A").point(lambda v: int(v * strength)))
    out = halo.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(content)
    return out


def tracked_width(fnt, text, tracking):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    return sum(d.textlength(ch, font=fnt) + tracking for ch in text) - tracking


@lru_cache(maxsize=None)
def label(text, size=26, weight=700, fill=OFF, tracking=None, halo=0.6):
    fnt = manrope(size, weight)
    tracking = size * 0.28 if tracking is None else tracking
    tw = tracked_width(fnt, text, tracking)
    asc, desc = fnt.getmetrics()
    img = Image.new("RGBA", (int(tw) + 2 * HALO_PAD, asc + desc + 2 * HALO_PAD),
                    (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = HALO_PAD
    for ch in text:
        d.text((x, HALO_PAD), ch, font=fnt, fill=fill)
        x += d.textlength(ch, font=fnt) + tracking
    return with_halo(img, halo) if halo else img


@lru_cache(maxsize=None)
def text_sprite(text, size=34, weight=500, fill=OFF, halo=0.6):
    """Plain Manrope line (Manrope has a real subscript 2)."""
    fnt = manrope(size, weight)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    tw = d.textlength(text, font=fnt)
    asc, desc = fnt.getmetrics()
    img = Image.new("RGBA", (int(tw) + 2 * HALO_PAD, asc + desc + 2 * HALO_PAD),
                    (0, 0, 0, 0))
    ImageDraw.Draw(img).text((HALO_PAD, HALO_PAD), text, font=fnt, fill=fill)
    return with_halo(img, halo) if halo else img


def paste(canvas, sprite, cx, cy, alpha=1.0, scale=1.0, anchor="mm"):
    if alpha <= 0.003:
        return
    s = sprite
    if abs(scale - 1.0) > 1e-3:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))),
                     Image.BICUBIC)
    if alpha < 0.997:
        s = s.copy()
        s.putalpha(s.getchannel("A").point(lambda v: int(v * alpha)))
    if anchor == "lm":
        x = int(round(cx - HALO_PAD * scale))
    elif anchor == "rm":
        x = int(round(cx - s.width + HALO_PAD * scale))
    else:
        x = int(round(cx - s.width / 2))
    y = int(round(cy - s.height / 2))
    canvas.alpha_composite(s, (max(0, x), max(0, y)),
                           (max(0, -x), max(0, -y)))


def fade_layer(img, a):
    if a >= 0.997:
        return img
    img = img.copy()
    img.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return img


# -------------------------------------------------- serif with drawn CO2
def runs(line):
    """'a <i>b</i> c' -> [(text, italic)]"""
    out, italic = [], False
    for tok in re.split(r"(</?i>)", line):
        if tok == "<i>":
            italic = True
        elif tok == "</i>":
            italic = False
        elif tok:
            out.append((tok, italic))
    return out


def serif_pieces(text, italic):
    """Instrument Serif has no subscript 2, so '₂' becomes a drawn piece."""
    out = []
    for k, part in enumerate(text.split("₂")):
        if k:
            out.append(("sub2", italic))
        if part:
            out.append((part, italic))
    return out


def piece_width(d, piece, size, upright=False):
    txt, it = piece
    it = it and not upright
    if txt == "sub2":
        return d.textlength("2", font=serif(int(size * 0.62), it)) + size * 0.02
    return d.textlength(txt, font=serif(size, it))


def draw_pieces(dd, x, y, pieces, size, fills, ss, upright=False):
    """Draw on the line centred at y (1x units, scaled by ss)."""
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    for txt, it in pieces:
        fill = fills[1] if it else fills[0]
        fi = it and not upright
        if txt == "sub2":
            small = serif(int(size * 0.62 * ss), fi)
            dd.text((x * ss, (y + size * 0.30) * ss), "2", font=small, fill=fill,
                    anchor="lm")
        else:
            dd.text((x * ss, y * ss), txt, font=serif(size * ss, fi), fill=fill,
                    anchor="lm")
        x += piece_width(d, (txt, it), size, upright)
    return x


@lru_cache(maxsize=None)
def hero_sprite(text, size=66, max_w=900, fills=(OFF, SAGE_BRIGHT), line_k=1.14,
                halo=0.6, upright=False):
    """Highlighted line: Instrument Serif, <i> words in sage italic. '|..|'
    works too (cover syntax). upright: <i> only changes the colour. Shrinks
    to fit rather than wrapping."""
    text = re.sub(r"\|([^|]*)\|", r"<i>\1</i>", text)
    lines = text.replace("<i>\n", "\n<i>").split("\n")
    fixed, open_i = [], False
    for l in lines:
        l2 = ("<i>" if open_i else "") + l
        open_i = l2.count("<i>") > l2.count("</i>")
        fixed.append(l2 + ("</i>" if open_i else ""))
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    while True:
        pieces = [[p for t, it in runs(l) for p in serif_pieces(t, it)] for l in fixed]
        widths = [sum(piece_width(d, p, size, upright) for p in ps) for ps in pieces]
        if max(widths) <= max_w or size <= 44:
            break
        size -= 2
    line_h = int(size * line_k)
    ss = 2
    img = Image.new("RGBA", (int((max(widths) + 2 * HALO_PAD) * ss),
                             int((line_h * len(fixed) + 2 * HALO_PAD) * ss)),
                    (0, 0, 0, 0))
    dd = ImageDraw.Draw(img)
    for i, (ps, w) in enumerate(zip(pieces, widths)):
        x = (img.width / ss - w) / 2
        y = HALO_PAD + line_h * (i + 0.5)
        draw_pieces(dd, x, y, ps, size, fills, ss, upright)
    img = img.resize((img.width // ss, img.height // ss), Image.LANCZOS)
    return with_halo(img, halo, blur=12) if halo else img


# ------------------------------------------------------------------ scrims
def ramp_mask(stops):
    small = Image.new("L", (1, 256))
    px = small.load()
    ys = [s[0] for s in stops]
    al = [s[1] for s in stops]
    for i in range(256):
        t = i / 255
        if t <= ys[0]:
            v = al[0]
        elif t >= ys[-1]:
            v = al[-1]
        else:
            for j in range(len(ys) - 1):
                if ys[j] <= t <= ys[j + 1]:
                    u = smooth((t - ys[j]) / (ys[j + 1] - ys[j]))
                    v = al[j] + (al[j + 1] - al[j]) * u
                    break
        px[0, i] = int(round(v))
    return small.resize((W, H), Image.BICUBIC)


def scrim_layer(stops):
    img = Image.new("RGBA", (W, H), BG_DEEP + (0,))
    img.putalpha(ramp_mask(stops))
    return img


# The shirt is pale grey (~200 luma), so the caption band is always pulled
# down a little -- it reads as part of the grade, not as a box.
BASE_SCRIM = [(0.0, 34), (0.10, 0), (0.56, 0), (0.68, 66), (0.77, 116),
              (0.88, 126), (1.0, 140)]
HERO_SCRIM = [(0.0, 0), (0.58, 0), (0.72, 62), (0.80, 84), (0.90, 44), (1.0, 0)]
# graphics on the upper chest: deeper, from just under the chin
DIAG_SCRIM = [(0.0, 0), (0.47, 0), (0.54, 120), (0.62, 150), (0.72, 140),
              (0.80, 70), (0.92, 20), (1.0, 0)]
START_SCRIM = [(0.0, 150), (0.13, 96), (0.30, 0), (0.48, 0), (0.62, 120),
               (0.76, 220), (1.0, 240)]
LEVELS = 24


@lru_cache(maxsize=None)
def base_overlay():
    """Base scrim + soft radial vignette, merged once."""
    img = scrim_layer(BASE_SCRIM)
    strength = float(EDIT["grade"].get("vignette", 0.4))
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - CX) / (W * 0.62)) ** 2 + ((yy - H * 0.40) / (H * 0.62)) ** 2)
    vig = (np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6 * 255 * strength).astype(np.uint8)
    v = Image.new("RGBA", (W, H), BG_DEEP + (0,))
    v.putalpha(Image.fromarray(vig))
    img.alpha_composite(v)
    return img


@lru_cache(maxsize=None)
def scrim(kind, level):
    stops = {"hero": HERO_SCRIM, "diag": DIAG_SCRIM, "start": START_SCRIM}[kind]
    k = level / LEVELS
    return scrim_layer([(y, a * k) for y, a in stops])


# --------------------------------------------------------------- captions
def parse_srt(path):
    def secs(stamp):
        h, m, rest = stamp.split(":")
        s, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

    with open(path, encoding="utf-8") as f:
        blocks = re.split(r"\n\s*\n", f.read().strip())
    cues = []
    for b in blocks:
        lines = b.strip().splitlines()
        if len(lines) < 3:
            continue
        a, z = [x.strip() for x in lines[1].split("-->")]
        cues.append((secs(a), secs(z), "\n".join(lines[2:])))
    return cues


START = EDIT["start_screen"]
START_END = O(START["until"])
HIDE = [(O(a), O(b)) for a, b in EDIT.get("caption_hide", [])]
CUES = [c for c in parse_srt(CAPTIONS_PATH)
        if c[1] > START_END + 0.1
        and not any(a <= (c[0] + c[1]) / 2 <= b for a, b in HIDE)]
if CLEAN:
    CUES = []

SUB_SIZE = 42
SUB_MAX_W = 820
SUB_LINE_H = 56


def wrap_balanced(text, fnt, max_w):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    if d.textlength(text, font=fnt) <= max_w:
        return [text]
    words = text.split(" ")
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        wa, wb = d.textlength(a, font=fnt), d.textlength(b, font=fnt)
        if max(wa, wb) > max_w:
            continue
        score = abs(wa - wb) + (0 if wa <= wb else 40)
        if best is None or score < best[0]:
            best = (score, [a, b])
    if best is None:
        raise ValueError(f"caption too long for two lines: {text}")
    return best[1]


@lru_cache(maxsize=None)
def plain_sprite(text):
    fnt = manrope(SUB_SIZE, 560)
    lines = []
    for part in text.split("\n"):
        lines += wrap_balanced(part, fnt, SUB_MAX_W)
    if len(lines) > 2:
        raise ValueError(f"caption wraps to {len(lines)} lines: {text}")
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    wmax = max(d.textlength(l, font=fnt) for l in lines)
    img = Image.new("RGBA", (int(wmax) + 2 * HALO_PAD,
                             SUB_LINE_H * len(lines) + 2 * HALO_PAD), (0, 0, 0, 0))
    dd = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        dd.text((img.width / 2, HALO_PAD + SUB_LINE_H * (i + 0.5)), l,
                font=fnt, fill=OFF, anchor="mm")
    return with_halo(img, 0.62, blur=9)


def is_hero(text):
    return "<i>" in text


def caption_states(t):
    """[(sprite, cy, alpha)] for captions visible at t. Back-to-back plain
    cues cut; highlighted lines fade and settle upward a few px."""
    out = []
    for i, (s, e, text) in enumerate(CUES):
        if not (s - 0.5 <= t <= e + 0.5):
            continue
        prev_end = CUES[i - 1][1] if i else -1.0
        next_start = CUES[i + 1][0] if i + 1 < len(CUES) else 1e9
        if is_hero(text):
            a = env(t, s - 0.10, e + 0.10, 0.40, 0.45)
            rise = 8 * (1 - ease_out((t - s + 0.1) / 0.8))
            out.append((hero_sprite(text), HERO_Y + rise, a))
        else:
            fin = 0.14 if s - prev_end > 0.15 else 0.0
            fout = 0.16 if next_start - e > 0.15 else 0.0
            a = env(t, s - 0.06 if fin else s, e + 0.04 if fout else e, fin, fout)
            out.append((plain_sprite(text), SUB_Y, a))
    return out


def hero_presence(t):
    p = 0.0
    for s, e, text in CUES:
        if is_hero(text):
            p = max(p, env(t, s - 0.4, e + 0.4, 0.6, 0.6))
    return p


# ------------------------------------------------------------ start screen
def title_runs(line, ital_fill=SAGE):
    out = []
    for k, part in enumerate(line.split("|")):
        if part:
            out.append((part, k % 2 == 1, ital_fill if k % 2 else OFF))
    return out


@lru_cache(maxsize=None)
def title_block(lines, tag, size=72, line_h=92, bottom=1480):
    """Left-aligned cover headline; the clay rule above it carries the
    section tag ('02 · RETRAIN')."""
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    reg, ital = serif(size), serif(size, True)
    top_y = bottom - line_h * len(lines)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(img)
    rule_y = top_y - 46
    dd.line([(90, rule_y), (156, rule_y)], fill=CLAY, width=3)
    if tag:
        lab = label(tag, 24, 700, CLAY, 6.0, halo=0)
        img.alpha_composite(lab, (176 - HALO_PAD, int(rule_y - lab.height / 2 + 1)))
    for i, line in enumerate(lines):
        x = 90
        for txt, it, fill in title_runs(line):
            fnt = ital if it else reg
            dd.text((x, top_y + i * line_h), txt, font=fnt, fill=fill)
            x += d.textlength(txt, font=fnt)
    return img


@lru_cache(maxsize=None)
def eyebrow():
    return label(START["eyebrow"], 26, 700, OFF, 7.5, halo=0.5)


def start_alpha(t):
    """Full strength on frame one (it doubles as the reel's first frame),
    gone just as the first caption arrives."""
    return 1.0 - smooth((t - (START_END - 0.30)) / 0.42)


def lockup(canvas, lines, size, line_h, a=1.0):
    """Eyebrow, rule + section tag, headline -- one bottom-left block. This
    framing has little headroom, so the eyebrow sits in the block rather than
    over his head."""
    bottom = 1480
    rule_y = bottom - line_h * len(lines) - 46
    paste(canvas, eyebrow(), 90, rule_y - 60, a, anchor="lm")
    canvas.alpha_composite(fade_layer(title_block(tuple(lines), START.get("label"),
                                                  size, line_h, bottom), a))


def draw_start(canvas, t):
    a = start_alpha(t)
    if a <= 0:
        return
    canvas.alpha_composite(scrim("start", round(a * LEVELS)))
    lockup(canvas, START["title"], 72, 92, a)


# ======================================================= talking-head graphics
def stagger(t, t0, fin=0.5):
    """(alpha, rise px) for an element revealed at t0."""
    u = (t - t0) / fin
    return smooth(u), 10 * (1 - ease_out((t - t0) / 0.9))


class Stroke:
    """Anti-aliased lines on a 2x layer, downsampled once per frame."""
    SS = 2

    def __init__(self):
        self.img = Image.new("RGBA", (W * self.SS, H * self.SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.used = False

    def line(self, pts, color, width, alpha):
        if alpha <= 0.003 or len(pts) < 2:
            return
        s = self.SS
        self.d.line([(x * s, y * s) for x, y in pts], fill=color + (int(255 * alpha),),
                    width=max(1, int(round(width * s))), joint="curve")
        self.used = True

    def dot(self, x, y, r, color, alpha):
        if alpha <= 0.003:
            return
        s = self.SS
        self.d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s],
                       fill=color + (int(255 * alpha),))
        self.used = True

    def onto(self, canvas):
        if self.used:
            small = self.img.resize((W, H), Image.LANCZOS)
            canvas.alpha_composite(with_halo(small, 0.5, blur=6))


def bezier(p0, p1, p2, p3, u):
    a = (1 - u) ** 3
    b = 3 * (1 - u) ** 2 * u
    c = 3 * (1 - u) * u ** 2
    d = u ** 3
    return (a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
            a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1])


# -- scene 2: the feedback loop -----------------------------------------------
LOOP = EDIT["loop"]
LOOP_IN, LOOP_OUT = O(LOOP["in"]), O(LOOP["out"])
LOOP_X = 500                                   # column centre; loop line on the right
LOOP_Y = [1052, 1128, 1204, 1278, 1372]
LOOP_DETAIL_Y = 1322
LOOP_SIZE = 48


def node_text(text):
    # CO2 in clay, everything else off-white
    if "CO₂" in text:
        a, b = text.split("CO₂", 1)
        return f"{a}<i>CO₂</i>{b}"
    return text


@lru_cache(maxsize=None)
def node_sprite(text, lit=False):
    fills = (SAGE_BRIGHT if lit else OFF, CO2_COL)
    return hero_sprite(node_text(text), LOOP_SIZE, 900, fills, halo=0.6, upright=True)


def node_half_width(text):
    return (node_sprite(text).width - 2 * HALO_PAD) / 2


def draw_loop(canvas, t, st):
    out_a = env(t, LOOP_IN - 0.3, LOOP_OUT, 0.5, 0.6)
    if out_a <= 0:
        return
    nodes = LOOP["nodes"]
    paste(canvas, label(LOOP["eyebrow"], 19, 700, MUTED, 5.0, 0.5), LOOP_X, 988,
          out_a * smooth((t - LOOP_IN) / 0.6))
    ret = LOOP["return"]
    r0, r1 = O(ret["from_t"]), O(ret["to_t"])
    settle = smooth((t - O(LOOP["settle"])) / 0.8)
    for i, n in enumerate(nodes):
        t0 = O(n["at"])
        a, rise = stagger(t, t0)
        if a <= 0:
            continue
        lit = i == ret["to"] and t >= r1 - 0.1
        paste(canvas, node_sprite(n["text"], False), LOOP_X, LOOP_Y[i] + rise,
              a * out_a * (1 - (smooth((t - r1 + 0.1) / 0.5) if lit else 0)))
        if lit:
            paste(canvas, node_sprite(n["text"], True), LOOP_X, LOOP_Y[i],
                  out_a * smooth((t - r1 + 0.1) / 0.5))
        # connector chevron from the node above
        if i:
            y0 = LOOP_Y[i - 1] + (26 if i - 1 != 3 else 62)
            y1 = LOOP_Y[i] - 24
            my = (y0 + y1) / 2
            ca = a * out_a * 0.8
            st.line([(LOOP_X - 7, my - 4), (LOOP_X, my + 3), (LOOP_X + 7, my - 4)],
                    SAGE, 2.0, ca)
    # the sensations, revealed word by word
    n4 = nodes[3]
    words = n4.get("detail", [])
    if words:
        sprites = [label(wd, 19, 700, MUTED, 4.0, 0.55) for wd in words]
        dot = label("·", 19, 700, SAGE, 0, 0.55)
        gap = 18
        ws = [s.width - 2 * HALO_PAD for s in sprites]
        total = sum(ws) + gap * 2 * (len(ws) - 1) + (dot.width - 2 * HALO_PAD) * (len(ws) - 1)
        x = LOOP_X - total / 2
        for k, (s, w) in enumerate(zip(sprites, ws)):
            a, _ = stagger(t, O(n4["detail_at"][k]), 0.4)
            paste(canvas, s, x, LOOP_DETAIL_Y, a * out_a, anchor="lm")
            x += w
            if k + 1 < len(ws):
                x += gap
                paste(canvas, dot, x, LOOP_DETAIL_Y,
                      smooth((t - O(n4["detail_at"][k + 1])) / 0.4) * out_a, anchor="lm")
                x += dot.width - 2 * HALO_PAD + gap
    # the return line: last node back up to 'to'
    if t > r0:
        a_node, b_node = len(nodes) - 1, ret["to"]
        p0 = (LOOP_X + node_half_width(nodes[a_node]["text"]) + 22, LOOP_Y[a_node] + 2)
        p3 = (LOOP_X + node_half_width(nodes[b_node]["text"]) + 22, LOOP_Y[b_node] + 2)
        xr = 905
        p1, p2 = (xr, p0[1] + 10), (xr, p3[1] - 10)
        u = ease_out((t - r0) / max(0.1, r1 - r0)) * 0.98 + 0.02
        steps = 64
        pts = [bezier(p0, p1, p2, p3, u * k / steps) for k in range(steps + 1)]
        col = tuple(int(SAGE[c] + (SAGE_BRIGHT[c] - SAGE[c]) * settle) for c in range(3))
        st.line(pts, col, 2.4 + 0.6 * settle, out_a * 0.95)
        if u > 0.97:
            # arrowhead pointing back into the node
            ex, ey = pts[-1]
            px, py = pts[-4]
            ang = math.atan2(ey - py, ex - px)
            for da in (2.5, -2.5):
                st.line([(ex, ey), (ex - 14 * math.cos(ang + da / 5.5),
                                    ey - 14 * math.sin(ang + da / 5.5))],
                        col, 2.4 + 0.6 * settle, out_a * 0.95)


# -- scene 4: BOLT title --------------------------------------------------------
BT = EDIT["bolt_title"]
BT_IN, BT_OUT = O(BT["in"]), O(BT["out"])


def draw_bolt_title(canvas, t, st):
    out_a = env(t, BT_IN - 0.15, BT_OUT, 0.01, 0.5)
    if out_a <= 0:
        return
    a1, r1 = stagger(t, BT_IN, 0.6)
    a2, r2 = stagger(t, BT_IN + 0.35, 0.6)
    a3, r3 = stagger(t, BT_IN + 0.75, 0.6)
    paste(canvas, label("02 · RETRAIN", 20, 700, CLAY, 6.0, 0.5), CX, 1038 + r1, a1 * out_a)
    paste(canvas, hero_sprite(BT["title"], 118, 900), CX, 1128 + r1, a1 * out_a)
    paste(canvas, hero_sprite(f"<i>{BT['sub']}</i>", 54, 900), CX, 1222 + r2, a2 * out_a)
    st.line([(CX - 46, 1282 + r3), (CX + 46, 1282 + r3)], SAGE_DARK, 2, a3 * out_a)
    paste(canvas, text_sprite(BT["note"], 28, 500, MUTED), CX, 1330 + r3, a3 * out_a)


# -- scene 5: what creates the urge to breathe ----------------------------------
UR = EDIT["urge"]
UR_IN, UR_OUT = O(UR["in"]), O(UR["out"])
GX0, GX1 = 170, 900
GY_BASE = 1352
U_TH = 0.60                                    # where the first urge arrives


def co2_y(u):
    return GY_BASE - 30 - 168 * u ** 1.15


def o2_y(u):
    return 1066 + 24 * u ** 1.8                # falls, gently -- not flat


def draw_urge(canvas, t, st):
    out_a = env(t, UR_IN - 0.2, UR_OUT, 0.5, 0.6)
    if out_a <= 0:
        return
    a0, _ = stagger(t, UR_IN, 0.6)
    paste(canvas, label(UR["tag"], 17, 700, MUTED, 3.6, 0.5), GX0, 1022,
          a0 * out_a * 0.95, anchor="lm")
    # time axis
    ax = smooth((t - UR_IN) / 0.9)
    st.line([(GX0, GY_BASE), (GX0 + (GX1 + 20 - GX0) * ax, GY_BASE)], MUTED, 1.6,
            out_a * 0.65)
    if ax > 0.98:
        st.line([(GX1 + 10, GY_BASE - 6), (GX1 + 20, GY_BASE), (GX1 + 10, GY_BASE + 6)],
                MUTED, 1.6, out_a * 0.65)
    paste(canvas, label("TIME HOLDING", 16, 700, MUTED, 3.4, 0.5), GX1 + 20,
          GY_BASE + 26, a0 * out_a * 0.85, anchor="rm")

    urge = O(UR["urge_at"])
    beyond = 1 - 0.65 * smooth((t - urge) / 0.6)     # after the urge, the rest fades

    def curve(fn, t0, t1, col, name, lab_dy):
        u = ease_out((t - t0) / max(0.1, t1 - t0))
        if u <= 0:
            return
        n = 80
        pts = [(GX0 + (GX1 - GX0) * u * k / n, fn(u * k / n)) for k in range(n + 1)]
        if fn is co2_y and u > U_TH:
            cut = int(n * U_TH / u)
            st.line(pts[:cut + 1], col, 3.2, out_a)
            st.line(pts[cut:], col, 3.2, out_a * beyond)
        else:
            st.line(pts, col, 3.2, out_a)
        tip = pts[-1]
        paste(canvas, label(name, 24, 750, col, 2.0, 0.7), tip[0] + 14, tip[1] + lab_dy,
              out_a * smooth(u * 3), anchor="lm")

    curve(co2_y, O(UR["co2"][0]), O(UR["co2"][1]), CO2_COL, "CO₂", -20)
    curve(o2_y, O(UR["o2"][0]), O(UR["o2"][1]), O2_COL, "O₂", -18)

    a_u, _ = stagger(t, urge, 0.5)
    if a_u > 0:
        ux, uy = GX0 + (GX1 - GX0) * U_TH, co2_y(U_TH)
        dash = 14
        x = GX0
        while x < ux:
            st.line([(x, uy), (min(ux, x + dash * 0.55), uy)], OFF, 1.6, a_u * out_a * 0.55)
            x += dash
        st.dot(ux, uy, 11 + 4 * (1 - ease_out((t - urge) / 0.8)), SAGE, a_u * out_a * 0.35)
        st.dot(ux, uy, 6.5, OFF, a_u * out_a)
        paste(canvas, label(UR["urge_label"], 21, 750, OFF, 4.2, 0.7), GX0 + 4, uy - 34,
              a_u * out_a, anchor="lm")


# -- where it may be felt ------------------------------------------------------
FELT = EDIT["felt"]
FELT_IN, FELT_2, FELT_OUT = O(FELT["in"]), O(FELT["second"]), O(FELT["out"])


def draw_felt(canvas, t, st):
    out_a = env(t, FELT_IN - 0.2, FELT_OUT, 0.01, 0.45)
    if out_a <= 0:
        return
    w1, w2 = FELT["words"]
    s1 = hero_sprite(w1, 76, 600)
    s2 = hero_sprite(f"<i>{w2}</i>", 76, 600)
    a1, r1 = stagger(t, FELT_IN, 0.4)
    a2, r2 = stagger(t, FELT_2, 0.4)
    y = 1200
    paste(canvas, s1, CX - 34, y + r1, a1 * out_a, anchor="rm")
    st.dot(CX, y + 6, 4, SAGE, a2 * out_a)
    paste(canvas, s2, CX + 34, y + r2, a2 * out_a, anchor="lm")


# -- not a maximum -------------------------------------------------------------
NM = EDIT["not_max"]
NM_IN, NM_2, NM_OUT = O(NM["in"]), O(NM["line2_at"]), O(NM["out"])


def draw_not_max(canvas, t, st):
    out_a = env(t, NM_IN - 0.2, NM_OUT, 0.01, 0.6)
    if out_a <= 0:
        return
    a1, r1 = stagger(t, NM_IN, 0.55)
    a2, r2 = stagger(t, NM_2, 0.6)
    rule = ease_out((t - NM_IN) / 0.7)
    st.line([(CX - 40 * rule, 1088), (CX + 40 * rule, 1088)], CLAY, 2.6, out_a * a1)
    paste(canvas, label(NM["title"], 33, 750, OFF, 6.5, 0.7), CX, 1150 + r1, a1 * out_a)
    paste(canvas, hero_sprite(f"<i>{NM['line2']}</i>", 62, 900), CX, 1240 + r2,
          a2 * out_a)


# -- scene 9: the daily routine --------------------------------------------------
RT = EDIT["routine"]
RT_IN, RT_2, RT_OUT = O(RT["in"]), O(RT["second"]), O(RT["out"])


@lru_cache(maxsize=None)
def preview_card():
    path = os.path.normpath(os.path.join(REEL_DIR, RT["preview"]))
    w, h = 150, 267
    img = Image.open(path).convert("RGB")
    img = img.resize((w, int(img.height * w / img.width)), Image.LANCZOS).crop((0, 0, w, h))
    ss = 3
    mask = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], 16 * ss, fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    card = Image.new("RGBA", (w + 2 * HALO_PAD, h + 2 * HALO_PAD), (0, 0, 0, 0))
    inner = img.convert("RGBA")
    inner.putalpha(mask)
    shadow = Image.new("RGBA", card.size, BG_DEEP + (0,))
    sm = Image.new("L", card.size, 0)
    sm.paste(mask.point(lambda v: int(v * 0.7)), (HALO_PAD, HALO_PAD + 6))
    shadow.putalpha(sm.filter(ImageFilter.GaussianBlur(12)))
    card.alpha_composite(shadow)
    card.alpha_composite(inner, (HALO_PAD, HALO_PAD))
    edge = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], 16 * ss,
                                           outline=OFF + (70,), width=2 * ss)
    card.alpha_composite(edge.resize((w, h), Image.LANCZOS), (HALO_PAD, HALO_PAD))
    return card


def draw_routine(canvas, t, st):
    out_a = env(t, RT_IN - 0.2, RT_OUT, 0.01, 0.6)
    if out_a <= 0:
        return
    x0 = 128
    a0, r0 = stagger(t, RT_IN, 0.55)
    a1, r1 = stagger(t, RT_IN + 0.35, 0.55)
    a2, r2 = stagger(t, RT_2, 0.55)
    paste(canvas, label(RT["eyebrow"], 21, 700, CLAY, 5.5, 0.6), x0, 1030 + r0,
          a0 * out_a, anchor="lm")
    rows = RT["rows"]
    for (num, name, sub), y, (a, r) in zip(rows, (1118, 1252), ((a1, r1), (a2, r2))):
        paste(canvas, label(num, 22, 700, SAGE_BRIGHT, 2.0, 0.6), x0, y + r, a * out_a,
              anchor="lm")
        body = name if num == "01" else f"<i>{name}</i>"
        sp = hero_sprite(body, 62, 600)
        paste(canvas, sp, x0 + 58, y - 2 + r, a * out_a, anchor="lm")
        paste(canvas, text_sprite(sub, 25, 500, MUTED), x0 + 58, y + 50 + r,
              a * out_a, anchor="lm")
    # the sequence: a short line from 01 to 02
    grow = ease_out((t - RT_2 + 0.2) / 0.6)
    st.line([(x0 + 13, 1146), (x0 + 13, 1146 + (1224 - 1146) * grow)], SAGE_DARK, 2,
            out_a * a1)
    card = preview_card()
    paste(canvas, card, 862, 1186 + r2, a2 * out_a)


# -- closing message (tail hold) -------------------------------------------------
CLOSE_LINES = "\n".join(EDIT["closing"]["lines"])


def draw_closing(canvas, t):
    a = env(t, SPEECH_OUT_END - 0.35, HOLD_END - 0.2, 0.7, 0.9)
    if a <= 0:
        return
    rise = 8 * (1 - ease_out((t - SPEECH_OUT_END + 0.35) / 1.0))
    paste(canvas, hero_sprite(CLOSE_LINES, 70, 900), CX, 1250 + rise, a)


def graphics_presence(t):
    p = max(env(t, LOOP_IN - 0.5, LOOP_OUT + 0.3, 0.6, 0.7),
            env(t, BT_IN - 0.5, UR_OUT + 0.3, 0.5, 0.7),
            env(t, FELT_IN - 0.4, NM_OUT + 0.3, 0.5, 0.7),
            env(t, RT_IN - 0.5, RT_OUT + 0.3, 0.6, 0.7),
            env(t, SPEECH_OUT_END - 0.6, HOLD_END, 0.8, 0.8))
    return p


# ===================================================================== practice
L = R.make_layout(dict(W=W, H=H))
PCX, PCY = L["orb_cx"], L["orb_cy"]


@lru_cache(maxsize=None)
def practice_assets():
    return R.build_assets(L)


SAFE = PRACTICE["safety"]
P_CUES = PRACTICE["cues"]
SAFE_IN = PRACTICE_IN + PRACTICE["fade_in"] + 0.15
SAFE_OUT = O(90.42) - 0.35
ORB_IN = SAFE_OUT - 0.1


def practice_alpha(t):
    a = smooth((t - PRACTICE_IN) / PRACTICE["fade_in"])
    b = 1 - smooth((t - PRACTICE_OUT) / PRACTICE["fade_out"])
    return min(a, b)


def orb_scale(t):
    s = 0.80
    for c in P_CUES:
        if c["at"] == "timer":
            continue
        t0 = O(c["at"])
        if t >= t0:
            u = R.ease_in_out(clamp((t - t0) / c["dur"]))
            s = c["orb"][0] + (c["orb"][1] - c["orb"][0]) * u
    return s


def cue_windows():
    """[(label, t_in, t_out)] for the stage cues."""
    out = []
    timed = [c for c in P_CUES]
    for i, c in enumerate(timed):
        t0 = TIMER_START if c["at"] == "timer" else O(c["at"])
        if c["at"] == "timer":
            t1 = TIMER_END
        else:
            nxt = timed[i + 1] if i + 1 < len(timed) else None
            t_next = (TIMER_START if nxt and nxt["at"] == "timer" else O(nxt["at"])) if nxt else t0 + 4
            t1 = min(t_next, t0 + c["dur"] + 1.6)
        out.append((c["label"], t0, t1))
    return out


CUE_WIN = cue_windows()


@lru_cache(maxsize=None)
def practice_static():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    R.text_center(d, CX, L["eyebrow_y"], PRACTICE["eyebrow"], R.manrope(L["eyebrow_size"], 600),
                  OFF, track=L["eyebrow_track"])
    R.text_center(d, CX, L["sub_y"], PRACTICE["sub"], R.manrope(L["sub_size"], 400), R.MUTED)
    R.text_center(d, CX, L["brand_y"], "The Breath Reset", R.serif(L["brand_size"]), OFF)
    R.brand_pillars(d, CX, L["brand_sub_y"], "retrain", L["brand_sub_size"],
                    L["brand_sub_track"])
    return img


@lru_cache(maxsize=None)
def safety_layer():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((CX, 640), SAFE["title"], font=serif(78), fill=OFF, anchor="mm")
    d.line([(CX - 46, 716), (CX + 46, 716)], fill=SAGE_DARK, width=2)
    y = 800
    f = manrope(35, 500)
    muted_from = SAFE.get("muted_from")
    for i, line in enumerate(SAFE["lines"]):
        assert d.textlength(line, font=f) < 900, line
        fill = MUTED if muted_from is not None and i >= muted_from else OFF
        d.text((CX, y), line, font=f, fill=fill, anchor="mm")
        y += 50 if not line.rstrip().endswith(".") else 76
    d.text((CX, y + 46), SAFE["footer"], font=manrope(31, 500), fill=SAGE_BRIGHT,
           anchor="mm")
    return img


@lru_cache(maxsize=None)
def stage_label(text):
    return label(text, 34, 600, OFF, 12.0, halo=0)


@lru_cache(maxsize=None)
def timer_sprite(secs):
    """'00:SS' in light Manrope, every digit centred in a fixed cell so the
    numbers never shuffle sideways as they change."""
    fnt = manrope(168, 250)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    cell = max(d.textlength(str(k), font=fnt) for k in range(10)) + 4
    colon = d.textlength(":", font=fnt) + 18
    text = f"{secs // 60:02d}:{secs % 60:02d}"
    width = cell * 4 + colon
    asc, desc = fnt.getmetrics()
    img = Image.new("RGBA", (int(width) + 2 * HALO_PAD, asc + desc + 2 * HALO_PAD),
                    (0, 0, 0, 0))
    dd = ImageDraw.Draw(img)
    x = HALO_PAD
    mid = HALO_PAD + (asc + desc) / 2
    for ch in text:
        w = colon if ch == ":" else cell
        dd.text((x + w / 2, mid - (8 if ch == ":" else 0)), ch, font=fnt, fill=OFF,
                anchor="mm")
        x += w
    return with_halo(img, 0.35, blur=16)


@lru_cache(maxsize=None)
def line_sprite(text, kind):
    if kind == "serif":
        return hero_sprite(text, 60, 900, halo=0.4)
    if kind == "strong":
        return text_sprite(text, 33, 550, OFF, halo=0.4)
    return text_sprite(text, 29, 500, MUTED, halo=0.4)


FADE_FRAMES = 6


def practice_frame(t, fi):
    A = practice_assets()
    BASE, ORB_IMG, GLOW_L, MIST = A["BASE"], A["ORB_IMG"], A["GLOW_L"], A["MIST"]
    hold = fi >= TIMER_START_FRAME
    orb_a = smooth((t - ORB_IN) / 1.4)
    s = orb_scale(t)
    b = clamp((s - 0.70) / 0.30)
    if hold:
        b = 0.32 + 0.02 * math.sin(t * 0.45)
    canv = BASE.copy()
    gd = int(L["glow_base"] * (0.82 + 0.26 * b))
    glow_a = np.asarray(GLOW_L.resize((gd, gd), Image.BILINEAR), float) / 255.0
    R.add_sprite(canv, glow_a, PCX, PCY, R.SAGE, (0.22 + 0.60 * b) * (0.25 + 0.75 * orb_a), W, H)
    for pt in MIST:
        wob = math.sin(t * pt["wobSpeed"] + pt["phase"]) * pt["wobAmp"]
        slow = ((t * pt["drift"] * 30) % 80) - 40
        y = pt["y"] - b * 70 + slow
        R.add_sprite(canv, pt["spr"], pt["x"] + wob, y, R.SAGE_LT,
                     pt["baseAlpha"] * (0.35 + 0.65 * b) * (0.4 + 0.6 * orb_a), W, H)
    img = Image.fromarray(np.clip(canv, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(mid)
    ob = L["orb_base"]
    for frac, base_op, sc0, sc1, addop in [(1.12, 0.10, 0.92, 0.16, 0.32),
                                           (1.34, 0.06, 0.90, 0.18, 0.22),
                                           (1.60, 0.03, 0.88, 0.20, 0.14)]:
        rr = (ob / 2) * frac * (sc0 + sc1 * b)
        op = (base_op + addop * b) * orb_a
        d.ellipse([PCX - rr, PCY - rr, PCX + rr, PCY + rr],
                  outline=(143, 165, 138, int(op * 255)), width=2)
    if hold:
        # a soft light wandering on the inner ring: movement, not a clock hand
        ga = smooth((t - TIMER_START) / 1.5) * (1 - 0.6 * smooth((t - TIMER_END) / 0.8))
        rr = (ob / 2) * 1.12 * (0.92 + 0.16 * b)
        ang = -90 + 46 * math.sin(2 * math.pi * t / 17.0) + 28 * math.sin(2 * math.pi * t / 10.3 + 1.1)
        for k in range(14):
            da = (k - 6.5) * 3.2
            fall = math.exp(-((k - 6.5) / 4.2) ** 2)
            d.arc([PCX - rr, PCY - rr, PCX + rr, PCY + rr], ang + da, ang + da + 3.4,
                  fill=(198, 214, 190, int(150 * fall * ga)), width=3)
    od = int(ob * s)
    orb = ORB_IMG.resize((od, od), Image.BILINEAR)
    # the core steps back while the digits sit on it
    oa = orb_a * (1 - 0.35 * smooth((t - TIMER_START) / 0.8))
    if oa < 0.997:
        orb.putalpha(orb.getchannel("A").point(lambda v: int(v * oa)))
    mid.alpha_composite(orb, (PCX - od // 2, PCY - od // 2))
    img.alpha_composite(mid)

    img.alpha_composite(practice_static())
    sa = env(t, SAFE_IN, SAFE_OUT, 0.6, 0.5)
    if sa > 0:
        img.alpha_composite(fade_layer(safety_layer(), sa))

    for text, t0, t1 in CUE_WIN:
        a = env(t, t0, t1, 0.45, 0.5)
        if text == "HOLD":
            a = smooth((t - t0) / 0.45) * (1 - smooth((t - t1) / 0.5))
        paste(img, stage_label(text), CX, 1296, a, anchor="mm")

    if fi >= TIMER_START_FRAME - FADE_FRAMES:
        # fully drawn on the start frame itself, reading 00:00
        secs = timer_seconds(max(fi, TIMER_START_FRAME))
        ta = smooth((fi - TIMER_START_FRAME + FADE_FRAMES) / FADE_FRAMES)
        dim = 1 - 0.55 * smooth((t - TIMER_END) / 0.6)
        paste(img, timer_sprite(secs), PCX, PCY - 4, ta * dim)
        da = env(t, TIMER_START + 0.8, TIMER_END, 0.7, 0.45)
        l1, l2 = TIMER["during"]
        paste(img, line_sprite(l1, "strong"), CX, 1392, da)
        paste(img, line_sprite(l2, "muted"), CX, 1442, da)
        ea = smooth((t - TIMER_END - 0.25) / 0.7)
        e1, e2 = TIMER["end"]
        paste(img, line_sprite(e1, "serif"), CX, 1380, ea)
        paste(img, line_sprite(e2, "muted"), CX, 1452, ea)
    return img


# ---------------------------------------------------------------- end card
def radial_glow(size, color, peak_alpha):
    layer = Image.new("L", (64, 64), 0)
    px = layer.load()
    c = 31.5
    for yy in range(64):
        for xx in range(64):
            r = math.hypot(xx - c, yy - c) / c
            px[xx, yy] = int(peak_alpha * max(0.0, 1.0 - r) ** 2.2)
    glow = Image.new("RGBA", (size, size), color + (0,))
    glow.putalpha(layer.resize((size, size), Image.BICUBIC))
    return glow


@lru_cache(maxsize=None)
def end_card():
    """Same card as the founder, quiet-breathing and reflection videos, with
    the handle under it."""
    img = Image.new("RGBA", (W, H), BG + (255,))
    cy = 900
    img.alpha_composite(radial_glow(1600, (92, 112, 88), 66), (CX - 800, cy - 800))
    d = ImageDraw.Draw(img)
    d.text((CX, cy), "The Breath Reset", font=serif(104), fill=OFF, anchor="mm")
    d.text((CX, cy + 104), "Relax. Retrain. Release.", font=serif(58, True),
           fill=SAGE, anchor="mm")
    rule_y = cy + 186
    d.line([(CX - 46, rule_y), (CX + 46, rule_y)], fill=SAGE_DARK, width=2)
    sub = manrope(27, 600)
    for i, line in enumerate(["Follow for simple breathwork practices",
                              "and nervous system education."]):
        d.text((CX, rule_y + 62 + i * 40), line, font=sub, fill=(172, 164, 150),
               anchor="mm")
    handle = label(EDIT["end_card"]["handle"], 27, 650, SAGE_BRIGHT, 2.5, halo=0)
    img.alpha_composite(handle, (int(CX - handle.width / 2), int(rule_y + 196 - handle.height / 2)))
    return img


# ------------------------------------------------------------------ source
def grade_filter():
    g = EDIT["grade"]
    w = float(g.get("warmth", 0.0))
    return (f"eq=saturation={g['saturation']}:contrast={g['contrast']}"
            f":brightness={g['brightness']}:gamma={g.get('gamma', 1.0)},"
            f"colorbalance=rs={w * 0.5:.3f}:bs={-w * 0.6:.3f}"
            f":rm={w * 0.35:.3f}:bm={-w * 0.45:.3f}:pl=1")


def decode_cmd(start=None, frames=None):
    vf = f"unsharp=5:5:0.45:5:5:0,{grade_filter()},format=rgb24"
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", SOURCE, "-vf", vf, "-an"]
    if frames is not None:
        cmd += ["-frames:v", str(frames)]
    return cmd + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]


FRAME_BYTES = SRC_W * SRC_H * 3
SETTLE_IDX = int(round(TAIL["settle_frame"] * FPS))


class Reader:
    """Sequential source reader. The timeline only ever moves forward in the
    source, so cuts just skip frames. Keeps the settle frame for the tail."""

    def __init__(self):
        self.proc = subprocess.Popen(decode_cmd(), stdout=subprocess.PIPE)
        self.next_idx = 0
        self.cur = None
        self.settle = None

    def get(self, idx):
        while self.next_idx <= idx:
            buf = self.proc.stdout.read(FRAME_BYTES)
            if len(buf) < FRAME_BYTES:
                break
            self.cur = np.frombuffer(buf, np.uint8).reshape(SRC_H, SRC_W, 3)
            if self.next_idx == SETTLE_IDX:
                self.settle = self.cur
            self.next_idx += 1
        return self.cur


def source_array(reader, t):
    if t >= SPEECH_OUT_END:
        last = reader.cur
        u = smooth((t - SPEECH_OUT_END) / TAIL["settle_xfade"])
        settle = reader.settle if reader.settle is not None else last
        if u >= 1:
            return settle
        return (last * (1 - u) + settle * u).astype(np.uint8)
    s, _ = src_time(t)
    return reader.get(int(round(s * FPS)))


def reframe(arr, t):
    zoom, dx = framing(t)
    img = Image.fromarray(arr)
    return img.resize((W, H), Image.LANCZOS, box=crop_box(zoom, dx))


# ------------------------------------------------------------------ compose
def compose_head(frame, t):
    img = frame.convert("RGBA")
    img.alpha_composite(base_overlay())
    g = graphics_presence(t)
    if g > 0.01:
        img.alpha_composite(scrim("diag", round(g * LEVELS)))
    hero = hero_presence(t) * (1 - g)
    if hero > 0.01:
        img.alpha_composite(scrim("hero", round(hero * LEVELS)))
    draw_start(img, t)
    st = Stroke()
    draw_loop(img, t, st)
    draw_bolt_title(img, t, st)
    draw_urge(img, t, st)
    draw_felt(img, t, st)
    draw_not_max(img, t, st)
    draw_routine(img, t, st)
    st.onto(img)
    draw_closing(img, t)
    return img


def compose(frame, t, fi):
    """frame: reframed RGB talking head at t (None when fully hidden)."""
    p = practice_alpha(t)
    if p >= 0.999:
        img = practice_frame(t, fi)
    else:
        img = compose_head(frame, t)
        if p > 0.001:
            img = Image.blend(img, practice_frame(t, fi), p)
    for sprite, cy, a in caption_states(t):
        paste(img, sprite, CX, cy, a)

    dark = smooth((t - (HOLD_END - TAIL["fade_to_dark"])) / TAIL["fade_to_dark"])
    if dark > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), BG + (int(255 * dark),)))
    ec = smooth((t - END_CARD_START) / 0.9)
    if ec > 0:
        img.alpha_composite(fade_layer(end_card(), ec))
    return img.convert("RGB")


def needs_head(t):
    return practice_alpha(t) < 0.999 and t < END_CARD_START + 1.0


# -------------------------------------------------------------------- render
def render(preview=False):
    if not os.path.exists(MIX):
        sys.exit("Run tmp/make_bolt_score_audio.py first (mix missing)")
    out_h = 960 if preview else H
    out_w = out_h * 9 // 16
    out_path = FINAL.replace(".mp4", "-preview.mp4") if preview else FINAL
    enc_vf = (f"scale={out_w}:{out_h}:flags=lanczos:out_color_matrix=bt709:out_range=tv,"
              "format=yuv420p")
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-i", MIX,
         "-map", "0:v", "-map", "1:a", "-vf", enc_vf,
         "-c:v", "libx264", "-preset", "veryfast" if preview else "slow",
         "-crf", "23" if preview else "17", "-profile:v", "high",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{TOTAL_DUR:.3f}",
         "-movflags", "+faststart", out_path],
        stdin=subprocess.PIPE)
    reader = Reader()
    n_frames = int(round(TOTAL_DUR * FPS))
    blank = Image.new("RGB", (W, H))
    t0 = time.time()
    for i in range(n_frames):
        t = i / FPS
        if needs_head(t):
            frame = reframe(source_array(reader, t), t)
        else:
            frame = blank
        enc.stdin.write(compose(frame, t, i).tobytes())
        if i % 300 == 0:
            print(f"  {t:6.1f}s / {TOTAL_DUR:.0f}s  ({time.time() - t0:4.0f}s elapsed)",
                  flush=True)
    enc.stdin.close()
    enc.wait()
    reader.proc.kill()
    mb = os.path.getsize(out_path) / 1e6
    print(f"saved {os.path.relpath(out_path, ROOT)}  ({mb:.1f} MB, "
          f"{time.time() - t0:.0f}s)")


def grab(src_t):
    raw = subprocess.run(decode_cmd(start=min(src_t, SRC_DUR - 0.05), frames=1),
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw[:FRAME_BYTES], np.uint8).reshape(SRC_H, SRC_W, 3)


def stills(times):
    os.makedirs(STILL_DIR, exist_ok=True)
    for t in times:
        fi = int(round(t * FPS))
        if not needs_head(t):
            frame = Image.new("RGB", (W, H))
        elif t >= SPEECH_OUT_END:
            frame = reframe(grab(TAIL["settle_frame"]), t)
        else:
            frame = reframe(grab(src_time(t)[0]), t)
        out = os.path.join(STILL_DIR, f"t{t:06.2f}.png")
        compose(frame, t, fi).resize((540, 960), Image.LANCZOS).save(out)
        print("saved", os.path.relpath(out, ROOT))


# --------------------------------------------------------------------- cover
COVER_SRC = float(os.environ.get("BOLT_COVER_TIME", 0.0))
COVER_HEADLINE = ("A 30-second", "|breathing check|")


def cover():
    """Instagram cover: a graded still, type inside the 4:5 grid crop --
    same treatment as the reflection and quiet-breathing covers."""
    from PIL import ImageEnhance
    arr = grab(COVER_SRC)
    t = O(COVER_SRC)
    img = reframe(arr, t)
    img = ImageEnhance.Brightness(img).enhance(0.86).convert("RGBA")
    img.alpha_composite(base_overlay())
    img.alpha_composite(scrim("start", LEVELS))
    lockup(img, COVER_HEADLINE, 84, 104)
    img.convert("RGB").save(COVER, "PNG")
    print("saved", os.path.relpath(COVER, ROOT))


def default_stills():
    return sorted({0.0, 2.0, O(9.0), O(14.5), O(17.2), O(23.6), O(25.4), O(30.0),
                   O(45.5), O(52.0), O(55.0), O(58.6), O(61.2), O(64.0), O(67.5),
                   O(75.0), O(87.6), PRACTICE_IN + 0.5, SAFE_IN + 2.0, O(92.5), O(95.5),
                   O(98.5), TIMER_START + 0.2, TIMER_START + 6.0, TIMER_START + 17.0,
                   TIMER_END - 0.05, TIMER_END + 1.5, PRACTICE_OUT + 0.5, O(117.5),
                   O(121.0), O(130.0), SPEECH_OUT_END + 1.2, END_CARD_START + 2.0})


if __name__ == "__main__":
    for _, _, text in CUES:
        hero_sprite(text) if is_hero(text) else plain_sprite(text)
    print(f"{len(CUES)} captions, total {TOTAL_DUR:.2f}s; timer {TIMER_START:.3f} -> "
          f"{TIMER_END:.3f}s; practice {PRACTICE_IN:.2f} -> {PRACTICE_OUT:.2f}s")
    spec = os.environ.get("BOLT_STILLS")
    if spec:
        stills(default_stills() if spec == "1" else [float(x) for x in spec.split(",")])
    elif os.environ.get("BOLT_COVER"):
        cover()
    else:
        render(preview=bool(os.environ.get("BOLT_PREVIEW")))
