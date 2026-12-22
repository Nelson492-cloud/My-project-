# Desert facts short (60 s, 1080x1920)

- 10 supplied portrait posts, shown in story order 1,3,2,4,5,6,7,8,9,10 (Sahara size before Antarctica).
- Narration: ElevenLabs "Alan - Deep Documentary Narrator" (eleven_v4), 54.5 s, starts at 0.6 s.
  Image changes are placed on the narration's word timings (`CUTS` in render.py).
- Audio: voice compressed + loudnorm, quiet synthetic wind bed ~17 dB under the voice (-32 dB), about -14 LUFS overall. Voice and wind are mixed as separate stems; the 0.6 s lead-in is explicit silence.
- Motion: Ken Burns per shot (push-ins, pull-backs, light camera shake on the flood and sandstorm),
  0.45 s crossfades, foreground over a blurred, darkened copy of the picture.
- Run from the working folder (images in img/01..10.jpg): `python3 render.py OUT.mp4`
