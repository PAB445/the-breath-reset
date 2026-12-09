#!/usr/bin/env python3
"""
Retrain "BOLT score" reel -- voice cleanup, original score, final mix.
Run with the DSP venv (DeepFilterNet lives there), unsandboxed:

  tmp/.venv-dsp/bin/python tmp/make_bolt_score_audio.py
  BOLT_REDENOISE=1 ...   # re-run the denoiser (otherwise cached)

Voice chain -- the same gentle chain as the reflection reels, so it still
sounds like a man talking in a garden:
  1. DeepFilterNet 3 with an attenuation cap (edit.json audio.denoise_db): the
     leaf/traffic hiss drops ~14 dB, breaths and word tails survive.
  2. Declick: isolated bumps pulled down; 2 ms mouth clicks inside words
     repaired in the band above 3 kHz only.
  3. Clips laid out on the finished timeline with short fades at each cut.
     Gaps (practice screen) are silent on the voice track; the bed covers them.
  4. High-pass, a small low-mid dip, a touch of presence, de-ess, light 2:1
     compression plus a fast peak catcher, then linear gain to the target.

Score: original, synthesised here in numpy (felt piano, warm pads, a low
root, a little air), so it is ours to publish. Section levels come from
edit.json music.levels. Piano notes only land in his natural pauses during
the explanation; nothing moves inside the practice screen -- one static,
very quiet chord holds under the safety card, the breath and the timer, so
there is no pulse to count and nothing to rush to. The bed returns as the
talking head does.

Outputs (tmp/):
  bolt-score-voice.wav   processed voice, finished-video timeline
  bolt-score-music.wav   music bed before ducking
  bolt-score-mix.wav     what the renderer muxes
  bolt-score-mix-nomusic.wav  voice only (for a re-mix elsewhere)
"""
import json
import os
import subprocess

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import butter, sosfilt

from bolt_score_edit import (CLIPS, EDIT, END_CARD_START, PRACTICE_IN,
                             PRACTICE_OUT, REEL_DIR, ROOT, SOURCE,
                             SPEECH_OUT_END, TIMER_END, TIMER_START,
                             TOTAL_DUR, WORDS_PATH, out_time)

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
N = int(round(TOTAL_DUR * SR))

AUDIO = EDIT["audio"]
MUSIC_CFG = EDIT["music"]
LV = MUSIC_CFG["levels"]

RAW = os.path.join(HERE, "bolt-score-source.wav")
DENOISED = os.path.join(HERE, f"bolt-score-df{AUDIO['denoise_db']}.wav")
VOICE = os.path.join(HERE, "bolt-score-voice.wav")
MUSIC = os.path.join(HERE, "bolt-score-music.wav")
MIX = os.path.join(HERE, "bolt-score-mix.wav")
FINAL_LUFS = float(AUDIO.get("final_lufs", -15.0))

meter = pyln.Meter(SR)


def lufs(x):
    return meter.integrated_loudness(x)


def db(x):
    return 10 ** (x / 20)


# ===================================================================== voice
def extract():
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", SOURCE, "-vn",
                    "-ac", "1", "-ar", str(SR), "-c:a", "pcm_f32le", RAW],
                   check=True)


def denoise():
    import torch
    from df.enhance import enhance, init_df
    x, _ = sf.read(RAW, dtype="float32")
    model, state, _ = init_df()
    torch.set_num_threads(8)
    y = enhance(model, state, torch.from_numpy(x[None, :]),
                atten_lim_db=float(AUDIO["denoise_db"]))[0].numpy()
    sf.write(DENOISED, y, SR, subtype="FLOAT")
    print("saved", os.path.relpath(DENOISED, ROOT))


