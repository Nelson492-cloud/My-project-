# "Most dangerous places where entry is forbidden" short (60 s, 1080x1920)

- 9 supplied posts in upload order. Image 3 (second Mashco Piro post, caption cut off) is shown as its photo only.
- Narration: ElevenLabs "Alan - Deep Documentary Narrator" (eleven_v4), 67.4 s generated; pauses trimmed to 0.3 s
  and tempo x1.109 (pitch kept) to fit 58.9 s, 0.4 s lead-in. Word timings from local faster-whisper set `CUTS`.
- Myths in the captions are narrated as claims ("it's said", "legend says"); Ramree is cited as the Guinness entry.
- Audio: voice and dark ambience (filtered brown noise + 55 Hz hum, -32 dB, ~17 dB under the voice) mixed as stems, -13.8 LUFS.
- Motion: Ken Burns per shot, ground rumble on the opening chasm, fire flicker on the Door to Hell,
  colour slowly drains on Poveglia; 0.45 s crossfades over a blurred, darkened copy of each picture.
- Run from the working folder (images in img/): `python3 render.py OUT.mp4`
