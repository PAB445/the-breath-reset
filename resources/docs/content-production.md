# The Breath Reset — Content Production Guide

How guided breath videos, reels, YouTube formats, and static social assets are built in this repo. Use this when adding a new practice, re-rendering after copy/timing changes, or producing more Instagram/YouTube content.

---

## Overview

This is **not** a Remotion or npm-based video app. Content is produced with:

| Layer | Tech |
|-------|------|
| **Website** | Plain HTML/CSS/JS, hosted on GitHub Pages |
| **Interactive breath player** | `breathing-reel/` — Canvas/SVG animation in the browser |
| **Video rendering** | Python 3 + Pillow + numpy + **imageio-ffmpeg** (bundled ffmpeg) |
| **Audio** | Pure numpy synthesis in `tmp/make_audio.py` — no paid samples |

There are **two implementations** of the breathing visual that must stay in sync:

1. **Python offline renderer** — `tmp/render_reel.py` (frame-by-frame → MP4)
2. **Web player** — `breathing-reel/script.js` (live preview / optional screen recording)

Both read timing and copy from the same **`tmp/flows.py`** config (the web player mirrors it manually in `script.js`).

---

## Prerequisites

**Python 3** with:

```bash
pip install numpy Pillow imageio-ffmpeg
```

No `requirements.txt` in the repo — install the three packages above.

**Fonts** (already in repo): `breathing-reel/fonts/` — Instrument Serif, Manrope.

**ffmpeg** comes via `imageio-ffmpeg`; scripts call it automatically for MP3 export and MP4 muxing.

---

## Directory structure (content-related)

```
the-breath-reset/
├── tmp/                          # All build scripts live here
│   ├── flows.py                  # ★ Single source of truth for breath flows
│   ├── make_audio.py             # Synthesise audio + master WAVs for MP4s
│   ├── make_reel_cards.py        # Cover + end card PNGs (9:16)
│   ├── render_reel.py            # ★ Main MP4 renderer (all video formats)
│   ├── make_reels.py             # Text-reel frame decks + single posts
│   ├── make_post.py              # Carousel PNGs (4:5)
│   ├── make_cover.py             # YouTube founder cover (16:9, light palette)
│   ├── make_endscreen.py         # YouTube founder end screen (16:9)
│   └── master-<slug>.wav         # Generated audio masters (gitignored-ish temp)
│
├── breathing-reel/                 # Web player + audio assets
│   ├── index.html, script.js, styles.css
│   ├── serve.sh                  # Local HTTP server
│   ├── audio/                    # bell, tones, ambient loops (MP3)
│   └── fonts/
│
├── assets/social/
│   ├── instagram/
│   │   ├── practices/<slug>/     # ★ Guided practice outputs
│   │   │   ├── reel.mp4          # 9:16 video
│   │   │   ├── cover.png         # Thumbnail / scroll-stopper
│   │   │   └── end.png           # Static end card (reference)
│   │   ├── carousels/            # 4:5 carousel frame sequences
│   │   ├── reel-frames/          # 9:16 text-reel PNG decks
│   │   └── posts/                # Single 9:16 posts
│   └── youtube/
│       ├── shorts/<slug>/        # Copy of reel.mp4 + cover.png
│       ├── long/<slug>/          # 16:9 ~5 min videos
│       │   └── youtube.mp4
│       └── founder-video/        # Vertical founder story (source + renders)
│
├── videos.html                   # Website page embedding the 9:16 reels
└── resources/docs/               # This guide + design guide PDF
```

---

## Single source of truth: `tmp/flows.py`

Every guided breath **flow** is defined here. Used by audio, cards, and video render.

### Flow fields

| Field | Purpose |
|-------|---------|
| `slug` | URL-safe folder name (`coherent`, `extended-exhale`, `box-breathing`) |
| `category` | Brand pillar: `"relax"`, `"retrain"`, or `"release"` — highlights on cover + in-video brand line |
| `total` | Session length in seconds (reel/short duration) |
| `endCard` | Seconds at end for end-card crossfade |
| `orbMin` / `orbMax` | Normalise orb glow/ring brightness (0–1) |
| `phases` | List of breath phases (see below) |
| `box` | Optional: draw rounded-square progress path (box breathing) |
| `settleDown` | Optional: mist drifts down on exhale |
| `reel` | On-screen eyebrow + subtitle during breathing |
| `cover` | Intro card / thumbnail copy (`hook` uses `\|italic sage\|` syntax) |
| `end` | End card lines, tagline, CTA |

### Phase model

Each phase:

```python
{"name": "inhale", "label": "Breathe in", "dur": 5, "dots": 5, "orb": [0.70, 1.00]}
```

- `name`: `"inhale"` | `"exhale"` | `"hold"` — drives audio cues
- `label`: On-screen cue text
- `dur`: Exact seconds
- `dots`: Timing dots shown during this phase
- `orb`: `[startScale, endScale]` — orb diameter; holds keep scale steady

**Cycle** = sum of phase durations. Breathing loops: `t % cycle`.

### Current flows

| ID | Slug | Duration | Cycle | Category |
|----|------|----------|-------|----------|
| `coherent` | `coherent` | 90s | 10s (5+5 inhale/exhale) | relax |
| `extendedExhale` | `extended-exhale` | 90s | 10s (4+6) | relax |
| `boxBreathing` | `box-breathing` | 120s | 16s (4+4+4+4) | relax |

