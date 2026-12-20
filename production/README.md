# Storytelling video production pipeline

Final output (not in git, too large): `FINAL VIDEO/YouTube_Storytelling_Final_1080p.mp4`.
Working files (extracted images, cleaned audio, render chunks): `work/` (git-ignored).

## Pipeline (run from `work/`)
1. `transcribe.py`: word-timestamped transcript of the voiceover (faster-whisper small).
2. `check_cut.py` / `build_audio.py`: remove the leaked prompt intro (0:00–0:15.3) and the two stray
   "Writing" words; light EQ/compression; two-pass loudnorm to -14 LUFS / -1.5 dBTP.
3. `faces.py`: face detection for framing.
4. `cues.py` + `resolve.py`: story timeline. Each image is anchored to a phrase in the narration;
   long holds get alternate-angle shots; writes `analysis/timeline.json`.
5. `render.py START END OUT`: Ken Burns / pans / crossfades (sub-pixel, OpenCV) piped to x264.
6. Concat chunks, mux AAC 192k with `+faststart`.
7. `verify.py`: format, full decode, black frames, silence, on-screen image identification, A/V offset.

See `reports/EDIT_TIMELINE.md` for every shot and `reports/verification.json` for the final checks.
