#!/usr/bin/env python3
"""
The Breath Reset — Eventbrite banner: "The Year End Reset" (Bondi).

Eventbrite shows the banner at 2:1 (2160x1080) and also crops a centred
1:1 square from it, so every bit of type lives inside the middle 1080px.
The photo fills the full width (cropped to a strip through the room), darkened
only behind the type.

Edit EVENT below and re-run:  python3 tmp/make_event_year_end_reset.py
Outputs -> assets/events/year-end-reset/banner.jpg
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

EVENT = dict(
    title_a="The Year End", title_b="Reset",
    kicker="BONDI BREAKTHROUGH BREATHWORK",
    tagline="Breathwork, music & reflection to close out the year.",
    info=[("WEDNESDAY", "16 December"),
          ("TIME", "6:15 – 8:45pm"),
          ("WHERE", "Om House, Bondi")],
    badge="LIMITED TO 12 PLACES",
)

SAGE_T    = (143, 165, 138)
SAGE_DARK = (95, 116, 94)
OFF       = (239, 231, 217)
MUTED     = (196, 188, 174)

HERE  = os.path.dirname(os.path.abspath(__file__))
ROOT  = os.path.dirname(HERE)
FONTS = os.path.join(ROOT, "breathing-reel", "fonts")
DIR   = os.path.join(ROOT, "assets", "events", "year-end-reset")
PHOTO = os.path.join(DIR, "year-end-reset-room.jpg")
LOGO  = os.path.join(ROOT, "assets", "brand", "logo.png")

def font(name, size): return ImageFont.truetype(os.path.join(FONTS, name), size)
def manrope(size, w=500):
    f = font("Manrope.ttf", size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def serif(size, it=False):
    return font("InstrumentSerif-Italic.ttf" if it else "InstrumentSerif-Regular.ttf", size)

def tracked_w(d, text, fnt, track):
    return sum(d.textlength(c, font=fnt) + track for c in text) - track

def tracked(d, x, y, text, fnt, fill, track):
    for c in text:
        d.text((x, y), c, font=fnt, fill=fill); x += d.textlength(c, font=fnt) + track

def tracked_c(d, cx, y, text, fnt, fill, track):
    tracked(d, cx - tracked_w(d, text, fnt, track) / 2, y, text, fnt, fill, track)

W, H = 2160, 1080
CX = W / 2
PHOTO_TOP = 360  # y in the original photo where the 2:1 strip starts

def background():
    ph = Image.open(PHOTO).convert("RGB")

    s = W / ph.width
    bg = ph.resize((W, round(ph.height * s)), Image.LANCZOS)
    top = round(PHOTO_TOP * s)
    bg = bg.crop((0, top, W, top + H))
    bg = bg.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))

    canv = np.asarray(bg, float)
    yy, xx = np.mgrid[0:H, 0:W]
    # dark behind the type in the centre square, opening up to the full photo at the sides
    r = np.hypot((xx - CX) / 640, (yy - H * 0.48) / 620)
    shade = 0.72 - 0.52 * np.clip((r - 0.45) / 0.9, 0, 1)
    edge = np.clip(1 - np.abs(yy - H / 2) / (H / 2), 0, 1)
    shade = np.maximum(shade, 0.35 * (1 - edge) ** 2)
    canv *= (1 - shade[..., None])
    canv = canv * 0.92 + np.array([16, 13, 11]) * 0.08
    canv += np.random.RandomState(11).randn(H, W)[..., None] * 4
    return Image.fromarray(np.clip(canv, 0, 255).astype(np.uint8)).convert("RGBA")

def render():
    img = background()
    d = ImageDraw.Draw(img)
    e = EVENT

    bf = manrope(24, 600)
    label = "THE BREATH RESET"
    lw = 56 + 18 + tracked_w(d, label, bf, 7)
    lx = CX - lw / 2
    logo = Image.open(LOGO).convert("RGBA").resize((56, 56), Image.LANCZOS)
    img.alpha_composite(logo, (round(lx), 96))
    tracked(d, lx + 74, 112, label, bf, SAGE_T, 7)

    d.text((CX, 190), e["title_a"], font=serif(136), fill=OFF, anchor="ma")
    d.text((CX, 305), e["title_b"], font=serif(184, it=True), fill=SAGE_T, anchor="ma")

    tracked_c(d, CX, 528, e["kicker"], manrope(23, 600), MUTED, 7)
    d.line([(CX - 36, 584), (CX + 36, 584)], fill=SAGE_DARK, width=2)
    d.text((CX, 608), e["tagline"], font=serif(40, it=True), fill=OFF, anchor="ma")

    lab, vf, gap = manrope(18, 700), serif(44), 76
    widths = [max(d.textlength(v, font=vf), tracked_w(d, l, lab, 5)) for l, v in e["info"]]
    x = CX - (sum(widths) + gap * (len(widths) - 1)) / 2
    iy = 720
    for i, ((l, v), w) in enumerate(zip(e["info"], widths)):
        ccx = x + w / 2
        if i:
            d.line([(x - gap / 2, iy + 4), (x - gap / 2, iy + 86)], fill=(110, 100, 88), width=1)
        tracked_c(d, ccx, iy, l, lab, SAGE_T, 5)
        d.text((ccx, iy + 34), v, font=vf, fill=OFF, anchor="ma")
        x += w + gap

    bfont = manrope(19, 700)
    bw = tracked_w(d, e["badge"], bfont, 5) + 64
    bx0, by0, bh = CX - bw / 2, 880, 58
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=bh // 2,
                         fill=(16, 13, 11, 150), outline=(143, 165, 138, 210), width=2)
    img.alpha_composite(ov)
    tracked(d, bx0 + 32, by0 + 18, e["badge"], bfont, OFF, 5)

    out = os.path.join(DIR, "banner.jpg")
    img.convert("RGB").save(out, quality=92)
    print("saved", os.path.relpath(out, ROOT))

if __name__ == "__main__":
    render()