### ⚠️ Keep in sync

When you change timing or copy in `flows.py`, also update the matching object in **`breathing-reel/script.js`** (`FLOWS`).

---

## Guided practice videos — full pipeline

This is the main workflow for Instagram Reels, YouTube Shorts, and long YouTube.

### Step 1 — Edit the flow (if needed)

Edit `tmp/flows.py` (+ mirror in `breathing-reel/script.js`).

### Step 2 — Generate audio

```bash
python3 tmp/make_audio.py
```

**Outputs:**

| File | Purpose |
|------|---------|
| `breathing-reel/audio/bell.mp3` | Soft bell — session start/end |
| `breathing-reel/audio/tone-inhale.mp3` | Phase cue (web player) |
| `breathing-reel/audio/tone-exhale.mp3` | Phase cue (web player) |
| `breathing-reel/audio/tone-hold.mp3` | Phase cue for box holds (web player) |
| `breathing-reel/audio/ambient-<slug>.mp3` | Breath-synced pad loop (web player) |
| `tmp/master-<slug>.wav` | Full mix for reel/short MP4 |
| `tmp/master-<slug>-long.wav` | Full mix for 5-min YouTube MP4 |

**Master mix contents:**

1. Breath-synced ambient drone (follows orb scale over time)
2. Opening bell at `t = 0`
3. Closing bell at `t = total - endCard`
4. **Phase-start cues** at every inhale/exhale/hold boundary (except first inhale — opening bell marks it; none in last ~1s before closing bell)

**Phase cue design** (in `CUE_SPEC` in `make_audio.py`):

- **Inhale** - soft upward air swell with a subtle rising body
- **Exhale** - longer warm air release with a subtle falling body
- **Hold** - very quiet low pulse / shimmer

To adjust or remove cues: edit `CUE_SPEC`, `cue()`, and/or the scheduling loop in `make_master()`. Re-run `make_audio.py` then re-render videos.

**Long-form constants** (keep in sync):

- `LONG_DUR = 300` and `LONG_ENDCARD = 4` in `make_audio.py`
- `FORMATS["youtube"]` in `render_reel.py` (`dur=300`, `endCard=4`)

### Step 3 — Generate cover + end cards

```bash
python3 tmp/make_reel_cards.py
```

**Outputs:** `assets/social/instagram/practices/<slug>/cover.png` and `end.png`

- **Cover** — scroll-stopper: logo, hook, steps, pillar line at bottom
- **End** — static reference card (also rendered into video crossfade)
- **Pillar line** — `RELAX · RETRAIN · RELEASE` with active category in clay, others dimmed (from `flow["category"]`)

### Step 4 — Render videos

```bash
python3 tmp/render_reel.py
```

**Outputs per flow:**

| Format | Resolution | Duration | Output path |
|--------|------------|----------|-------------|
| **Instagram Reel** | 1080×1920 (9:16) | `flow["total"]` | `assets/social/instagram/practices/<slug>/reel.mp4` |
| **YouTube Short** | Same file as reel | Same | `assets/social/youtube/shorts/<slug>/reel.mp4` (+ `cover.png` copied) |
| **Long YouTube** | 1920×1080 (16:9) | 300s (5 min) | `assets/social/youtube/long/<slug>/youtube.mp4` |

After reels render, `copy_shorts()` automatically copies `reel.mp4` + `cover.png` to the Shorts folder.

**Video specs:** 30 fps, H.264 (libx264), yuv420p, CRF 18, AAC audio from master WAV, `-movflags +faststart`.

**Long YouTube extras:**

- Breathing animation **loops** for 5 minutes (phase math uses `t % cycle`)
- **Intro title card** (~6s hold + ~1.5s crossfade out) — copy from `flow["cover"]`
- **End card** crossfade in over last `endCard` seconds — copy from `flow["end"]`
- Landscape layout: orb centred, text repositioned via `make_layout()` in `render_reel.py`

### Environment variables (render)

| Variable | Effect |
|----------|--------|
| `REEL_FLOW=coherent` | Render one flow only (`coherent`, `extendedExhale`, `boxBreathing`) |
| `REEL_FORMAT=reel` | Render one format only (`reel` or `youtube`) |
| `REEL_TEST=1` | Output a few sample frames + PNGs to `tmp/` (fast layout check) |

Examples:

```bash
REEL_TEST=1 REEL_FORMAT=youtube REEL_FLOW=coherent python3 tmp/render_reel.py
REEL_FORMAT=youtube python3 tmp/render_reel.py          # long videos only
REEL_FLOW=boxBreathing python3 tmp/render_reel.py        # one flow, all formats
```

### Typical full rebuild (after flow/copy/audio changes)

```bash
python3 tmp/make_audio.py
python3 tmp/make_reel_cards.py    # if cover/end copy or category changed
python3 tmp/render_reel.py
```

**Render time (approximate, offline on a laptop):**

- 3 reels (90s + 90s + 120s): ~5–8 min
- 3 long YouTube (300s each, 9000 frames): ~25–30 min each batch
- Full pipeline (6 videos): ~35–45 min

---

## Web player preview

Preview before or instead of Python render:

```bash
cd breathing-reel && ./serve.sh 8080
```

Open:

