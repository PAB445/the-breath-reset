#!/usr/bin/env python3
"""
Builds captions.srt for the Retrain "BOLT score" reel from the word
timestamps (tmp/bolt-score-words.json) and the phrase list below.

  python3 tmp/make_bolt_score_captions.py           # refuses to overwrite
  python3 tmp/make_bolt_score_captions.py --force   # rebuild from scratch

The SRT is on the *finished-video* timeline (cuts and the timer included), so
it uploads alongside the MP4 as-is and is what the renderer burns in. After it
exists, edit captions.srt directly. Only rebuild after a change to the
timeline in edit.json (rebuilding discards hand edits).

Phrases follow what is actually said (Australian spelling), not the script.
A cue containing <i>...</i> renders as a highlighted line: larger Instrument
Serif, the <i> words in sage italic. A newline is an explicit line break.
"""
import json
import os
import re
import sys

from bolt_score_edit import CLIPS, CAPTIONS_PATH, ROOT, WORDS_PATH, out_time

PHRASES = [
    "Welcome to the Retrain phase of The Breath Reset.",
    "When we’re stressed, anxious or switched on,",
    "we often breathe more air than we need without realising.",
    "This can reduce the CO₂ levels in our blood,",
    "creating uncomfortable sensations like dizziness,",
    "tightness or air hunger.",
    "These sensations can make us more anxious,",
    "causing us to breathe even more",
    "and creating an unhelpful feedback loop.",
    "In this phase,",
    "we’re going to become\n<i>more comfortable</i>",
    "with the sensations associated with rising CO₂,",
    "so we don’t immediately react to that feeling of air hunger",
    "by panicking or breathing more.",
    "Let’s get a baseline using a simple breath-hold test",
    "called the BOLT score.",
    "What’s interesting is that during a short breath-hold,",
    "the initial urge to breathe is largely driven by rising CO₂",
    "rather than a significant lack of oxygen.",
    "And we’re interested in how quickly that first urge appears,",
    "which can often be felt in the throat or in the diaphragm.",
    "This is not a maximum breath-hold test.",
    "We are just measuring when that first urge appears.",
    "So I want you to start by sitting comfortably,",
    "relax your shoulders and jaw, and allow your breathing to settle.",
    "No big breaths or preparation.",
    "As soon as you feel the first clear urge to breathe,",
    "release your nose, breathe normally and note your time.",
    "Let’s take a normal inhale through your nose",
    "and a normal exhale.",
    "Now gently pinch your nose and hold your breath.",
    "Stop at the first urge to breathe and resume normal breathing.",
    "What time did you get?",
    "That’s your starting point.",
    "I’d like you to repeat this test daily",
    "and combine it with my Breathe Light exercise,",
    "which I’ll link in the comments,",
    "where we practise breathing less air",
    "and becoming more comfortable with the gentle build-up of CO₂.",
    "Try this consistently over the next few weeks",
    "and notice how your BOLT score changes.",
    "More importantly, notice whether anything changes",
    "in how you breathe and respond to stress throughout the day.",
]

# Whisper mishearings, fixed before alignment: (heard, near source time) -> said
CORRECTIONS = {("by", 119.68): "Light"}

LEAD = 0.05          # caption appears just before the first word
TAIL_PLAIN = 0.30    # and lingers a beat after the last
TAIL_HERO = 0.90     # highlighted lines linger longer, so they land
TAIL_LAST = 0.80
GAP = 0.06           # never two cues on screen at once


def letters(s):
    return re.sub(r"[^a-z]", "", re.sub(r"<[^>]+>", "", s.lower()))


def kept(w):
    m = (w["s"] + w["e"]) / 2
    return any(a <= m <= b for a, b, _ in CLIPS)


def load_words():
    with open(WORDS_PATH) as f:
        words = [w for w in json.load(f)["words"] if kept(w)]
    for (heard, near), said in CORRECTIONS.items():
        for w in words:
            if letters(w["w"]) == heard and abs(w["s"] - near) < 0.5:
                w["w"] = said
    return words


def align(words):
    """Consume whisper words for each phrase by matching letter counts --
    robust to punctuation, hyphenation and z/s spelling."""
    cues, i = [], 0
    for text in PHRASES:
        need = len(letters(text))
        got, first = 0, i
        while got < need:
            got += len(letters(words[i]["w"]))
            i += 1
        if got != need:
            sys.exit(f"alignment drift at: {text!r} ({got} vs {need} letters)")
        a, b = words[first], words[i - 1]
        s = a["s"] if a["e"] - a["s"] <= 0.7 else a["e"] - 0.35
        e = b["e"] if b["e"] - b["s"] <= 0.7 else b["s"] + 0.5
        cues.append([s, e, text])
    if i != len(words):
        sys.exit(f"{len(words) - i} words left over -- phrase list incomplete")
    return cues


def to_output(cues):
    out = []
    for k, (s, e, text) in enumerate(cues):
        hero = "<i>" in text
        start = out_time(s) - LEAD
        end = out_time(e) + (TAIL_HERO if hero else TAIL_PLAIN)
        if k + 1 < len(cues):
            end = min(end, out_time(cues[k + 1][0]) - LEAD - GAP)
        else:
            end = out_time(e) + TAIL_LAST
        out.append((max(0.0, start), end, text))
    return out


def stamp(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(cues, path):
    with open(path, "w") as f:
        for n, (s, e, text) in enumerate(cues, 1):
            f.write(f"{n}\n{stamp(s)} --> {stamp(e)}\n{text}\n\n")
    print("saved", os.path.relpath(path, ROOT), f"({len(cues)} cues)")


if __name__ == "__main__":
    if os.path.exists(CAPTIONS_PATH) and "--force" not in sys.argv:
        sys.exit("captions.srt exists -- edit it directly, or pass --force "
                 "to rebuild (discards hand edits)")
    write_srt(to_output(align(load_words())), CAPTIONS_PATH)
