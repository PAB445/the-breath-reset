#!/usr/bin/env python3
"""
The Breath Reset — Instagram carousel (7 frames, 1080x1350 / 4:5)
Essay launch: "A Year Without Purpose" (Beyond the Breath / Essays)

Run:  python3 tmp/make_essay_launch_carousel.py
Outputs -> output/essay-launch/carousel-01.png ... carousel-07.png,
           output/essay-launch/preview.jpg,
           output/essay-launch/essay-carousel.zip
"""
import math
import os
import zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350

# Palette (matches The Breath Reset dark warm-black + sage system)
BG, BG_LIFT, BG_DEEP = (16, 13, 11), (26, 21, 18), (10, 8, 7)
SAGE      = np.array([143, 165, 138], float)
SAGE_T    = (143, 165, 138)
SAGE_DARK = (95, 116, 94)
OFF       = (239, 231, 217)
MUTED     = (172, 164, 150)
CLAY      = (209, 144, 115)
WARMWHITE = np.array([232, 238, 226], float)

HERE  = os.path.dirname(os.path.abspath(__file__))
ROOT  = os.path.dirname(HERE)
FONTS = os.path.join(ROOT, "breathing-reel", "fonts")
OUT   = os.path.join(ROOT, "output", "essay-launch")
os.makedirs(OUT, exist_ok=True)

ORB_CX, ORB_CY = W // 2, 390
WAVE_Y = 558
TOTAL = 7


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def manrope(size, w=500):
    f = font("Manrope.ttf", size)
    try:
        f.set_variation_by_axes([w])
    except Exception:
        pass
    return f


def serif(size, it=False):
    return font("InstrumentSerif-Italic.ttf" if it else "InstrumentSerif-Regular.ttf", size)


# --------------------------- background + orb ------------------------
def radial_alpha(size, stops):
    c = (size - 1) / 2
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (size / 2)
    xs = [s[0] for s in stops]
    ys = [s[1] for s in stops]
    return np.clip(np.interp(r.ravel(), xs, ys).reshape(size, size), 0, 1)


def add_radial(canv, cx, cy, a2d, color, gain):
    ah, aw = a2d.shape
    x0, y0 = int(round(cx - aw / 2)), int(round(cy - ah / 2))
    cx0, cy0 = max(x0, 0), max(y0, 0)
    cx1, cy1 = min(x0 + aw, W), min(y0 + ah, H)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    sub = a2d[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    canv[cy0:cy1, cx0:cx1, :] += (sub[..., None] * gain) * color


def base_grad():
    c = np.array([W / 2, H * 0.29])
    yy, xx = np.mgrid[0:H, 0:W]
    maxd = np.hypot(max(c[0], W - c[0]), max(c[1], H - c[1]))
    r = np.sqrt((xx - c[0]) ** 2 + (yy - c[1]) ** 2) / maxd
    canv = np.zeros((H, W, 3), float)
    for i in range(3):
        canv[..., i] = np.interp(r.ravel(), [0, 0.46, 1],
                                 [BG_LIFT[i], BG[i], BG_DEEP[i]]).reshape(H, W)
    return canv


def orb(canv, cx, cy, r=260, glow=0.44, core=0.56):
    g = radial_alpha(int(r * 3), [(0, 0.55), (0.6, 0), (1, 0)])
    add_radial(canv, cx, cy, g, SAGE, glow)
    body = radial_alpha(int(r), [(0, 0.85), (0.3, 0.5), (0.55, 0.2),
                                 (0.72, 0.04), (0.82, 0), (1, 0)])
    add_radial(canv, cx, cy, body, SAGE, 0.85)
    c = radial_alpha(int(r * 0.7), [(0, 0.6), (0.3, 0.14), (0.5, 0), (1, 0)])
    add_radial(canv, cx, cy, c, WARMWHITE, core)


def finish(canv, seed=11):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / np.hypot(W / 2, H / 2)
    vig = np.clip((r - 0.52) / 0.48, 0, 1) ** 1.5
    canv *= (1 - 0.5 * vig[..., None])
    img = Image.fromarray(np.clip(canv, 0, 255).astype(np.uint8), "RGB")
    noise = np.random.RandomState(seed).randn(H, W) * 6
    arr = np.asarray(img, float) + noise[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


# --------------------------- overlays --------------------------------
def rings(img, cx, cy, radii_ops):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for rr, op in radii_ops:
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  outline=SAGE_T + (int(op * 255),), width=2)
    img.alpha_composite(ov)


def tick_ring(img, cx, cy, r_in, r_out, count=24, op=0.16):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(count):
        ang = (2 * math.pi * i / count) - math.pi / 2
        x0, y0 = cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)
        x1, y1 = cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)
        d.line([x0, y0, x1, y1], fill=SAGE_T + (int(op * 255),), width=2)
    img.alpha_composite(ov)