- `http://localhost:8080/index.html?flow=coherent`
- `http://localhost:8080/index.html?flow=extendedExhale`
- `http://localhost:8080/index.html?flow=boxBreathing`
- `http://localhost:8080/index.html?preview=12.5` — static frame at t=12.5s

**Do not** open `index.html` via `file://` — audio and fonts need HTTP.

**Audio in browser** (`AudioBus` in `script.js`):

- Ambient loop fades in on start
- Bell on start and near end
- `toneInhale` / `toneExhale` / `toneHold` on each phase change
- Same MP3 files as generated by `make_audio.py`

---

## Visual system (guided videos)

**Palette** (dark warm-black + sage — matches design guide):

| Name | RGB |
|------|-----|
| BG | 16, 13, 11 |
| Sage | 143, 165, 138 |
| Off-white | 239, 231, 217 |
| Clay (accent) | 209, 144, 115 |
| Muted | 172, 164, 150 |

**On-screen elements:**

- Radial gradient background + soft sage blobs + vignette
- Central **orb** (scales with breath phase, eased)
- **Glow** + **mist particles** (breath-amplitude driven)
- Concentric **rings**
- **Progress arc** (coherent/extended) or **box path + comet** (box breathing)
- Eyebrow + subtitle (top), cue text + dots (mid), brand + pillar line (bottom)
- End card crossfade (last few seconds)

Portrait layout constants live in `make_layout()` for `reel`; landscape constants for `youtube`.

---

## Brand pillars (Relax · Retrain · Release)

Each flow has `"category": "relax" | "retrain" | "release"`.

**Where it appears:**

1. **Cover PNG** — bottom line: active pillar in clay/bold, others dimmed (`make_reel_cards.py`)
2. **In-video brand line** — `RELAX. RETRAIN. RELEASE.` with same highlighting (`render_reel.py` → `brand_pillars()`)
3. **Long video intro card** — same pillar line at bottom during intro

All three current practices are **Relax**. For a Retrain or Release video, set `category` and regenerate cards + re-render.

---

## Static social content (PNG only)

These scripts produce **images**, not MP4s. Assemble into reels/carousels manually in CapCut, Instagram, etc.

### Text-reel decks + single posts — `tmp/make_reels.py`

```bash
python3 tmp/make_reels.py
```

**Outputs (1080×1920, 9:16):**

| Output | Description |
|--------|-------------|
| `assets/social/instagram/reel-frames/breathwork-not-deep-breathing/frame-01..10.png` | Educational text reel |
| `assets/social/instagram/reel-frames/session-what-happens/frame-01..11.png` | Session explainer reel |
| `assets/social/instagram/posts/anxiety-and-body.png` | Single post |
| `assets/social/instagram/posts/high-functioning.png` | Single post |
| `assets/social/instagram/posts/forcing-calm.png` | Single post |

Edit frame copy in the `DECKS` / `singles()` sections at the bottom of `make_reels.py`.

### Carousel — `tmp/make_post.py`

```bash
python3 tmp/make_post.py
```

**Output:** `assets/social/instagram/carousels/nervous-system/frame-01..10.png` (1080×1350, **4:5**)

The thread is the **window of tolerance**: two faint lines mark the window, a
state trace runs across it, and the orb rides the trace — braced orb → state
trace → trace inside the window → spikes above (warm) → sinks below (cool, flat)
→ wider window → two traces converging back in → attention rings → type-only end
card. Edit the frame copy at the bottom of the script.

### Carousel — `tmp/make_post_breathwork.py`

```bash
python3 tmp/make_post_breathwork.py
```

**Output:** `assets/social/instagram/carousels/what-is-breathwork/frame-01..10.png` (1080×1350, **4:5**)

"What actually is breathwork?" — same palette and orb as the nervous-system
deck, but the thread is **rhythm**: each frame draws a breath wave whose speed,
depth and inhale/exhale ratio match its copy (one orb with count ticks → fast vs
slow pair → circulation ring → five rhythms → long exhale → light even wave →
unbroken fast wave → three pathway signatures → type-only end card). Edit the
`frames.append(...)` blocks; art lives in the `artN()` function above each.

### YouTube founder video — retired v1 (16:9)

The cream 16:9 cover/end-screen (`tmp/make_cover.py`, `tmp/make_endscreen.py`) and
`founder-story.mp4` / `FounderVideoFinal.mov` exports have been removed from
`founder-video/`. Use the vertical pipeline below.

---

## Founder video (vertical, warm-black palette)

The v2 founder video drops the cream 16:9 system and joins the warm-black
palette used by the practice cards and Instagram posts. It is a full MP4 render,
not just static cards.

```bash
python3 tmp/make_founder_cards_v2.py   # cover.png + end.png (1080×1920)
python3 tmp/render_founder_v2.py       # → master + web derivative + poster
```

| Env var | Effect |
|---------|--------|
| `FOUNDER_STILLS=1` | One still per cue to `tmp/founder-v2-frames/` (~25s, no encode) |
| `FOUNDER_WEB_ONLY=1` | Re-encode just the web derivative + poster from the master |

**Outputs** → `assets/social/youtube/founder-video/`

