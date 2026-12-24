# "The Rain" storytelling video (Naomi / Ji-hoon / Kang Do-yoon)

Pipeline (run from a work folder holding the extracted images and the voiceover; media never committed):

1. `transcribe.py` – faster-whisper word timestamps → `analysis/transcript.json`.
2. `build_audio.py` – narration used whole (no intro leak, all calls to action kept by request): 70 Hz high-pass,
   light presence EQ, gentle compression, two-pass loudnorm to −14 LUFS, 0.6 s lead-in, 4 s tail.
3. `faces.py` – Haar face boxes for face-aware framing.
4. `cues.py` – 209 story cues: each of the 115 images anchored to the phrase it illustrates
   (suffix b/c/d = tighter alternate angle of an image already shown).
5. `resolve.py` – matches anchors to word timings → `analysis/timeline.json` (holds >17 s get an auto angle change).
6. `render.py` – Ken Burns / drifts / reveals at 2560×1440, crossfades, letterbox bars trimmed, x264 CRF 17, 1080p30.
7. `verify.py` – format, full decode, black frames, silences, ORB check that every image appears, audio sync.

Decisions: 115 images (all supplied), 21:01 natural length, calls to action kept, no music (none supplied).
