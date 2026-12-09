import asyncio,json
from pathlib import Path
import edge_tts
OUT=Path(__file__).resolve().parent.parent/'output/box-breathing-signature/voice'
LINES={
 'settle':'Sit comfortably. Let your shoulders soften.',
 'eyes':"You can close your eyes. I'll guide each breath.",
 'comfort':'Keep it gentle. If you feel uncomfortable, breathe normally.',
 'pattern':'Four seconds for each part. Let your breath out softly.',
 'in':'Breathe in.', 'hold':'Hold softly.', 'out':'Breathe out.', 'pause':'Pause.',
 'return':'Let your breathing return to its own rhythm.',
 'notice':'Nothing to achieve. Just notice how you feel.',
 'end':'Take your time.'}
async def main():
 for name,text in LINES.items():
  path=OUT/f'{name}.mp3'
  if path.exists() and path.stat().st_size>0:continue
  await edge_tts.Communicate(text,'en-AU-NatashaNeural',rate='-18%',pitch='-2Hz').save(str(path))
  print(name,flush=True)
 (OUT/'script.json').write_text(json.dumps(LINES,indent=2))
asyncio.run(main())
