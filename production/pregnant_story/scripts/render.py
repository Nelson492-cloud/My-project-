"""Render the storytelling video frames (Ken Burns / pans / crossfades) and pipe to x264.
Usage: render.py FRAME_START FRAME_END OUT.mp4 [threads]
Original images are only read."""
import json, sys, math, subprocess, functools
import numpy as np, cv2

W, H, FPS = 1920, 1080, 30
BASE_W, BASE_H = 2560, 1440            # working resolution of each prepared still
TL = json.load(open('analysis/timeline.json'))
FACES = json.load(open('analysis/faces.json'))
MAN = {m['id']: m for m in json.load(open('analysis/manifest.json'))}
BORDERS = json.load(open('analysis/borders.json'))
END_T = TL[-1]['t'] + TL[-1]['dur']
FADE_IN, FADE_OUT = 0.6, 3.0

def trans_dur(shot):
    m, d = shot['mood'], shot['dur']
    if m == 'f':
        return 0.3 if d < 2.5 else 1.0   # quick dissolves in montage, slow dissolve for section changes
    if m == 'a':
        return 0.35
    return 0.6

# boundary k = start of shot k; transition window [t_k - 0.4D, t_k + 0.6D]
D = [0.0] + [trans_dur(TL[k]) for k in range(1, len(TL))]

def rng(i):
    return np.random.default_rng(1000 + i)

def faces_of(img_id):
    f = [b for b in FACES[img_id]['faces'] if b[2] >= 0.045 and b[1] + b[3] / 2 < 0.55]   # ignore tiny/low background faces
    if not f:
        return []
    mw = max(b[2] for b in f)
    f = [b for b in f if b[2] >= 0.5 * mw]
    return sorted(f, key=lambda b: b[0] + b[2] / 2)   # left to right

def focus_point(img_id, which=None):
    f = faces_of(img_id)
    if not f:
        return (0.5, 0.42) if which is None else ((0.38, 0.36) if which % 2 == 0 else (0.62, 0.36))
    if which is None:   # weighted centre of the main faces
        ws = np.array([b[2] for b in f])
        cx = float(np.sum([(b[0] + b[2] / 2) * w for b, w in zip(f, ws)]) / ws.sum())
        cy = float(np.sum([(b[1] + b[3] * 0.45) * w for b, w in zip(f, ws)]) / ws.sum())
        return cx, cy + 0.06   # keep a little headroom: frame slightly below the eyes
    b = f[which % len(f)]
    return b[0] + b[2] / 2, b[1] + b[3] * 0.45 + 0.08

def ease(p):
    s = p * p * (3 - 2 * p)
    return 0.55 * p + 0.45 * s           # never fully stops: motion continues through dissolves