def declick(x, ratio=4.0):
    """Pull down isolated spikes (hand/mic bumps). A click is louder than
    *both* sides within ~20 ms; a word onset is not, because the vowel after
    it is sustained."""
    blk = int(0.0025 * SR)
    n = len(x) // blk
    peaks = np.abs(x[:n * blk]).reshape(n, blk).max(1)
    gain = np.ones(n)
    hits = 0
    for i in np.where(peaks > 0.02)[0]:
        left = peaks[max(0, i - 8):max(0, i - 1)]
        right = peaks[i + 3:i + 9]
        if not len(left) or not len(right):
            continue
        ref = max(left.max(), right.max())
        if peaks[i] > ratio * ref:
            gain[i] = min(gain[i], 1.5 * ref / peaks[i])
            hits += 1
    g = np.repeat(gain, blk)
    g = np.pad(g, (0, len(x) - len(g)), constant_values=1.0)
    k = int(0.004 * SR)
    g = np.convolve(g, np.ones(k) / k, mode="same")
    print(f"  declick: {hits} bumps")
    return x * np.minimum(g, 1.0)


def mouth_clicks(v):
    """2 ms impulses well above the 8 ms either side, in the band above 3 kHz
    only, so the vowel underneath is untouched (Breathe Light v2 method)."""
    h2 = SR // 500
    hf = sosfilt(butter(4, 3000, "high", fs=SR, output="sos"), v)
    m2 = len(hf) // h2
    e2 = 10 * np.log10((hf[:m2 * h2].reshape(m2, h2) ** 2).mean(1) + 1e-14)
    iso = e2 - np.maximum(np.roll(e2, 4), np.roll(e2, -4))
    hg = np.ones(m2)
    # 15 dB (the Breath Light value) catches this recording's final t/k
    # bursts; 21 dB leaves only the lip smacks and tongue clicks.
    hits = np.flatnonzero((iso > float(AUDIO.get("click_db", 21))) & (e2 > -75))
    for i in hits:
        hg[max(0, i - 1):i + 2] = 0.1
    hg = np.convolve(hg, np.hanning(3) / np.hanning(3).sum(), "same")
    hg = np.pad(np.repeat(hg, h2), (0, len(v) - m2 * h2), constant_values=1.0)
    print(f"  mouth clicks: {len(hits)} repaired")
    return (v - hf) + hf * hg


def remap(x):
    """Source-timeline voice -> finished-video timeline. Every cut sits in a
    pause, so a 40 ms fade either side is inaudible."""
    out = np.zeros(N)
    f = int(0.04 * SR)
    ramp = np.sin(np.linspace(0, np.pi / 2, f)) ** 2
    for a, b, o in CLIPS:
        i0, i1 = int(round(a * SR)), min(len(x), int(round(b * SR)))
        seg = x[i0:i1].copy()
        seg[:f] *= ramp
        seg[-f:] *= ramp[::-1]
        oa = int(round(o * SR))
        out[oa:oa + len(seg)] += seg[:N - oa]
    return out


VOICE_CHAIN = ",".join([
    "highpass=f=80:p=2",
    "equalizer=f=240:t=q:w=1.0:g=-2.0",       # a little boxiness off
    "equalizer=f=3800:t=q:w=1.1:g=1.5",       # presence, not hype
    "deesser=i=0.30:m=0.5:f=0.5",
    "volume=15dB",
    "acompressor=threshold=-24dB:ratio=2:attack=12:release=220:knee=6",
    "acompressor=threshold=-12dB:ratio=5:attack=0.5:release=60:knee=4:detection=peak",
])


def process_voice():
    if not os.path.exists(RAW):
        extract()
    if not os.path.exists(DENOISED) or os.environ.get("BOLT_REDENOISE"):
        denoise()
    x, _ = sf.read(DENOISED, dtype="float64")
    y = remap(mouth_clicks(declick(x)))
    tmp = VOICE.replace(".wav", "-pre.wav")
    sf.write(tmp, y.astype(np.float32), SR, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", VOICE_CHAIN,
                    "-ar", str(SR), "-c:a", "pcm_f32le", VOICE], check=True)
    os.remove(tmp)
    v, _ = sf.read(VOICE, dtype="float64")
    v = np.pad(v, (0, max(0, N - len(v))))[:N]
    v *= db(AUDIO["voice_lufs"] - lufs(v))
    sf.write(VOICE, v.astype(np.float32), SR, subtype="FLOAT")
    print("saved", os.path.relpath(VOICE, ROOT), f"({lufs(v):.1f} LUFS)")
    return v


