# Asset inspection: "Cheater" story (Saidaboj / Daniel / Victoria Hayes / Marcus Reed)

## Tools
FFmpeg/ffprobe, Python 3, OpenCV 4.11, Pillow, NumPy, faster-whisper (offline): all installed. Nothing missing.

## Voiceover
- 1 file: `Saidaboj.mp3`, MP3, mono, 24 kHz, 40 kbps (low bitrate, but clear speech).
- Duration **43:37 (2617.4 s)**, not 32 minutes.
- Opens directly on the story ("Get out of my house, Saidaboj."). No leaked prompt text at the start.
- **One stray word**: "Writing." at 23:37.3 (between "...she had everything." and "The evening of the
  shareholders gala finally arrived."). The same artefact appeared in an earlier project. Proposed: cut ~1.4 s.
- Calls to action: 9:55 (like/subscribe/comments, mid-story) and 43:09 (closing).

## Images
- 6 zips → **176 JPEGs** (not 140/160): 156 at 1376×768, 20 at 1344×756. All open fine.
- No exact or near duplicates (perceptual hash).
- Filenames are descriptions + hash, not numbers: order must follow the story. Numbered C001–C176
  alphabetically in `analysis/manifest.json`; contact sheets `analysis/sheet_1..8.jpg`.
- 11 images have dark edges: 6 thin letterbox bars (trimmed in render), the rest are dark picture content (kept).

## Other assets
- No music or sound-effect files supplied.

## Originals
Read only; everything is extracted/processed in `work_cheater/` (not committed).