def plan(i):
    """Return (z0,cx0,cy0,z1,cx1,cy1) for shot i, view centre in normalised image coords."""
    s = TL[i]; img = s['img'][:4]; alt = s['img'][4:]; mood = s['mood']
    r = rng(i)
    dur = s['dur'] + 1.0
    if alt:   # alternate camera angle: tighter crop on a different subject
        k = {'b': 1, 'c': 2, 'd': 3, 'e': 4, 'f': 5, 'x': 1}.get(alt, 1) + (i % 2 if alt == 'x' else 0)
        cx, cy = focus_point(img, k)
        z_a, z_b = 1.26, 1.26 + min(0.10, 0.008 * dur)
        if mood == 'r' or i % 3 == 0:
            z_a, z_b = z_b, z_a
        dx = (0.025 if i % 2 else -0.025)
        return z_a, cx - dx, cy, z_b, cx + dx, cy
    cx, cy = focus_point(img)
    if mood in ('h', 'a'):
        dz = min(0.20, max(0.10, 0.014 * dur))
        return 1.0, 0.5, 0.5, 1.0 + dz, cx, cy
    if mood == 'e':
        dz = min(0.14, max(0.07, 0.008 * dur))
        return 1.03, 0.5 + (cx - 0.5) * 0.3, 0.5 + (cy - 0.5) * 0.3, 1.03 + dz, cx, cy
    if mood == 'r':
        dz = min(0.20, max(0.10, 0.012 * dur))
        return 1.0 + dz, cx, cy, 1.0, 0.5, 0.5
    if mood == 'f':
        return 1.14, cx, cy, 1.02, 0.5, 0.5
    # dialogue: lateral drift at a gentle zoom, alternating direction
    z = 1.12 + 0.02 * r.random()
    span = min(0.07, 0.006 * dur + 0.02)
    direction = 1 if (i // 1) % 2 == 0 else -1
    c = min(max(cx, 0.5 - 0.06), 0.5 + 0.06)
    return z, c - direction * span, cy, z + 0.02, c + direction * span, cy

@functools.lru_cache(maxsize=6)
def prepared(img_id):
    im = cv2.imread(MAN[img_id]['path'], cv2.IMREAD_COLOR)
    bd = BORDERS.get(img_id)
    if bd:   # trim thin black letterbox bars 
        t, bo = [v + 2 if 0 < v <= 44 else 0 for v in (bd['top'], bd['bottom'])]       # letterbox bars
        l, r = [v + 2 if 0 < v <= 24 else 0 for v in (bd['left'], bd['right'])]        # wider dark sides are picture
        im = im[t:im.shape[0] - bo, l:im.shape[1] - r]
    h, w = im.shape[:2]
    if w / h < 16 / 9:   # too tall after trimming: crop height instead
        th = int(round(w * 9 / 16)); y0 = (h - th) // 2; im = im[y0:y0 + th]; h = th
    tw = int(round(h * 16 / 9))
    if tw < w:      # centre-crop width to exact 16:9
        x0 = (w - tw) // 2
        im = im[:, x0:x0 + tw]
    im = cv2.resize(im, (BASE_W, BASE_H), interpolation=cv2.INTER_LANCZOS4)
    # very light sharpening to counter the upscale softness
    blur = cv2.GaussianBlur(im, (0, 0), 1.2)
    return cv2.addWeighted(im, 1.25, blur, -0.25, 0)

def view(img_id, z, cx, cy):
    """Render a 1920x1080 view: zoom z (>=1), centre (cx,cy) normalised; clamped inside the image."""
    src = prepared(img_id)
    vw, vh = BASE_W / z, BASE_H / z
    x0 = min(max(cx * BASE_W - vw / 2, 0), BASE_W - vw)
    y0 = min(max(cy * BASE_H - vh / 2, 0), BASE_H - vh)
    s = W / vw
    M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)

PLANS = [plan(i) for i in range(len(TL))]
def shot_frame(i, T):
    s = TL[i]
    vs = s['t'] - 0.4 * D[i]
    ve = s['t'] + s['dur'] + (0.6 * D[i + 1] if i + 1 < len(TL) else 0)
    p = ease(min(max((T - vs) / (ve - vs), 0.0), 1.0))
    z0, x0, y0, z1, x1, y1 = PLANS[i]
    z = z0 * (z1 / z0) ** p                      # geometric zoom interpolation = constant perceived speed
    return view(s['img'][:4], z, x0 + (x1 - x0) * p, y0 + (y1 - y0) * p)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
VIG = (1.0 - 0.18 * np.clip(r2 - 0.35, 0, None) / 1.65).astype(np.float32)[..., None]

starts = [s['t'] for s in TL]
def frame(n):
    T = n / FPS
    import bisect
    i = max(0, bisect.bisect_right(starts, T) - 1)
    out = shot_frame(i, T)
    if i > 0 and T < TL[i]['t'] + 0.6 * D[i]:
        a = (T - (TL[i]['t'] - 0.4 * D[i])) / D[i]
        out = cv2.addWeighted(shot_frame(i - 1, T), 1 - a, out, a, 0)
    elif i + 1 < len(TL) and T >= TL[i + 1]['t'] - 0.4 * D[i + 1]:
        a = (T - (TL[i + 1]['t'] - 0.4 * D[i + 1])) / D[i + 1]
        out = cv2.addWeighted(out, 1 - a, shot_frame(i + 1, T), a, 0)
    f = out.astype(np.float32) * VIG
    g = 1.0
    if T < FADE_IN:
        g = T / FADE_IN
    if T > END_T - FADE_OUT:
        g = max(0.0, (END_T - T) / FADE_OUT)
    if g < 1.0:
        f *= g * g * (3 - 2 * g)
    return np.clip(f, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    th = sys.argv[4] if len(sys.argv) > 4 else '0'
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
        '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
        '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-g', '60', '-bf', '2',
        '-threads', th, '-x264-params', 'aq-mode=3', out], stdin=subprocess.PIPE)
    for n in range(a, b):
        enc.stdin.write(frame(n).tobytes())
        if (n - a) % 1800 == 0:
            print(f'{out}: frame {n} ({n / FPS:.0f}s)', flush=True)
    enc.stdin.close(); enc.wait()
    sys.exit(enc.returncode)