# ===================================================================== score
NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7,
        "G#": 8, "A": 9, "A#": 10, "B": 11}


def hz(name):
    pitch, octave = name[:-1], int(name[-1])
    midi = 12 * (octave + 1) + NOTE[pitch]
    return 440.0 * 2 ** ((midi - 69) / 12)


O = out_time
# (finished-video time, voicing). D major, open voicings, same palette as the
# reflection reels. One static sus2 holds through the whole practice screen.
PLAN = [
    (0.0,             ["D3", "A3", "E4", "F#4"]),             # welcome: Dadd9
    (O(5.30),         ["B2", "F#3", "A3", "C#4", "D4"]),      # loop: Bm9
    (O(10.90),        ["G2", "D3", "F#3", "A3", "B3"]),       # Gmaj9
    (O(18.40),        ["E2", "B2", "G3", "D4", "F#4"]),       # Em9
    (O(21.40),        ["A2", "E3", "G3", "C#4", "D4"]),       # A7sus -- the loop closes
    (O(26.30),        ["D2", "A2", "F#3", "A3", "E4"]),       # the purpose: home
    (O(33.30),        ["G2", "D3", "A3", "B3", "F#4"]),       # Gmaj9
    (O(40.30),        ["B2", "F#3", "A3", "D4", "E4"]),       # BOLT: Bm11
    (O(46.10),        ["G2", "D3", "F#3", "A3", "B3"]),       # what's interesting
    (O(54.90),        ["E2", "B2", "D3", "G3", "A3"]),        # Em7sus
    (O(62.60),        ["A2", "E3", "A3", "D4", "E4"]),        # not a maximum: Asus4
    (O(70.70),        ["G2", "D3", "B3", "D4"]),              # preparation: thin G
    (O(80.70),        ["E2", "B2", "G3", "D4"]),              # Em7
    (PRACTICE_IN,     ["D2", "A2", "E3", "A3"]),              # practice: still Dsus2
    (TIMER_END + 1.5, ["G2", "D3", "F#3", "B3"]),             # return
    (O(114.20),       ["D2", "A2", "F#3", "A3", "E4"]),       # starting point
    (O(122.60),       ["B2", "F#3", "A3", "C#4", "D4"]),      # Bm9
    (O(128.25),       ["G2", "D3", "F#3", "A3", "B3"]),       # Gmaj9
    (O(133.40),       ["A2", "E3", "G3", "C#4", "D4"]),       # A7sus
    (O(137.40),       ["D2", "A2", "F#3", "A3", "C#4", "E4"]),  # Dmaj9 -- home
]

PAD_AUTO = [
    (0.0, 0.0), (1.2, LV["intro"]), (O(5.3), LV["intro"]),
    (O(8.0), LV["science"]), (O(68.0), LV["science"]),
    (O(73.0), LV["prep"]), (PRACTICE_IN, LV["prep"]),
    (PRACTICE_IN + 2.5, LV["practice"]), (TIMER_START, LV["practice"]),
    (TIMER_START + 3.0, LV["timer"]), (TIMER_END, LV["timer"]),
    (PRACTICE_OUT, LV["practice"] + 0.04), (PRACTICE_OUT + 4.0, LV["closing"]),
    (SPEECH_OUT_END, LV["closing"] + 0.06), (END_CARD_START, LV["end"]),
    (TOTAL_DUR - 3.4, LV["end"]), (TOTAL_DUR, 0.0),
]
SHIMMER_AUTO = [(0, 0), (O(26.0), 0), (O(28.5), 0.45), (O(38.5), 0.40),
                (O(40.0), 0.0), (SPEECH_OUT_END - 2.0, 0.0),
                (SPEECH_OUT_END + 1.0, 0.42), (TOTAL_DUR - 3.0, 0.4), (TOTAL_DUR, 0)]
AIR_AUTO = [(0, 0), (SPEECH_OUT_END - 1.0, 0), (SPEECH_OUT_END + 3.0, 0.6),
            (TOTAL_DUR - 2.5, 0.5), (TOTAL_DUR, 0)]