| File | Purpose |
|------|---------|
| `cover.png` | Thumbnail — a graded still from the video, not a designed graphic |
| `cover-web.jpg` | Light poster for the website embed (~0.1 MB) |
| `end.png` | End card, type only (no lung mark) |
| `overlays/*.png` | The three transparent text overlays, for retiming without a re-render |
| `founder-story-v2-final.mp4` | Master, 1080×1920, 68.2s (~85 MB) |
| `founder-story-v2-web.mp4` | Website derivative, 720×1280 (~9 MB) |

The homepage embed in `index.html` points at the **web** derivative, not the
master. The master is far too heavy to serve.

### Design constraints baked into the scripts

- **Source** is `founder-video/founder-story-v2.mp4` — 1080×1920, 30fps,
  `66.62s`, with a 2.47s black tail from `64.07s` carrying a quiet music bed.
  That tail is too short to read a three-line end card, so the renderer holds
  the final black frame for another `1.60s` (`TAIL_EXTEND`) and fades the music
  out under it. Final duration is `68.22s`. Set `TAIL_EXTEND = 0` to end exactly
  where the source does.
- **Captions are already burned into the footage** at rows `1153`–`1250`, and
  they disappear during speech pauses. Pull-quotes therefore sit *above head
  height* (head top is ~y `437`) and reach full opacity only once their caption
  has cleared. Measured caption-free windows: `40.25`–`41.45s` and
  `48.25`–`49.25s`.
- **Quote copy must not restate its own caption.** The first quote reads "My
  mind understood. / My body didn't." rather than "...my body was still on
  edge", because the caption underneath already says "my body still felt like it
  was constantly on edge".
- **No burned-in cover card and no opening logo.** The video starts on Suraj;
  `cover.png` ships as a separate thumbnail.
- Text is kept inside `y 240`–`1450` for Instagram UI, and cover elements inside
  `y 285`–`1635` so they survive the 4:5 profile-grid crop.

### Re-cutting the source

Every cue timing is content-dependent. After a re-cut, re-measure the pause map
and re-locate the two quote moments before re-rendering — see the header comment
in `render_founder_v2.py` for the caption-bitmap matching method that identifies
which pause is which.

### Retiming

Cue timings live in `build_cues()` in `render_founder_v2.py` as
`(start, fade_in, fade_out_start, end)`. To check placement without a
three-minute encode:

```bash
FOUNDER_STILLS=1 python3 tmp/render_founder_v2.py
```

That writes one still per cue at its hold point to `tmp/founder-v2-frames/`.

**Video specs:** 1080×1920, 30fps, H.264, CRF 18, AAC 192k, `+faststart`.
Full render is ~3 min.

---

## Quiet breathing (Retrain talking-head, vertical)

Educational talking-head in the founder-video style, with science annotations,
subtitles, a synthesised music bed and the type-only end card.

```bash
HF_HOME=tmp/.hf tmp/.venv-asr/bin/python tmp/transcribe_quiet_breathing.py  # word stamps (only after a re-cut)
python3 tmp/make_quiet_breathing_cover.py    # Instagram cover.png
python3 tmp/make_quiet_breathing_audio.py    # music bed + voice/music mix
python3 tmp/render_quiet_breathing.py        # → quiet-breathing-final.mp4
```

| Env var | Effect |
|---------|--------|
| `QB_STILLS=1` | Check stills at the default cue times to `tmp/quiet-breathing-frames/` |
| `QB_STILLS=14.9,41.5` | Stills at specific times |
| `QB_PREVIEW=1` | Fast 540×960 proof render (`*-preview.mp4`) |

**Folder:** `assets/social/youtube/retrain/quiet-breathing/`

| File | Purpose |
|------|---------|
| `quiet-breathing-source.mp4` | Raw recording, 1620×1080 (gitignored) |
| `quiet-breathing-final.mp4` | Master, 1080×1920, 123s (gitignored) |
| `cover.png` | Instagram thumbnail — graded still, type in the 4:5 grid |

### Design constraints baked into the scripts

- **Source is landscape 3:2**, reframed to 9:16 with a fixed full-height crop
  centred on the face (x ≈ 760; he barely moves) and upscaled.
- **Layout bands:** face y ~260–1010 is never covered; annotations sit on the
  upper chest (y ~1150–1400); subtitles at y ~1420–1530; everything inside
  x 90–950 to clear the Reels action column.
- **Colour code:** O₂ = sage, CO₂ = clay (both lifted slightly so they hold up
  over the olive shirt). Hero lines use Instrument Serif with a sage italic
  turn; labels are tracked Manrope caps.
- **Instrument Serif has no ₂, ≠ or arrow glyphs** — they're drawn in `rich()`.
  Manrope has them, so labels type them directly.
- **Subtitles follow what was said**, not the script, and are hidden while a
  hero line or word overlay says the same words.
- **Music:** pulse enters after the demo breath, percussion after the first
  idea; both drop out for the guided breath (93–109s). Voice → −16 LUFS, bed
  ≈ −27 LUFS, using measured linear gain (dynamic loudnorm would lift the room
  tone in every pause).
- Every cue time comes from `tmp/quiet-breathing-words.json`. After a re-cut,
  re-transcribe and re-time `SUBS` and the `@overlay` windows.

---

## Reflection reels (personal talking-head, vertical)

First one: **“Biggest breathwork lesson”** (Learning to feel, not fix). A
personal story told straight to camera, so there are no diagrams. The only
layers are captions, a few highlighted lines, one abstract message moment,
the start screen and the end card. Unlike the quiet-breathing script, all the
editorial decisions live in data files next to the footage, so you can
re-edit without touching code.