def wave(img, y0, amp, cycles, phase=0.0, op=0.38, x0=170, x1=W - 170):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    prev = None
    span = x1 - x0
    for x in range(x0, x1 + 1, 2):
        t = (x - x0) / span
        fade = math.sin(math.pi * t) ** 1.4
        y = y0 + amp * math.sin(2 * math.pi * cycles * t + phase) * (0.35 + 0.65 * fade)
        p = (x, y)
        if prev:
            d.line([prev, p], fill=SAGE_T + (int(op * fade * 255),), width=2)
        prev = p
    img.alpha_composite(ov)


def overlay(img, draw_fn):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(ov))
    img.alpha_composite(ov)


def a(op):
    return SAGE_T + (int(max(0.0, min(1.0, op)) * 255),)


def progress_dial(img, cx, cy, r_in, r_out, count, filled, op_on=0.55, op_off=0.10):
    """A ring of ticks, the first `filled` fraction lit: rest being scored."""
    def draw(d):
        lit = int(round(count * filled))
        for i in range(count):
            ang = 2 * math.pi * i / count - math.pi / 2
            x0, y0 = cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)
            x1, y1 = cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)
            d.line([x0, y0, x1, y1], fill=a(op_on if i < lit else op_off), width=3)
    overlay(img, draw)


def dissolving_list(img, cx, cy, rows=5, row_h=46, width=330, seed=4):
    """A checklist whose rows break into drifting dots: deleted resolutions."""
    rng = np.random.RandomState(seed)
    x0 = cx - width / 2

    def draw(d):
        for r in range(rows):
            y = cy - (rows - 1) * row_h / 2 + r * row_h
            d.rectangle([x0, y - 9, x0 + 18, y + 9], outline=a(0.26), width=2)
            bar_len = width - 44 - rng.randint(0, 110)
            break_at = bar_len * (0.25 + 0.3 * rng.random())
            d.line([x0 + 34, y, x0 + 34 + break_at, y], fill=a(0.30), width=3)
            for k in range(14):
                t = k / 13
                px = x0 + 34 + break_at + t * (bar_len - break_at) + rng.randn() * 4
                py = y - t * t * (40 + rng.random() * 50) + rng.randn() * 3
                rad = 2.6 * (1 - 0.6 * t)
                d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=a(0.32 * (1 - t) + 0.04))
    overlay(img, draw)


def thought_list(img, x, y_top, lines=3, gap=26, op=0.34):
    """Little to-do dashes rising above an orb: planning the day."""
    def draw(d):
        for i in range(lines):
            y = y_top - i * gap
            w = [92, 70, 50][i % 3]
            fade = op * (1 - i * 0.28)
            d.ellipse([x - w / 2 - 12, y - 3, x - w / 2 - 6, y + 3], fill=a(fade))
            d.line([x - w / 2, y, x + w / 2, y], fill=a(fade), width=3)
    overlay(img, draw)


