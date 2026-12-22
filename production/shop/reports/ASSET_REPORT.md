# Asset Inspection Report — "Shop" story (Ivana / Min-jae / So-yeon)

## Originals (read-only, untouched)
`/root/.claude/uploads/843f1d23-f303-58f5-a717-2416fdf6698e/`
- `shop.zip`, `shop2.zip`, `shop3.zip`, `shop_4.zip`, `shop_5.zip`: images
- `shop1`: **empty file (0 bytes)**. The upload failed; it contains nothing.
- `Ill_write_the_compl_compressed_by_happyscribe.com.mp3`: voiceover
- Working copies extracted to `work_shop/assets_extracted/`.

## Images
| Folder | Files |
|---|---|
| shop | 26 |
| shop2 | 39 (incl. `image.png_5cf7fe35.jpg`) |
| shop3 | 37 |
| shop 4 | 37 |
| shop 5 | 37 |
| **Total** | **176 files, 175 unique** |

- JPEG RGB: 156 at 1376×768, 20 at 1344×756 (≈16:9).
- No sequence numbers in the filenames (descriptive name + random hash). The folders are interleaved
  alphabetical slices, so story order comes from matching images to the narration.
- **Duplicate:** `shop2/image.png_5cf7fe35.jpg` (S176) = `Woman_listening_outside_door` (S111).
- **26 images have thin black bars** (mostly 12 px, top and/or bottom) that would show during
  camera moves. They'll be trimmed in the working copies.
- Image IDs S001–S176 in `analysis/manifest.json`; contact sheets in `analysis/contact/`.

## Voiceover
- MP3, 44.1 kHz stereo, 64 kbps, **35:08.7** (2108.7 s). Mean −18.0 dB, peak −0.4 dB, no gaps > 1.5 s.
- Story: Ivana Johnson, Nigerian founder of a Seoul luxury fashion chain ("Sterling Fashion"), meets
  her husband Kang Min-jae's mistress Yoon So-yeon in her own store, uncovers his plan to steal the
  company, and exposes him at the Saturday launch gala.

### Problems found in the voiceover
1. **0:00–0:21.9: leaked AI prompt read aloud:** "I'll write the complete story in three consecutive
   batches… satisfying Afro-Korean revenge storyline. Writing," → the story starts with
   "Welcome to our store, ma'am."
2. **12:31: stray "Writing"** before "Ivana stared at the ownership transfer documents".
3. **21:30: stray "Writing"** before "Saturday evening finally arrived".
4. TTS name drift ("So-yeon / Seo-yeon / Sayohyeon", "Ivana / Yvanna"). Can't be fixed without re-recording.
5. Two mid-video calls to action (8:53–9:07 "like and subscribe…", 21:07–21:30 "If you're still following…").
   Left in by default.

With 1–3 removed, the narration is about **34:46**, roughly 2¾ minutes over the 32-minute target.

## Music / SFX
None supplied.

## Tools
FFmpeg 6.1.1, Python 3, Pillow, NumPy, OpenCV 4.11, faster-whisper: all installed from the
previous project. Nothing new needed.