t_all = np.arange(N) / SR
rng = np.random.RandomState(29)


def automation(pts, smooth_s=0.6):
    xs, ys = zip(*pts)
    v = np.interp(t_all, xs, ys)
    k = int(smooth_s * SR)
    c = np.cumsum(np.insert(v, 0, 0))
    sm = (c[k:] - c[:-k]) / k
    return np.concatenate([np.full(k - 1, sm[0]), sm])


def lowpass(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x, axis=0)


def chord_spans():
    spans = []
    for i, (start, notes) in enumerate(PLAN):
        end = PLAN[i + 1][0] if i + 1 < len(PLAN) else TOTAL_DUR
        spans.append((start, end, notes))
    return spans


def pad_layer(octave_up=False):
    """Detuned additive voices per chord, long crossfades between chords."""
    out = np.zeros((N, 2))
    for start, end, notes in chord_spans():
        a = max(0.0, start - 2.0)
        b = min(TOTAL_DUR, end + 3.0)
        i0, i1 = int(a * SR), int(b * SR)
        t = t_all[i0:i1]
        fin = np.clip((t - a) / 3.2, 0, 1)
        fout = np.clip((b - t) / 3.4, 0, 1)
        env = np.sin(fin * np.pi / 2) ** 2 * np.sin(fout * np.pi / 2) ** 2
        if start == 0.0:
            env = np.clip(t / 2.5, 0, 1) ** 2 * np.sin(fout * np.pi / 2) ** 2
        voices = notes[-2:] if octave_up else notes
        for j, name in enumerate(voices):
            f = hz(name) * (2 if octave_up else 1)
            gain = (0.30 if j == 0 else 0.22 / (1 + 0.3 * j)) * (0.5 if octave_up else 1)
            for ch, cents in ((0, -5.0), (1, 4.0)):
                det = 2 ** (cents / 1200)
                ph = rng.uniform(0, 2 * np.pi)
                sig = np.zeros_like(t)
                for k in range(1, 5):
                    sig += np.sin(2 * np.pi * f * det * k * t + ph * k) / k ** 2.4
                lfo = 1 + 0.10 * np.sin(2 * np.pi * (0.035 + 0.011 * j) * t + ph)
                out[i0:i1, ch] += gain * env * sig * lfo
    return lowpass(out, 2400 if not octave_up else 4200)


def root_layer():
    """Very low sine on the chord root -- warmth, felt more than heard."""
    out = np.zeros(N)
    for start, end, notes in chord_spans():
        a, b = max(0.0, start - 1.5), min(TOTAL_DUR, end + 2.0)
        i0, i1 = int(a * SR), int(b * SR)
        t = t_all[i0:i1]
        env = (np.sin(np.clip((t - a) / 2.5, 0, 1) * np.pi / 2) ** 2 *
               np.sin(np.clip((b - t) / 2.5, 0, 1) * np.pi / 2) ** 2)
        f = hz(notes[0])
        while f > 70:
            f /= 2
        out[i0:i1] += 0.5 * env * np.sin(2 * np.pi * f * t)
    return np.stack([out, out], axis=1)


def felt_piano(f, vel, dur=7.0):
    """Soft felt-piano tone: slightly inharmonic partials, faster decay up
    the series, two detuned strings, a muted hammer."""
    t = np.arange(int(dur * SR)) / SR
    B = 0.00035
    x = np.zeros_like(t)
    for k in range(1, 11):
        fk = k * f * np.sqrt(1 + B * k * k)
        if fk > 7000:
            break
        amp = k ** -1.7 * np.exp(-(k - 1) * (1.15 - vel))
        tau = 3.4 * (220 / f) ** 0.3 / (1 + 0.55 * (k - 1))
        env = 0.72 * np.exp(-t / tau) + 0.28 * np.exp(-t / (tau * 3.5))
        for cents in (-0.9, 0.9):
            x += amp * env * np.sin(2 * np.pi * fk * 2 ** (cents / 1200) * t
                                    + rng.uniform(0, 2 * np.pi))
    x *= 1 - np.exp(-t / 0.007)
    hammer = lowpass(rng.randn(len(t)), 900) * np.exp(-t / 0.018) * 0.06
    x = lowpass(x + hammer, 2600)
    x[-int(0.6 * SR):] *= np.linspace(1, 0, int(0.6 * SR))
    return x * vel