def exam_scale(img, cx, cy, half=230, y=None):
    """A ruler under the orb plus corner brackets: life under assessment."""
    y = WAVE_Y if y is None else y

    def draw(d):
        x0, x1 = cx - half * 1.6, cx + half * 1.6
        d.line([x0, y, x1, y], fill=a(0.30), width=2)
        n = 32
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            h = 22 if i % 8 == 0 else (13 if i % 4 == 0 else 7)
            d.line([x, y, x, y - h], fill=a(0.32 if i % 8 == 0 else 0.20), width=2)
        d.polygon([(cx, y + 6), (cx - 9, y + 20), (cx + 9, y + 20)], fill=a(0.5))
        s, L_ = 150, 34
        for sx in (-1, 1):
            for sy in (-1, 1):
                bx, by = cx + sx * s, cy + sy * s
                d.line([bx, by, bx - sx * L_, by], fill=a(0.34), width=2)
                d.line([bx, by, bx, by - sy * L_], fill=a(0.34), width=2)
    overlay(img, draw)


def dashed_ring(d, cx, cy, r, op, dash_deg=6, gap_deg=6, width=2):
    ang = 0.0
    while ang < 360:
        d.arc([cx - r, cy - r, cx + r, cy + r], ang, min(ang + dash_deg, 360), fill=a(op), width=width)
        ang += dash_deg + gap_deg


def expectation_rings(img, cx, cy, radii_ops):
    """Dashed outlines of a bigger self around a small orb: 'how will you scale it?'"""
    overlay(img, lambda d: [dashed_ring(d, cx, cy, r, op) for r, op in radii_ops])


def free_particles(img, cx, cy, n=22, spread=380, seed=9):
    """Loose motes wandering away from the orb, unbounded."""
    rng = np.random.RandomState(seed)

    def draw(d):
        for _ in range(n):
            ang = rng.random() * 2 * math.pi
            dist = 120 + rng.random() * spread * 0.55
            px, py = cx + math.cos(ang) * dist * 1.25, cy + math.sin(ang) * dist * 0.72
            rad = 1.6 + rng.random() * 2.4
            d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=a(0.14 + 0.28 * rng.random()))
    overlay(img, draw)


def open_ring(img, cx, cy, r, gap_start=-70, gap_end=-20, op=0.30):
    """A circle left unfinished, with a dot at its leading edge: watch this space."""
    def draw(d):
        d.arc([cx - r, cy - r, cx + r, cy + r], gap_end, 360 + gap_start, fill=a(op), width=2)
        ang = math.radians(gap_start)
        px, py = cx + r * math.cos(ang), cy + r * math.sin(ang)
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=a(op + 0.3))
    overlay(img, draw)


# --------------------------- typography ------------------------------
def center_tracked(d, cy, text, fnt, fill, track, cx=None):
    cx = W / 2 if cx is None else cx
    w = sum(d.textlength(c, font=fnt) + track for c in text) - track
    x = cx - w / 2
    for c in text:
        d.text((x, cy), c, font=fnt, fill=fill)
        x += d.textlength(c, font=fnt) + track


def wrap(d, text, fnt, max_w):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) > max_w and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def line_h(it):
    return it["lh"] + it.get("gap", 0)


def draw_block(d, items, center_y):
    total = sum(line_h(it) for it in items)
    y = center_y - total / 2
    for it in items:
        cx = it.get("cx", W / 2)
        if it["kind"] == "track":
            center_tracked(d, y, it["text"], it["font"], it["fill"], it["track"], cx=cx)
        else:
            d.text((cx, y), it["text"], font=it["font"], fill=it["fill"], anchor="ma")
        y += line_h(it)


def L(text, fnt, fill, lh, gap=0):
    return dict(kind="line", text=text, font=fnt, fill=fill, lh=lh, gap=gap)


def T(text, fnt, fill, track, lh, gap=0):
    return dict(kind="track", text=text, font=fnt, fill=fill, track=track, lh=lh, gap=gap)


def para(d, text, fnt, fill, lh, max_w=860, gap=0):
    lines = wrap(d, text, fnt, max_w)
    return [L(ln, fnt, fill, lh, gap if i == len(lines) - 1 else 0)
            for i, ln in enumerate(lines)]