**Folder:** `assets/social/instagram/reflections/biggest-breathwork-lesson/`

`source.mp4` (the raw 1620×1080 recording, gitignored) sits in that folder and
is shared. Each cut lives in its own subfolder with `edit.json`,
`captions.srt`, `cover.png` and `biggest-breathwork-lesson.mp4`:

| Folder | Cut |
|--------|-----|
| `v1/` | Original: slow push-ins and cuts between crops |
| `v2/` | One fixed full-height crop, no push-ins or cuts |

The scripts default to `v1`. `edit.json` in each folder points at
`../source.mp4`. Optional b-roll goes in that cut's `broll/` (gitignored).

```bash
HF_HOME=tmp/.hf tmp/.venv-asr/bin/python tmp/transcribe_biggest_lesson.py  # word stamps (only after new footage)
python3 tmp/make_biggest_lesson_captions.py --force   # rebuild captions.srt (discards hand edits)
tmp/.venv-dsp/bin/python tmp/make_biggest_lesson_audio.py   # voice cleanup + score + mix
BL_STILLS=1 python3 tmp/render_biggest_lesson.py      # check stills → tmp/biggest-lesson-frames/
BL_PREVIEW=1 python3 tmp/render_biggest_lesson.py     # 540×960 proof (*-preview.mp4)
python3 tmp/render_biggest_lesson.py                  # final master (~10 min)
BL_COVER=1 python3 tmp/render_biggest_lesson.py       # cover.png
```

`tmp/biggest_lesson_edit.py` is the shared timeline. It maps source time to
finished-video time (lengthened pauses shift everything after them) and
works out the crop for every frame. All times in `edit.json` are **source**
seconds, which you can read straight off the transcript
(`tmp/biggest-lesson-words.json`).

To render v2 instead, prefix any of the commands above with
`BL_REEL_DIR` pointing at the v2 folder:

```bash
BL_REEL_DIR="assets/social/instagram/reflections/biggest-breathwork-lesson/v2" \
  python3 tmp/render_biggest_lesson.py
```

### Common changes

- **Fix a caption or its timing:** edit `captions.srt`, then re-render. Keep
  each cue to two lines. Wrap the turn of a key line in `<i>…</i>` to make it
  a highlighted moment (Instrument Serif, sage italic); use these sparingly.
- **Lengthen or shorten a pause:** change `extra` on a `holds` entry, or add
  one. The `from`/`to` window must sit inside a silence. Then re-run the audio
  script and `make_biggest_lesson_captions.py --force`, because the
  captions shift.
- **Reframe:** each `shots` entry is a cut. `zoom` eases from the first to the
  second value across the shot; keep it ≤ ~1.18 (the source is upscaled ~1.8×
  already). `dx` slides the crop sideways.
- **Add b-roll:** put the clip in `broll/` and add
  `{"file": "broll/bali.mp4", "at": 49.0, "dur": 4.0, "in": 0}` to `broll`.
  `at` is source time; his voice keeps running underneath, and the clip gets
  the same grade and 0.4s crossfades. Use only genuine footage.
- **Use your own music:** set `music.track` to a licensed file in the folder
  (e.g. `"music/track.mp3"`), then re-run the audio script and render. It gets the
  same loudness target, ducking and fades. `music.gain_db` nudges the level;
  `music.duck_db` sets how far it dips under the voice.

### New reflection reel from new footage

1. Make `assets/social/instagram/reflections/<slug>/`, drop the recording in
   as `source.mp4`, and copy `edit.json` from this reel.
2. Copy the four `*biggest_lesson*` / `*biggest-lesson*` scripts with the new
   slug, and point `REEL_DIR` in the edit module at the new folder.
3. Transcribe, write the `PHRASES` list in the captions script, set `face`,
   `source_duration`, `holds`, `shots`, `start_screen`, then run the steps above.

### Design constraints baked into the scripts

- **Start screen = the opening line.** The cover-style title (eyebrow, clay
  rule, serif headline with a sage italic turn) sits over the first ~2.3s
  *while he is already speaking*, and its words are the words he is saying,
  so there's no separate intro and no caption duplicate. It fades as the first
  caption arrives.
- **Layout bands:** face y ~250–1010 never covered; message bubbles on the
  upper chest (y ~1160–1370); captions at y ~1420–1540; x 90–950.
- **Message bubbles have no words**, just placeholder bars plus a
  Delivered → Read receipt, so the example never pretends to be a real conversation.
- **Ending:** the source stops right on “okay”, so the tail crossfades to a
  closed-mouth frame (`tail.settle_frame`), holds with the push still
  drifting, fades to warm black, then shows the standard end card.
- **Audio:** DeepFilterNet with a 14 dB cap (breaths stay), targeted declick,
  2-stage gentle compression, voice → −16 LUFS, score ≈ −27.5 LUFS ducked 5 dB
  under speech, mix → −15 LUFS / −1 dBFS peak. Lengthened pauses are filled
  with the pause's own room tone.
- **Score is original** (synthesised in the audio script), so it is safe to
  publish. Piano notes only land in his natural pauses. The tonic chord is
  held back until “Sometimes I just need to let myself feel it”.

---

## BOLT score (Retrain talking-head reel with a guided breath hold)