def chord_at(t):
    cur = PLAN[0][1]
    for start, notes in PLAN:
        if start <= t:
            cur = notes
    return cur


def pauses():
    """(start, end) of every natural pause >= 0.45 s that survives the cut,
    finished-video time."""
    with open(WORDS_PATH) as f:
        words = json.load(f)["words"]
    out = []
    for a, b in zip(words, words[1:]):
        if b["s"] - a["e"] < 0.45:
            continue
        s, e = O(a["e"]), O(b["s"])
        if e - s >= 0.45:
            out.append((s, e))
    return out


def piano_events():
    """Notes only in pauses, and only while he is explaining: none from the
    preparation onwards until the talking head returns."""
    ev = []
    quiet0, quiet1 = O(76.0), PRACTICE_OUT + 2.0
    for k, (s, e) in enumerate(pauses()):
        if s < 4.0 or quiet0 <= s < quiet1 or s > O(137.0):
            continue
        top = chord_at(s + 0.3)
        hi = [hz(n) * 2 for n in top[-3:]]
        if k % 2 == 0 or e - s > 1.2:
            ev.append((s + 0.12, hi[k % 3], 0.36))
        if e - s > 1.6:
            ev.append((s + 0.70, hi[(k + 1) % 3], 0.30))
    # the loop closes: a slow two-note figure after "feedback loop"
    lp = O(25.30)
    ev += [(lp, hz("A4"), 0.32), (lp + 0.5, hz("D5"), 0.28)]
    # home: arpeggio after the last word, then into the end card
    ev += [(SPEECH_OUT_END + 0.35, hz("F#5"), 0.34),
           (SPEECH_OUT_END + 1.25, hz("A5"), 0.28),
           (END_CARD_START + 1.1, hz("E5"), 0.30),
           (END_CARD_START + 2.6, hz("D5"), 0.32)]
    return sorted(ev)


def piano_layer():
    out = np.zeros((N + 8 * SR, 2))
    for i, (t0, f, vel) in enumerate(piano_events()):
        x = felt_piano(f, vel)
        pan = 0.5 + 0.14 * np.sin(i * 1.7)
        i0 = int(t0 * SR)
        out[i0:i0 + len(x), 0] += x * (1 - pan) * 2
        out[i0:i0 + len(x), 1] += x * pan * 2
    return out[:N]


def air_layer():
    """Band-limited noise on a slow swell -- end card only, never during the
    hold (a breath-like swell would cue the viewer to breathe)."""
    n = rng.randn(N, 2)
    n = sosfilt(butter(2, [350, 2400], "band", fs=SR, output="sos"), n, axis=0)
    cycle = 0.5 - 0.5 * np.cos(2 * np.pi * t_all / 9.5)
    return n * (0.15 + 0.85 * cycle)[:, None] * 0.05


def reverb(x, seconds=4.2, wet=0.38, seed=11):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.empty_like(x)
    size = 1 << int(np.ceil(np.log2(len(x) + n)))
    for ch in range(x.shape[1]):
        ir = np.random.RandomState(seed + ch).randn(n) * np.exp(-t / (seconds / 6.9))
        ir = lowpass(ir, 5000)
        ir[: int(0.02 * SR)] = 0
        ir /= np.sqrt((ir ** 2).sum())
        y = np.fft.irfft(np.fft.rfft(x[:, ch], size) * np.fft.rfft(ir, size), size)
        out[:, ch] = x[:, ch] + wet * y[: len(x)]
    return out