def f_eyebrow(): return manrope(21, 600)
def f_head(it=False): return serif(84, it)
def f_body(): return manrope(34, 400)
def f_sig(): return serif(42, True)


def default_orb(canv):
    orb(canv, ORB_CX, ORB_CY, r=255, glow=0.45, core=0.58)


def build_slide(idx, overlay_fn, items_fn, region_y=945, art_fn=default_orb):
    canv = base_grad()
    art_fn(canv)
    img = finish(canv, seed=10 + idx)
    if overlay_fn:
        overlay_fn(img)

    d = ImageDraw.Draw(img)
    center_tracked(d, 74, "THE BREATH RESET", manrope(22, 600), SAGE_DARK, 6)
    center_tracked(d, 1258, f"{idx:02d}  /  {TOTAL}", manrope(20, 500), (110, 104, 95), 4)

    draw_block(d, items_fn(d), region_y)
    out = os.path.join(OUT, f"carousel-{idx:02d}.png")
    img.convert("RGB").save(out)
    print("saved", os.path.relpath(out, ROOT))
    return out


def make_preview(slide_paths):
    tw, th = 270, 338
    sheet = Image.new("RGB", (tw * 4, th * 2), BG)
    cells = list(slide_paths)
    story_path = os.path.join(OUT, "story.png")
    if os.path.exists(story_path):
        cells.append(story_path)

    for i, path in enumerate(cells[:8]):
        im = Image.open(path).convert("RGB")
        # Fit preserving aspect ratio (carousel is 4:5 = 270x337.5; story is 9:16)
        scale = min(tw / im.width, th / im.height)
        nw, nh = int(round(im.width * scale)), int(round(im.height * scale))
        im_r = im.resize((nw, nh), Image.LANCZOS)
        x = (i % 4) * tw + (tw - nw) // 2
        y = (i // 4) * th + (th - nh) // 2
        sheet.paste(im_r, (x, y))

    prev_out = os.path.join(OUT, "preview.jpg")
    sheet.save(prev_out, quality=92)
    print("saved", os.path.relpath(prev_out, ROOT))


def make_zip(slide_paths):
    zip_out = os.path.join(OUT, "essay-carousel.zip")
    with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in slide_paths:
            zf.write(p, os.path.basename(p))
    print("saved", os.path.relpath(zip_out, ROOT))


def main():
    paths = []

    # 01 — The Hook (verbatim tension from Section 1)
    paths.append(build_slide(
        1,
        lambda img: progress_dial(img, ORB_CX, ORB_CY, 196, 222, count=36, filled=0.62),
        lambda d: [
            T("BEYOND THE BREATH  /  ESSAYS", f_eyebrow(), CLAY, 5, 34, gap=28),
            L("I wanted rest.", f_head(), OFF, 92),
            L("But I wanted the rest", f_head(), OFF, 92),
            L("to mean something.", f_head(True), SAGE_T, 92, gap=30),
            L("What happened when I gave up ‘purpose’ for a year.", f_body(), MUTED, 48),
        ],
        region_y=945,
    ))

    # 02 — The Catalyst (Section 1: relief -> dread)
    paths.append(build_slide(
        2,
        lambda img: dissolving_list(img, 700, ORB_CY, rows=5, row_h=48, width=320),
        lambda d: [
            L("I deleted my", f_head(), OFF, 90),
            L("2026 resolutions.", f_head(True), SAGE_T, 90, gap=34),
        ] + para(
            d,
            "Relief came first. Then dread: a tight chest, restless legs, "
            "scanning the room from the sofa for any task to make the day count.",
            f_body(), MUTED, 50, max_w=860,
        ),
        art_fn=lambda c: orb(c, 380, ORB_CY, r=235, glow=0.42, core=0.56),
        region_y=950,
    ))

    # 03 — The Everyday Mirror (Section 2: Sunday morning)
    paths.append(build_slide(
        3,
        lambda img: (wave(img, WAVE_Y, amp=8, cycles=1.2, phase=0.6, op=0.30),
                     thought_list(img, 700, 330, lines=3)),
        lambda d: [
            L("Even a Sunday morning", f_head(), OFF, 90),
            L("in bed had to count.", f_head(True), SAGE_T, 90, gap=34),
        ] + para(
            d,
            "My partner was right there. We had time to talk. "
            "Instead, I wanted to jump out of bed with a list of things we could do with the day.",
            f_body(), MUTED, 50, max_w=880,
        ),
        art_fn=lambda c: (orb(c, 455, 470, r=240, glow=0.40, core=0.56),
                          orb(c, 640, 486, r=170, glow=0.26, core=0.44)),
        region_y=950,
    ))

    # 04 — The Realisation (Section 2: life as an exam / scorecard)
    paths.append(build_slide(
        4,
        lambda img: exam_scale(img, ORB_CX, ORB_CY, half=230, y=WAVE_Y + 10),
        lambda d: [
            L("Purpose had turned", f_head(), OFF, 90),
            L("life into an exam.", f_head(True), SAGE_T, 90, gap=34),
        ] + para(
            d,
            "Humans aren’t knives or companies. Yet somewhere along the way, "
            "I started treating ‘purpose’ as a scorecard — proof I wasn’t wasting my life.",
            f_body(), MUTED, 50, max_w=880,
        ),
        region_y=950,
    ))

    # 05 — The Pressure (Section 4: leaving Google / scaling the agency)
    paths.append(build_slide(
        5,
        lambda img: expectation_rings(img, ORB_CX, ORB_CY, [(118, 0.30), (182, 0.20), (248, 0.11)]),
        lambda d: [
            L("A small, peaceful life", f_head(), OFF, 90),
            L("felt like not enough.", f_head(True), SAGE_T, 90, gap=34),
        ] + para(
            d,
            "When I left Google and started an agency, people kept asking how I’d scale it. "
            "As if work wasn’t just income — it was proof my life was going somewhere.",
            f_body(), MUTED, 50, max_w=880,
        ),
        art_fn=lambda c: orb(c, ORB_CX, ORB_CY, r=150, glow=0.30, core=0.46),
        region_y=950,
    ))

    # 06 — The Shift (Sections 3 & 5: curiosity over proof)
    paths.append(build_slide(
        6,
        lambda img: (free_particles(img, ORB_CX, ORB_CY, n=26, spread=420),
                     wave(img, WAVE_Y + 20, amp=14, cycles=0.95, phase=-0.4, op=0.30)),
        lambda d: [
            L("What if doing less", f_head(), OFF, 90),
            L("doesn’t leave us empty?", f_head(True), SAGE_T, 90, gap=34),
        ] + para(
            d,
            "I’m not against ambition. I just want what I build to come from "
            "curiosity and joy — not the quiet need to prove I deserve to exist.",
            f_body(), MUTED, 50, max_w=880,
        ),
        art_fn=lambda c: orb(c, ORB_CX, ORB_CY, r=320, glow=0.56, core=0.62),
        region_y=950,
    ))

    # 07 — The Essay CTA (title + actual lede + author)
    paths.append(build_slide(
        7,
        lambda img: open_ring(img, ORB_CX, ORB_CY, 196, gap_start=-62, gap_end=-28, op=0.30),
        lambda d: [
            T("BEYOND THE BREATH  /  ESSAYS", f_eyebrow(), CLAY, 5, 34, gap=24),
            L("A Year", f_head(), OFF, 90),
            L("Without Purpose", f_head(True), SAGE_T, 90, gap=32),
        ] + para(
            d,
            "What happens when I stop trying to prove my life is going somewhere? "
            "Read the essay at thebreathreset.com.au/essays.html.",
            f_body(), MUTED, 48, max_w=880, gap=22,
        ) + [
            L("Suraj Pabari", f_sig(), SAGE_T, 48),
        ],
        region_y=950,
    ))

    make_preview(paths)
    make_zip(paths)


if __name__ == "__main__":
    main()
