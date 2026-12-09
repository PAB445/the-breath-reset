#!/usr/bin/env python3
"""
Word-level transcript for the Retrain "BOLT score" reel. Run with the ASR venv:

  HF_HOME=tmp/.hf tmp/.venv-asr/bin/python tmp/transcribe_bolt_score.py

Writes tmp/bolt-score-words.json -- {"segments": [...], "words": [{"w", "s",
"e"}]} -- in SOURCE seconds. Every cut, caption and graphic in
assets/social/instagram/practices/bolt-score/edit.json is timed from it.
Only needs re-running after new footage.
"""
import json
import os

from faster_whisper import WhisperModel

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCE = os.path.join(ROOT, "assets", "social", "instagram", "practices",
                      "bolt-score", "source.mov")
OUT = os.path.join(HERE, "bolt-score-words.json")

PROMPT = ("Welcome to the Retrain phase of The Breath Reset. Overbreathing, CO2, "
          "air hunger, dizziness. The BOLT score breath-hold test. Diaphragm. "
          "Breathe Light.")

model = WhisperModel("medium.en", device="cpu", compute_type="int8")
segments, _ = model.transcribe(SOURCE, word_timestamps=True, beam_size=5,
                               initial_prompt=PROMPT, vad_filter=False)
words, segs = [], []
for seg in segments:
    print(f"[{seg.start:6.2f} - {seg.end:6.2f}] {seg.text}", flush=True)
    segs.append({"s": round(seg.start, 3), "e": round(seg.end, 3),
                 "text": seg.text.strip()})
    for w in seg.words:
        words.append({"w": w.word.strip(), "s": round(w.start, 3),
                      "e": round(w.end, 3), "p": round(w.probability, 3)})

with open(OUT, "w") as f:
    json.dump({"segments": segs, "words": words}, f, indent=0)
print("saved", os.path.relpath(OUT, ROOT), len(words), "words")