Introduces the Retrain phase, explains the overbreathing loop and what drives
the first urge to breathe, then guides a BOLT test with a 30-second count-up
timer. Built on the reflection-reel pipeline (all editorial decisions in data
files beside the footage), with the guided-practice orb from `render_reel.py`
for the safety card, the breath and the timer.

**Folder:** `assets/social/instagram/practices/bolt-score/`

| File | Purpose |
|------|---------|
| `source.mov` | Symlink to `bolt-test.mov` in the repo root (1620×1080, 30fps; gitignored) |
| `edit.json` | Timeline (clips + gaps), timer, shots, every graphic's timing and copy, grade, music |
| `captions.srt` | Captions on the finished timeline — burned in, and uploadable as-is |
| `reel.mp4` | Final 1080×1920 with captions (gitignored) |
| `reel-clean.mp4` | Same, no captions (gitignored) |
| `cover.png` | Instagram cover — graded still, type inside the 4:5 grid |

```bash
HF_HOME=tmp/.hf tmp/.venv-asr/bin/python tmp/transcribe_bolt_score.py   # word stamps (new footage only)
python3 tmp/make_bolt_score_captions.py --force   # rebuild captions.srt (discards hand edits)
tmp/.venv-dsp/bin/python tmp/make_bolt_score_audio.py   # voice cleanup + score + mix
BOLT_STILLS=1 python3 tmp/render_bolt_score.py    # check stills → tmp/bolt-score-frames/
BOLT_PREVIEW=1 python3 tmp/render_bolt_score.py   # 540×960 proof
python3 tmp/render_bolt_score.py                  # reel.mp4
BOLT_CLEAN=1 python3 tmp/render_bolt_score.py     # reel-clean.mp4
BOLT_COVER=1 python3 tmp/render_bolt_score.py     # cover.png
```

`tmp/bolt_score_edit.py` is the shared timeline. Unlike the reflection reels
(which only lengthen pauses), the timeline here is a list of **clips** played
at normal speed plus **gaps** that sit under the practice screen. The
`"timer"` gap sizes itself so the talking head returns exactly
`timer.duration + timer.after` seconds after the hold starts.

### Common changes

- **Timer length:** `timer.duration` (seconds). Everything after it re-times;
  re-run the audio script, the captions script (`--force`) and the render.
- **Timer start:** `timer.start_src`, the acoustic end of “hold your breath.”
  The display is `floor((frame − start_frame) / fps)`, so it is real time.
- **Graphics:** each block in `edit.json` (`loop`, `bolt_title`, `urge`,
  `felt`, `not_max`, `routine`, `closing`) holds its copy and its source-time
  cues — read them off `tmp/bolt-score-words.json`.
- **Music:** `music.levels` sets the bed per section (the timer sits ~12 dB
  under the explanation). `music.track` swaps in a licensed file with the
  same levels, ducking and fades.
- **Caption hidden under a title:** `caption_hide` (source windows). The SRT
  keeps every line.

### Design constraints baked into the scripts

- **Less headroom than the earlier reels** (wider shot), so the start-screen
  eyebrow sits in the bottom-left lockup with the `02 · RETRAIN` tag, not
  over his head.
- **Graphics band** y ~990–1400 on the upper chest over a deeper scrim;
  captions stay at y ~1420–1540; x 90–950.
- **Science colours:** CO₂ clay, O₂ sage. The urge graph is tagged
  ILLUSTRATIVE, has no numbers, and O₂ dips gently rather than staying flat.
- **The hold has no sound design:** one static chord, no piano, no air swell,
  no ticks. The light on the ring wanders irregularly so it never reads as a
  clock hand or a progress bar.
- **Audio:** same chain as the reflection reels. Mouth-click repair runs at
  21 dB (`audio.click_db`); the Breathe Light value of 15 dB catches this
  recording’s final t/k consonants.

---

## Breathe Light (Relax, 16:9 YouTube guided practice)

Cinematic ~10-minute guided practice built from a Voice Memos recording
(`breathe-light.m4a`, repo root, gitignored). Mountain-lake stills with procedural
motion, an original synthesised score, two 60-second BOLT timer windows.

```bash
ffmpeg -i breathe-light.m4a -ar 44100 -ac 1 tmp/bl-source.wav
HF_HOME=tmp/.hf tmp/.venv-asr/bin/python tmp/transcribe_breathe_light.py   # word stamps
tmp/.venv-dsp/bin/python tmp/clean_breathe_light_voice.py    # noise + room echo (DeepFilterNet)
tmp/.venv-dsp/bin/python tmp/make_breathe_light_audio.py     # edit, score, mix, SRT, edit JSON
tmp/.venv-dsp/bin/python tmp/render_breathe_light.py         # → breathe-light-youtube.mp4
tmp/.venv-dsp/bin/python tmp/qc_breathe_light.py             # checks against the brief
```

`tmp/.venv-dsp` (Python 3.10): `uv venv --python 3.10 tmp/.venv-dsp && uv pip install
torch==2.0.1 torchaudio==2.0.2 "numpy<2" deepfilternet nara_wpe soundfile scipy
pyloudnorm pillow`. numpy segfaults inside the agent sandbox, so run unsandboxed.

| Env var | Effect |
|---------|--------|
| `BL_STILLS=1` / `BL_STILLS=62,300` | Check stills to `tmp/breathe-light-frames/` |
| `BL_PREVIEW=1` | 960×540 proof render |

