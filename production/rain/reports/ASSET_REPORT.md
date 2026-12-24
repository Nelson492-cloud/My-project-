# Asset inspection: "The Rain" story (Naomi / Ji-hoon / Kang Do-yoon)

## Tools
FFmpeg/ffprobe, Python 3 with OpenCV 4.11, Pillow, NumPy and faster-whisper (offline "small" model): all present. Nothing to install.

## Voiceover
- 1 file: `freecompress-k0t2y6y0vxrmt0d2mrqbxtzfrc.mp3`, MP3, mono, 24 kHz, 160 kbps.
- Duration **21:00.8 (1260.8 s)**, not 32 minutes.
- Transcribed with word timings (`analysis/transcript.json`). The story starts at 0.0 s ("The rain hit Gangnam like a slap")
  and ends at 21:00 ("…on those courthouse steps?"). No leaked prompt text or stray words found.
- Calls to action inside the narration: 1:54 (like + comments), 9:56 (subscribe), 18:49 (like), 20:50 (closing like/subscribe).

## Images
- 4 zips (rain, rain2, rain_3, rain_4) → **115 JPEG images** (not 140/160): 95 at 1376×768, 20 at 1344×756. All open fine.
- No exact duplicates. Filenames are descriptions + hash (e.g. `Man_cutting_red_ribbon_0c26467d.jpg`), not numbers,
  so order must come from the story. Numbered R001–R115 alphabetically in `analysis/manifest.json`; contact sheets in `analysis/sheet_*.jpg`.
- 33 images have dark edges: real black bars of 12–40 px top/bottom on most (R043's top bar contains camera EXIF text),
  plus dark picture content on R074, R103, R104 (left untouched).

## Other assets
- No background music or sound-effect files were supplied.

## Originals
Read only. Everything is extracted and processed in `work_rain/` (not committed); the uploads are untouched.
