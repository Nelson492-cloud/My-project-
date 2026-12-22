"""60 s vertical (1080x1920) desert short from 10 portrait posts, synced to the narration.
Each post is shown full-width (text never cropped) over a blurred, darkened copy of itself.
Usage: python3 scripts/render.py OUT.mp4 [START_S END_S]
"""
import sys, subprocess
import numpy as np, cv2

W, H, FPS, DUR = 1080, 1920, 30, 60.0
LEAD = 0.6  # narration starts 0.6 s in
# cut points (video time) = word timings from the voiceover + LEAD, a beat before each new sentence
CUTS = [0, 5.3, 12.4, 18.1, 22.8, 26.3, 32.6, 39.9, 44.7, 51.2, DUR]
# per shot: (zoom_start, zoom_end, focus_x, focus_y, shake)  focus in image fractions
MOVES = [
    (1.00, 1.13, 0.50, 0.33, 0.0),   # 1 sandworm: steady push into the mouth
    (1.08, 1.00, 0.50, 0.35, 0.0),   # 2 Earth: pull back to reveal the Sahara
    (1.00, 1.08, 0.45, 0.40, 0.0),   # 3 Antarctica: push toward the crevasse
    (1.00, 1.09, 0.42, 0.30, 0.0),   # 4 dune: rise up the dune crest
    (1.07, 1.00, 0.50, 0.40, 0.0),   # 5 heat: slow pull back over cracked ground
    (1.00, 1.08, 0.40, 0.38, 0.0),   # 6 cold night: push onto the man's face
    (1.00, 1.09, 0.62, 0.42, 1.5),   # 7 flash flood: push in, slight handheld jitter
    (1.02, 1.10, 0.45, 0.40, 2.5),   # 8 sandstorm: push in, buffeted camera
    (1.09, 1.00, 0.50, 0.42, 0.0),   # 9 lone walker: pull back, emptiness grows
    (1.00, 1.06, 0.50, 0.35, 0.0),   # 10 call to action: gentle push
]
XF = 0.45  # crossfade length
# story order of the uploaded posts (Sahara size before Antarctica)
ORDER = [1, 3, 2, 4, 5, 6, 7, 8, 9, 10]

def ease(t):
    s = t * t * (3 - 2 * t)
    return 0.5 * t + 0.5 * s

def load(i):
    im = cv2.imread(f'img/{ORDER[i]:02d}.jpg', cv2.IMREAD_COLOR)
    fw = W; fh = int(round(im.shape[0] * W / im.shape[1]))
    # foreground at 1.25x for clean zooming
    fg = cv2.resize(im, (int(fw * 1.25), int(fh * 1.25)), interpolation=cv2.INTER_AREA if im.shape[1] > fw * 1.25 else cv2.INTER_CUBIC)
    # background: cover the frame, heavy blur, darkened
    pic = im[:int(im.shape[0] * 0.60)]   # picture only, no caption text
    s = max(W / pic.shape[1], H / pic.shape[0]) * 1.10
    bg = cv2.resize(pic, (int(pic.shape[1] * s), int(pic.shape[0] * s)), interpolation=cv2.INTER_AREA)
    y0 = (bg.shape[0] - H) // 2; x0 = (bg.shape[1] - W) // 2
    bg = bg[y0:y0 + H, x0:x0 + W]
    bg = cv2.GaussianBlur(bg, (0, 0), 38)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    shade = 0.45 * np.clip((0.86 - yy) / 0.36, 0, 1)   # fades to black toward the bottom
    bg = bg.astype(np.float32) * shade
    # feathered mask so the foreground melts into the background top/bottom
    m = np.ones(fg.shape[:2], np.float32)
    f = int(fg.shape[0] * 0.05)
    ramp = np.linspace(0, 1, f, dtype=np.float32)[:, None]
    m[:f] *= ramp; m[-f:] *= ramp[::-1]
    return fg, bg, m, fh

SHOTS = [load(i) for i in range(10)]

def shot_frame(k, t_local, dur):
    fg, bg, m, fh = SHOTS[k]
    z0, z1, fx, fy, shake = MOVES[k]
    p = ease(min(max(t_local / dur, 0), 1))
    z = z0 * (z1 / z0) ** p
    sc = z / 1.25  # fg is stored at 1.25x
    # place: image centred in frame at zoom 1, then zoom about the focus point
    cy0 = H / 2
    px = fx * fg.shape[1]; py = fy * fg.shape[0]
    # focus point position in frame at zoom 1
    tx1 = px / 1.25; ty1 = cy0 - fh / 2 + py / 1.25
    ox = tx1 - px * sc; oy = ty1 - py * sc
    # keep the image covering the frame width (never show side gaps)
    ox = min(0, max(W - fg.shape[1] * sc, ox))
    if shake:
        ox += shake * (np.sin(t_local * 13.1) + 0.6 * np.sin(t_local * 29.3))
        oy += shake * (np.cos(t_local * 11.7) + 0.6 * np.sin(t_local * 23.9))
    A = np.float32([[sc, 0, ox], [0, sc, oy]])
    f = cv2.warpAffine(fg, A, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    a = cv2.warpAffine(m, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[..., None]
    # background drifts slowly with the shot
    bz = 1 + 0.04 * p
    B = cv2.getRotationMatrix2D((W / 2, H / 2), 0, bz)
    b = cv2.warpAffine(bg, B, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return f.astype(np.float32) * a + b * (1 - a)

def frame(t):
    k = max(i for i in range(10) if CUTS[i] <= t) if t < DUR else 9
    s0, s1 = CUTS[k], CUTS[k + 1]
    # each shot is rendered over [s0 - XF/2, s1 + XF/2] so crossfades have material on both sides
    a0 = s0 - XF / 2 if k else 0
    out = shot_frame(k, t - a0, (s1 + XF / 2) - a0)
    if k + 1 < 10 and t > s1 - XF / 2:          # fade into next shot
        nk = k + 1; n0 = CUTS[nk] - XF / 2
        w = (t - (s1 - XF / 2)) / XF
        nxt = shot_frame(nk, t - n0, (CUTS[nk + 1] + XF / 2) - n0)
        out = out * (1 - w) + nxt * w
    elif k > 0 and t < s0 + XF / 2:             # still finishing fade from previous shot
        pk = k - 1; p0 = CUTS[pk] - XF / 2 if pk else 0
        w = (t - (s0 - XF / 2)) / XF
        prv = shot_frame(pk, t - p0, (s0 + XF / 2) - p0)
        out = prv * (1 - w) + out * w
    if t < 0.35: out *= t / 0.35
    if t > DUR - 1.2: out *= max(0, (DUR - t) / 1.2)
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    out = sys.argv[1]
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p',
                            '-g', '60', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for n in range(int(round(t0 * FPS)), int(round(t1 * FPS))):
        enc.stdin.write(frame(n / FPS).tobytes())
    enc.stdin.close(); enc.wait()
