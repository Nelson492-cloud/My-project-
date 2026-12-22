"""60 s vertical (1080x1920) "ocean scarier than space" short from 5 posts, synced to the narration.
Each post is shown full-width (text never cropped) over a blurred, darkened copy of itself.
Usage: python3 scripts/render.py OUT.mp4 [START_S END_S]
"""
import sys, subprocess
import numpy as np, cv2

W, H, FPS, DUR = 1080, 1920, 30, 59.0
LEAD = 0.6  # narration starts 0.6 s in
# cut points (video time) = narration word timings + 2.0 s lead-in, a beat before each new idea
CUTS = [0, 12.1, 16.9, 22.8, 35.1, 46.55, DUR]
# per shot: file, fg crop rows (fractions), bg source rows, (zoom0, zoom1, focus_x, focus_y), shake, effect
SHOTS_CFG = [
    ('01.jpg', (0, 1), (0.10, 0.55), (1.00, 1.07, 0.55, 0.32), 0.0, 'sway'),       # title over the stormy sea, rolling swell
    ('03.jpg', (0, 0.575), (0.00, 0.55), (1.00, 1.10, 0.45, 0.45), 0.0, None),     # salt mountain (photo only)
    ('02.jpg', (0, 1), (0.00, 0.55), (1.06, 1.00, 0.60, 0.35), 0.0, None),         # salt + 40-story caption: pull back
    ('04.jpg', (0, 1), (0.05, 0.60), (1.00, 1.08, 0.50, 0.22), 0.0, 'sway_slow'),  # Mauna Kea: push down from the summit
    ('05.jpg', (0, 1), (0.00, 0.55), (1.00, 1.08, 0.60, 0.33), 0.0, 'sway_slow'),  # shipwrecks: drift toward the sub
    ('01.jpg', (0, 0.56), (0.05, 0.55), (1.12, 1.00, 0.55, 0.50), 0.0, 'gloom'),   # outro: stormy sea, pull back, darken
]
MOVES = [(c[3][0], c[3][1], c[3][2], c[3][3], c[4]) for c in SHOTS_CFG]
XF = 0.45  # crossfade length
N = len(SHOTS_CFG)

def ease(t):
    s = t * t * (3 - 2 * t)
    return 0.5 * t + 0.5 * s

def load(i):
    fn, (c0, c1), (b0, b1) = SHOTS_CFG[i][:3]
    full = cv2.imread('img/' + fn, cv2.IMREAD_COLOR)
    im = full[int(full.shape[0] * c0):int(full.shape[0] * c1)]
    fw = W; fh = int(round(im.shape[0] * W / im.shape[1]))
    # foreground at 1.25x for clean zooming
    fg = cv2.resize(im, (int(fw * 1.25), int(fh * 1.25)), interpolation=cv2.INTER_AREA if im.shape[1] > fw * 1.25 else cv2.INTER_CUBIC)
    # background: cover the frame, heavy blur, darkened
    pic = full[int(full.shape[0] * b0):int(full.shape[0] * b1)]   # picture only, no caption text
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
    ft = int(fg.shape[0] * 0.04); fb = int(fg.shape[0] * 0.012)   # soft top, barely-there bottom (captions sit low)
    m[:ft] *= np.linspace(0, 1, ft, dtype=np.float32)[:, None]
    m[-fb:] *= np.linspace(1, 0, fb, dtype=np.float32)[:, None]
    return fg, bg, m, fh

SHOTS = [load(i) for i in range(N)]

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
    eff0 = SHOTS_CFG[k][5]
    if eff0 == 'sway':        # rolling swell
        ox += 7 * np.sin(t_local * 0.95); oy += 9 * np.sin(t_local * 0.7 + 0.5)
    elif eff0 == 'sway_slow':  # underwater drift
        ox += 6 * np.sin(t_local * 0.45); oy += 5 * np.sin(t_local * 0.33 + 1.1)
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
    f = f.astype(np.float32)
    eff = SHOTS_CFG[k][5]
    if eff == 'fire':     # warm flicker, as if lit by the flames
        g = 1 + 0.035 * np.sin(t_local * 17.0) + 0.025 * np.sin(t_local * 41.0 + 1.3) + 0.02 * np.sin(t_local * 7.3)
        f = f * np.float32([g * 0.98, g, g * 1.03])
    elif eff == 'gloom':  # slowly darkens and drains colour
        gray = f.mean(axis=2, keepdims=True)
        f = (f * (1 - 0.35 * p) + gray * 0.35 * p) * (1 - 0.12 * p)
    return f * a + b * (1 - a)

def frame(t):
    k = max(i for i in range(N) if CUTS[i] <= t) if t < DUR else N - 1
    s0, s1 = CUTS[k], CUTS[k + 1]
    # each shot is rendered over [s0 - XF/2, s1 + XF/2] so crossfades have material on both sides
    a0 = s0 - XF / 2 if k else 0
    out = shot_frame(k, t - a0, (s1 + XF / 2) - a0)
    if k + 1 < N and t > s1 - XF / 2:          # fade into next shot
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
