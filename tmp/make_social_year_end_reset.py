#!/usr/bin/env python3
"""
The Breath Reset — Instagram post (4:5) + story (9:16) for "The Year End Reset".

Same type, palette and room photo as the Eventbrite banner
(make_event_year_end_reset.py), so the event reads as one campaign.
The story keeps the top ~200px and bottom ~250px clear of Instagram's UI,
and leaves a gap above that for the link sticker.

Edit EVENT / layouts below and re-run:  python3 tmp/make_social_year_end_reset.py
Outputs -> assets/social/instagram/events/year-end-reset/post.png, story.png
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from make_event_year_end_reset import (
    EVENT, SAGE_T, SAGE_DARK, OFF, MUTED, ROOT, PHOTO, LOGO,
    manrope, serif, tracked, tracked_w, tracked_c,
)

HOOK = "How has your year really been?"
HOSTS = "WITH SURAJ & CHARLOTTE"
CTA_POST = "BOOK VIA EVENTBRITE  ·  LINK IN BIO"
INK = (21, 25, 22)
BG, BG_DEEP = np.array([18, 14, 12], float), np.array([9, 7, 6], float)
SAGE = np.array(SAGE_T, float)

OUT = os.path.join(ROOT, "assets", "social", "instagram", "events", "year-end-reset")
os.makedirs(OUT, exist_ok=True)

def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def background(W, H, L):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot(xx - W / 2, yy - H * 0.3) / np.hypot(W, H)
    canv = BG_DEEP + (BG - BG_DEEP) * smooth(1 - r / 0.7)[..., None]

    if "orb" in L:
        ox, oy, orr = L["orb"]
        g = smooth(1 - np.hypot(xx - ox, yy - oy) / orr) ** 1.6
        canv += g[..., None] * SAGE * 0.16

    ph = Image.open(PHOTO).convert("RGB")
    s = L["photo_w"] / ph.width
    ph = ph.resize((L["photo_w"], round(ph.height * s)), Image.LANCZOS)
    ph = ph.filter(ImageFilter.UnsharpMask(radius=2, percent=50, threshold=2))
    ph = ImageEnhance.Color(ph).enhance(1.05)
    pw, phh = ph.size
    x0, y0 = round((W - pw) / 2), L["photo_y"]
    a = np.asarray(ph, float)

    ys = np.arange(phh)[:, None]
    alpha = smooth(ys / L["fade_top"]) * smooth((phh - 1 - ys) / L["fade_bot"])
    alpha = np.repeat(alpha, pw, 1)

    sx0, sy0 = max(x0, 0), max(y0, 0)
    sx1, sy1 = min(x0 + pw, W), min(y0 + phh, H)
    pa = a[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0]
    al = alpha[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0][..., None]
    canv[sy0:sy1, sx0:sx1] = canv[sy0:sy1, sx0:sx1] * (1 - al) + pa * al

    stops = L["shade"]
    shade = np.interp(np.arange(H), [p for p, _ in stops], [v for _, v in stops])
    side = np.clip(np.abs(xx - W / 2) / (W / 2), 0, 1) ** 2 * 0.18
    canv *= (1 - np.clip(shade[:, None] + side, 0, 0.95))[..., None]

    if "orb" in L:
        img = Image.fromarray(np.clip(canv, 0, 255).astype(np.uint8)).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        ox, oy, orr = L["orb"]
        for mult, op in [(0.42, 0.16), (0.56, 0.10), (0.72, 0.06)]:
            rr = orr * mult
            d.ellipse([ox - rr, oy - rr, ox + rr, oy + rr],
                      outline=(*SAGE_T, int(op * 255)), width=2)
        img.alpha_composite(ov)
        canv = np.asarray(img.convert("RGB"), float)

    canv += np.random.RandomState(7).randn(H, W)[..., None] * 4
    return Image.fromarray(np.clip(canv, 0, 255).astype(np.uint8)).convert("RGBA")

def pill(img, cx, y, text, fnt, track, h, filled):
    d = ImageDraw.Draw(img)
    w = tracked_w(d, text, fnt, track) + 72
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    box = [cx - w / 2, y, cx + w / 2, y + h]
    if filled:
        od.rounded_rectangle(box, radius=h // 2, fill=(*SAGE_T, 255))
    else:
        od.rounded_rectangle(box, radius=h // 2, fill=(16, 13, 11, 160),
                             outline=(*SAGE_T, 210), width=2)
    img.alpha_composite(ov)
    asc, desc = fnt.getmetrics()
    tracked_c(d, cx, y + (h - asc) / 2 + 2, text, fnt, INK if filled else OFF, track)

def render(name, W, H, L):
    img = background(W, H, L)
    d = ImageDraw.Draw(img)
    e, cx = EVENT, W / 2

    bf = manrope(L["brand"], 600)
    if L.get("hosts"):
        tracked_c(d, cx, L["brand_y"], HOSTS, bf, SAGE_T, 7)
    else:
        label = "THE BREATH RESET"
        ls = round(L["brand"] * 2.3)
        lw = ls + 18 + tracked_w(d, label, bf, 7)
        lx = cx - lw / 2
        logo = Image.open(LOGO).convert("RGBA").resize((ls, ls), Image.LANCZOS)
        img.alpha_composite(logo, (round(lx), round(L["brand_y"] - (ls - L["brand"]) / 2 - 4)))
        tracked(d, lx + ls + 18, L["brand_y"], label, bf, SAGE_T, 7)

    if "hook_y" in L:
        d.text((cx, L["hook_y"]), HOOK, font=serif(L["hook"], it=True), fill=MUTED, anchor="ma")

    T = L["title"]
    ty, ry, RS = L["title_y"], L["title_y"] + 0.85 * T, round(1.35 * T)
    d.text((cx, ty), e["title_a"], font=serif(T), fill=OFF, anchor="ma")
    d.text((cx, ry), e["title_b"], font=serif(RS, it=True), fill=SAGE_T, anchor="ma")

    ky = ry + 1.2 * RS
    tracked_c(d, cx, ky, e["kicker"], manrope(L["kicker"], 600), MUTED, 7)
    d.line([(cx - 36, ky + 56), (cx + 36, ky + 56)], fill=SAGE_DARK, width=2)
    d.text((cx, ky + 80), e["tagline"], font=serif(L["tag"], it=True), fill=OFF, anchor="ma")

    lab, vf = manrope(L["info"] * 0.4, 700), serif(L["info"])
    widths = [max(d.textlength(v, font=vf), tracked_w(d, l, lab, 5)) for l, v in e["info"]]
    gap = min(76, (W - 2 * L["pad"] - sum(widths)) / 2)
    x = cx - (sum(widths) + 2 * gap) / 2
    iy = L["info_y"]
    for i, ((l, v), w) in enumerate(zip(e["info"], widths)):
        ccx = x + w / 2
        if i:
            d.line([(x - gap / 2, iy + 4), (x - gap / 2, iy + L["info"] * 1.9)],
                   fill=(120, 110, 96), width=1)
        tracked_c(d, ccx, iy, l, lab, SAGE_T, 5)
        d.text((ccx, iy + L["info"] * 0.78), v, font=vf, fill=OFF, anchor="ma")
        x += w + gap

    pill(img, cx, L["badge_y"], e["badge"], manrope(L["badge"], 700), 5,
         round(L["badge"] * 3), filled=False)
    if "cta_y" in L:
        pill(img, cx, L["cta_y"], CTA_POST, manrope(22, 700), 4, 84, filled=True)

    out = os.path.join(OUT, f"{name}.png")
    img.convert("RGB").save(out)
    print("saved", os.path.relpath(out, ROOT))

POST = dict(pad=70, brand=22, brand_y=72, hosts=True, title=118, title_y=128, kicker=21, tag=36,
            photo_w=1340, photo_y=0, fade_top=1, fade_bot=1,
            shade=[(0, 0.80), (430, 0.74), (600, 0.42), (820, 0.40),
                   (980, 0.72), (1350, 0.84)],
            info=44, info_y=980, badge=18, badge_y=1104, cta_y=1206)

STORY = dict(pad=70, brand=24, brand_y=210, hook=46, hook_y=290,
             title=150, title_y=370, kicker=23, tag=42,
             orb=(540, 560, 760),
             photo_w=1140, photo_y=640, fade_top=360, fade_bot=280,
             shade=[(0, 0), (640, 0.25), (980, 0.12), (1240, 0.22),
                    (1380, 0.62), (1920, 0.70)],
             info=50, info_y=1400, badge=20, badge_y=1545)

if __name__ == "__main__":
    import sys
    if "--story" in sys.argv or "--all" in sys.argv:
        render("story", 1080, 1920, STORY)
    render("post", 1080, 1350, POST)