def build_score():
    pad = pad_layer() * automation(PAD_AUTO)[:, None]
    shimmer = pad_layer(octave_up=True) * automation(SHIMMER_AUTO)[:, None]
    root = root_layer() * 0.16 * automation(PAD_AUTO)[:, None]
    air = air_layer() * automation(AIR_AUTO)[:, None]
    piano = piano_layer() * 0.55
    dry = pad + root + piano * 0.75
    wet_more = reverb(shimmer + air + piano * 0.6, seconds=6.0, wet=0.75, seed=31)
    mix = reverb(dry, wet=0.36) + wet_more * 0.8
    tail = np.clip((TOTAL_DUR - t_all) / 3.2, 0, 1) ** 1.6
    mix *= tail[:, None]
    return mix * (0.5 / np.max(np.abs(mix)))


def load_track(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2",
                          "-ar", str(SR), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    x = np.frombuffer(raw, dtype="<f4").reshape(-1, 2).astype(np.float64)
    x = np.pad(x, ((0, max(0, N - len(x))), (0, 0)))[:N]
    fin = np.clip(t_all / 2.0, 0, 1)
    fout = np.clip((TOTAL_DUR - t_all) / 3.5, 0, 1) ** 1.5
    # a licensed track gets the same section levels as the score
    lv = automation(PAD_AUTO) / max(LV.values())
    return x * (fin * fout * lv)[:, None]


# ======================================================================= mix
def duck_curve(voice, duck_db):
    """Gain curve that dips the music while he is speaking. Slow release so
    the music swells back in each pause rather than pumping."""
    hop = int(0.02 * SR)
    frames = len(voice) // hop
    rms = np.sqrt((voice[:frames * hop].reshape(frames, hop) ** 2).mean(1) + 1e-12)
    active = (20 * np.log10(rms) > -42).astype(float)
    g = np.zeros(frames)
    a_att, a_rel = np.exp(-1 / (0.08 / 0.02)), np.exp(-1 / (0.55 / 0.02))
    level = 0.0
    for i, v in enumerate(active):
        coef = a_att if v > level else a_rel
        level = coef * level + (1 - coef) * v
        g[i] = level
    g = np.repeat(g, hop)
    g = np.pad(g, (0, N - len(g)), mode="edge")[:N]
    return db(-duck_db * g)


def finish(mix, path):
    tmp = path.replace(".wav", "-pre.wav")
    sf.write(tmp, mix.astype(np.float32), SR, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp,
                    "-af", "alimiter=limit=0.891:attack=3:release=60:level=false",
                    "-ar", str(SR), "-c:a", "pcm_s24le", path], check=True)
    os.remove(tmp)
    out, _ = sf.read(path)
    peak = 20 * np.log10(np.max(np.abs(out)))
    print("saved", os.path.relpath(path, ROOT),
          f"({lufs(out):.1f} LUFS, peak {peak:.1f} dBFS, {TOTAL_DUR:.2f}s)")


def main():
    voice = process_voice()

    track = MUSIC_CFG.get("track")
    if track:
        music = load_track(os.path.join(REEL_DIR, track))
        print("music: using", track)
    else:
        music = build_score()
        print("music: original generated score")
    music *= db(AUDIO["music_lufs"] - lufs(music) + MUSIC_CFG.get("gain_db", 0))
    sf.write(MUSIC, music.astype(np.float32), SR, subtype="FLOAT")
    print("saved", os.path.relpath(MUSIC, ROOT), f"({lufs(music):.1f} LUFS)")

    music *= duck_curve(voice, MUSIC_CFG.get("duck_db", 5.0))[:, None]
    mix = voice[:, None] + music
    gain = db(FINAL_LUFS - lufs(mix))
    finish(mix * gain, MIX)
    finish(np.stack([voice, voice], 1) * gain, MIX.replace(".wav", "-nomusic.wav"))

    # level report for the brief: music under voice, and inside the hold
    def rms_db(x):
        return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
    m = music * gain
    i0, i1 = int((TIMER_START + 3) * SR), int(TIMER_END * SR)
    j0, j1 = int(O(8.0) * SR), int(O(60.0) * SR)
    print(f"music RMS: explanation {rms_db(m[j0:j1]):.1f} dBFS, "
          f"timer {rms_db(m[i0:i1]):.1f} dBFS")


if __name__ == "__main__":
    main()
