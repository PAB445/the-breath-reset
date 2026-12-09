# Six-week program launch: Instagram campaign

Launch-day assets for the six-week breathwork program (February 2028, Darlinghurst Community Centre, Thursday evenings). The program is the offer. The call to action everywhere, matching `program.html`, is **Register for the free intro session**. **Nothing here is published yet.** Every asset needs approval before it goes live.

## Files

| Path | What it is |
|------|------------|
| `carousel/slide-01.png` … `slide-06.png` | Pinned feed carousel, 1080 × 1350 (4:5). JPEG copies (quality 95) are next to them for upload |
| `story/story-3-free-session.png` | Story 3, 1080 × 1920. Has empty space for the native link sticker |
| `story/story-3-sticker-guide.png` | Reference only: Instagram's UI safe zones and where the sticker goes. **Don't publish** |
| `highlight/6-week-program-cover.png` | Highlight cover, 1080 × 1920 (upload as a Story-sized image) |
| `highlight/6-week-program-cover-square.png` | The same cover, 1080 × 1080, for tools that want a square |
| `preview/carousel-preview.png` | All six slides together |
| `preview/slide-1-grid-crop-check.png` | Slide 1 cropped to the 3:4 profile grid and the older 1:1 grid |
| `caption.txt` | Feed caption, ready to paste |
| `source/` | Editable source: `campaign.html` (copy and layout), `campaign.css` (styles), `render.js` (views), fonts and images |
| `build.sh` | Re-renders every deliverable from `source/` |

## Photography and handouts

- **Slide 3**: original `_NZF8488.jpg` (`tmp/ig-launch/originals/`), resized to `workshop-breathing-hand-on-chest.jpg`. Suraj breathes with eyes closed and a hand on his chest. The earlier choice, `DSCF1605.jpg` (`workshop-handing-out-notes.jpg`), is still in `source/images/`.
- **Story 3**: original `DSCF1634.jpg` from the same shoot. A participant breathes with a hand on her chest while Suraj guides the group.
- Both photos are only scaled and cropped. Faces and content are unchanged, with no retouching or generation. Story 3 adds a gradient overlay so the type stays readable.
- **Slide 5**: the three handouts are the original files from `assets/program/materials/`. They're placed with scaling, slight rotation and shadows only; their content is untouched. The Downshift sits in front and is the largest.

## Launch-day sequence

1. Confirm `program.html` is live and the registration form submits successfully. Send one real test entry.
2. Set the Instagram bio link to `https://www.thebreathreset.com.au/program.html`.
3. Publish the carousel (slides 1–6, in order) with `caption.txt`.
4. Pin the carousel to the profile.
5. **Story 1**: reshare the carousel to Stories using the paper-plane share button, then **Add to story**. This keeps the post tappable. Add these lines with Instagram's text tool, above or below the post:
   - Something I’ve been working on for the past few months.
   - Six weeks of breathing, learning and reconnecting with your body.
   - Tap to explore the program.
6. **Story 2**: post Suraj's talking-to-camera video (see below).
7. **Story 3**: upload `story-3-free-session.png`. Add a **Link** sticker pointing to `https://www.thebreathreset.com.au/program.html#waitlist`, change its text to **Register for the free intro session**, and place it in the empty space below "No commitment to enrol" (see `story-3-sticker-guide.png`).
8. Save all three Stories to a new Highlight called **6-Week Program**, using `highlight/6-week-program-cover.png` as the cover.

**Later:** once the free session date is confirmed, replace Story 3 in the Highlight with an updated version that includes the date and booking link. A separate feed post for the free session comes at that stage, not as part of this launch. Until then, don't add a session date, prices or capacity to any asset.

## Story 2: talking-to-camera video (recorded by Suraj)

No graphic or generated video is made for this Story. Suggested script, to be said in your own words rather than read out:

> One of the reasons I got into breathwork was because I spent so much time in my head, trying to think my way through how I felt.
>
> I’ve been developing a six-week program that combines the science behind breathing with practical techniques and guided breathwork.
>
> The idea is to give people tools they can actually use in everyday life, whether they’re struggling to switch off, feeling overwhelmed or need a bit more energy.
>
> I’m bringing the program to Darlinghurst in February, and before it begins, I’ll be running a free introductory session so you can experience it for yourself.

Recording notes:

- Aim for 30–45 seconds, filmed vertically (9:16). Hold the phone at eye level, facing a window for natural light.
- Speak as if you're talking to one person. Bullet-point prompts work better than a word-for-word read, and one take with a small stumble feels more genuine than a polished one.
- Turn on Instagram's **Captions** sticker. Check the auto-transcription for Australian spellings and terms ("breathwork", "Darlinghurst"). Place the captions in the lower-middle of the frame, above the reply bar.
- Keep branding minimal: no logo or end card. At most, add an @mention or a small "Link in bio" text.

## Editing and re-rendering

All copy lives in `source/campaign.html`, one `<template>` per artboard. Open the file in a browser to see every artboard on one page; add `?view=slide-3` (or any artboard ID) to view one at full size.

```bash
./build.sh            # re-render every deliverable
./build.sh slide-4    # render one view to proofs/ for checking
```

`build.sh` needs Google Chrome. Views: `slide-1`…`slide-6`, `story-3`, `story-3-guide`, `highlight`, `highlight-square`, `preview`, `grid-check`.

Layout constraints:

- **Slide 1**: keep the eyebrow, headline, supporting line and footer inside the central 1080 × 1080 square (y 135–1215) and at least 34 px from the sides, so they survive both profile-grid crops. Check `preview/slide-1-grid-crop-check.png` after any change.
- **Story 3**: no text in the top 250 px or bottom 260 px. Keep `.sticker-space` empty.
- **Colours and type** match the website tokens in `styles.css`: Instrument Serif headlines with a sage italic turn, Manrope text, near-black `#100d0b`, cream `#efe7d9` / `#e5dccb`, sage `#8fa58a`, and clay/rust labels `#d19073` / `#94502f`.