**Folder:** `assets/social/youtube/relax/breathe-light/` — final MP4, `-mix.wav`,
`-voice.wav`, `-music.wav` stems, `.srt`, `-edit.json` (edit decision list:
every inserted pause, BOLT timer times, section boundaries, word times on the
final timeline) and `source/` (the two lake plates).

- **The recording is never stretched.** The edit only lengthens existing pauses
  (`GAPS` in the audio script), cutting at the quietest point with 200 ms fades.
- **BOLT windows** start on the acoustic end of "...begin." and the voice
  returns exactly 61.5 s later (60 s + timer fade). The voice track is muted
  inside both windows (handling noise in the recording).
- **Music** is generated in numpy (felt piano, pads, low line, air) so it is
  fully owned. Melody notes skip moments where the voice is speaking; the bed
  ducks 9 dB under speech. Master: −14 LUFS, true peak −1.2 dBTP.
- **Picture** is 1080p: the generated plates are 1280×720, so 4K would only be
  an upscale. Dawn → sunrise plates are aligned to 1 px and crossfade over
  Soften / Let Go while procedural mist thins.
- All overlay timing is read from `breathe-light-edit.json`; re-running the
  audio script re-times the video automatically.

### v2 practice script (current)

The practice section was re-recorded (`source/breathe-light-v2.m4a`: Notice,
Soften, Breathe Less, Let Go). The intro, both BOLT measurements and the
closing still come from the original `breathe-light.m4a`. One script builds the
audio for all three cuts, then the renderers run as before:

```bash
ffmpeg -i assets/social/youtube/relax/breathe-light/source/breathe-light-v2.m4a -ar 44100 -ac 1 tmp/bl2-source.wav
BL_AUDIO=breathe-light-v2.m4a BL_WORDS=breathe-light-v2-words.json \
  HF_HOME=tmp/.hf tmp/.venv-asr/bin/python tmp/transcribe_breathe_light.py
BL_TAG=bl2 tmp/.venv-dsp/bin/python tmp/clean_breathe_light_voice.py
tmp/build_breathe_light_variants.sh     # make_breathe_light_v2.py all + all renders
```

| Cut | Folder | Content |
|-----|--------|---------|
| film | `youtube/relax/breathe-light/` | old intro + BOLT 1 → short v2 practice → old BOLT 2 + closing (~9:30). Same pauses and the dance cut as no-bolt v2 |
| no-bolt | `youtube/relax/breathe-light-no-bolt/` | first long cut, kept. The reviewed cut is no-bolt v2 |
| reel | `instagram/practices/breathe-light/` | 90 s complete short flow: notice, soften, breathe less, let go. Portrait is rendered at 3600×2024 and scaled down |

- **v2 voice cleanup:** besides WPE + DeepFilterNet, the v2 recording is gated
  to its words (pauses are true silence: no mouse-scroll clicks), short clicks
  outside words are pulled down 30 dB, and 2 ms mouth clicks inside words are
  repaired in the band above 3 kHz only. It is level- and tone-matched to the
  original session before the shared voice chain.
- **End card:** film keeps "Breathe better. Feel more."; no-bolt and reel use
  "Soft, quiet, light." (`CLOSE` in `make_breathe_light_v2.py`).
- **Picture** adds water glints, slow sun rays, drifting light motes, an
  occasional ripple ring and a gentle camera float on top of the mist/cloud
  motion. Still nothing on a breath rhythm.

**no-bolt v2** (`youtube/relax/breathe-light-no-bolt-v2/`, ~5:47) is the cut to
review before the others are shortened. `make_breathe_light_v2.py no-bolt-v2`
uses `SHORT_GAPS`, drops “This is a bit of a dance … more air.”, and leaves the
Let Go pause at its natural length. Its plates are regenerated and upscaled to
5120×2880 (`source/`), so the 1080p frame is a downsample. The original
no-bolt film is unchanged. Render with `BL_SRC` pointing at that folder.

---

## Website integration

**`videos.html`** embeds the 9:16 practice reels:

- Posters: `assets/social/instagram/practices/<slug>/cover.png`
- Sources: `assets/social/instagram/practices/<slug>/reel.mp4`

Long 16:9 YouTube files are **not** embedded on the site yet (files live under `assets/social/youtube/long/`).

---

## Adding a new breath practice (checklist)

1. **Define flow** in `tmp/flows.py`:
   - Unique `slug`, `category`, phases, copy blocks
   - Set `total` (reel length) — typical 60–120s for social

2. **Mirror** the same flow in `breathing-reel/script.js` (`FLOWS` object)

3. **Generate assets:**
   ```bash
   python3 tmp/make_audio.py
   python3 tmp/make_reel_cards.py
   python3 tmp/render_reel.py
   ```

4. **Preview** in browser: `?flow=<yourFlowId>`

5. **Optional:** Add to `videos.html` with poster + `<video>` source

6. **Optional:** If duration ≠ 90/120s, update copy in `reel.sub`, `cover.eyebrow`, etc.

For a **long YouTube** version: no extra config — renderer loops any flow to 300s automatically using `-long` master audio.

---

## Renderer architecture (`tmp/render_reel.py`)

```
flows.py
    ↓
make_audio.py → master-<slug>.wav / master-<slug>-long.wav
    ↓
render_reel.py
    ├── FORMATS["reel"]    → 1080×1920, flow total, no intro
    └── FORMATS["youtube"] → 1920×1080, 300s, 6s intro card
    ↓
assets/social/{instagram|youtube}/...
    ↓
copy_shorts() → youtube/shorts/ (from instagram reel)
```

Per format:

1. `make_layout(fmt)` — all pixel positions
2. `build_assets(L)` — base gradient, orb sprite, glow, mist (cached per format)
3. For each frame: phase_at → orb scale → draw layers → intro/end crossfades
4. ffmpeg mux via imageio-ffmpeg with master WAV

---

## Audio architecture (`tmp/make_audio.py`)

```
ambient(flow, dur)     → breath-envelope drone
bell()                 → session markers
cue("inhale"|"exhale"|"hold") → phase transitions

make_master():
  ambient + open bell + close bell + scheduled cues → WAV
```

Phase schedule: walk timeline with `phase_starts(flow, until)`, mix cue at each boundary.

---

## Troubleshooting

| Issue | Check |
|-------|--------|
| Video has no audio | Run `make_audio.py` first; confirm `tmp/master-<slug>.wav` exists |
| Timing feels wrong | Compare `flows.py` vs `script.js`; re-run audio + render |
| Layout looks off in landscape | `REEL_TEST=1 REEL_FORMAT=youtube` → inspect `tmp/frame_*.png` |
| Shorts out of date | Re-run full `render_reel.py` (copies after reel format) or manually copy reel + cover |
| Pillow deprecation warnings | Harmless; `Image.fromarray(..., mode)` warnings in Pillow 12+ |
| Render very slow | Expected for 9000-frame long videos; use `REEL_FLOW` / `REEL_FORMAT` to render one at a time |

---

## Quick reference — all commands

```bash
# Guided practice videos (main pipeline)
python3 tmp/make_audio.py
python3 tmp/make_reel_cards.py
python3 tmp/render_reel.py

# Static social PNGs
python3 tmp/make_reels.py      # text reels + posts
python3 tmp/make_post.py       # 4:5 carousel
python3 tmp/make_cover.py      # YouTube founder cover (v1, needs logo.png)
python3 tmp/make_endscreen.py  # YouTube founder end screen (v1, needs logo.png)

# Founder video v2 (vertical)
python3 tmp/make_founder_cards_v2.py
python3 tmp/render_founder_v2.py

# Web preview
cd breathing-reel && ./serve.sh 8080
```

---

## File index

| Script | Input | Output |
|--------|-------|--------|
| `flows.py` | — | Flow config (imported by others) |
| `make_audio.py` | `flows.py` | MP3s + `tmp/master-*.wav` |
| `make_reel_cards.py` | `flows.py` | `cover.png`, `end.png` per practice |
| `render_reel.py` | `flows.py` + master WAV | `reel.mp4`, `youtube.mp4`, Shorts copy |
| `make_reels.py` | Deck data in script | Text-reel frames + posts |
| `make_post.py` | Frame data in script | Carousel PNGs |
| `make_cover.py` | — | Founder YouTube cover (v1) |
| `make_endscreen.py` | — | Founder YouTube end screen (v1) |
| `make_founder_cards_v2.py` | `founder-story-v2.mp4` | Founder v2 cover + end card (9:16) |
| `render_founder_v2.py` | `founder-story-v2.mp4` + `end.png` | Founder v2 final MP4 |
| `transcribe_quiet_breathing.py` | `quiet-breathing-source.mp4` | `tmp/quiet-breathing-words.json` |
| `make_quiet_breathing_cover.py` | source still at 100.15s | `quiet-breathing/cover.png` |
| `make_quiet_breathing_audio.py` | source audio | `tmp/quiet-breathing-music.wav`, `tmp/quiet-breathing-mix.wav` |
| `render_quiet_breathing.py` | source + mix WAV | `quiet-breathing-final.mp4` |
| `biggest_lesson_edit.py` | `edit.json` | Shared timeline/framing module (imported) |
| `transcribe_biggest_lesson.py` | reflection `source.mp4` | `tmp/biggest-lesson-words.json` |
| `make_biggest_lesson_captions.py` | word stamps + `edit.json` | `captions.srt` |
| `make_biggest_lesson_audio.py` | source + `edit.json` | `tmp/biggest-lesson-{voice,music,mix}.wav` |
| `render_biggest_lesson.py` | source + mix + `captions.srt` | `biggest-breathwork-lesson.mp4`, `cover.png` |
| `bolt_score_edit.py` | `bolt-score/edit.json` | Shared timeline/framing/timer module (imported) |
| `transcribe_bolt_score.py` | `bolt-score/source.mov` | `tmp/bolt-score-words.json` |
| `make_bolt_score_captions.py` | word stamps + `edit.json` | `captions.srt` |
| `make_bolt_score_audio.py` | source + `edit.json` | `tmp/bolt-score-{voice,music,mix}.wav` |
| `render_bolt_score.py` | source + mix + `captions.srt` | `reel.mp4`, `reel-clean.mp4`, `cover.png` |

---

*Last updated: reflects multi-format pipeline (Instagram Reel, YouTube Shorts, long 16:9 YouTube), brand pillar highlighting on covers and in-video, and phase audio cues baked into all video masters.*
