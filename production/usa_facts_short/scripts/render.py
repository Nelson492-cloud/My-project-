"""~55 s vertical (1080x1920) '10 facts about America' Short, cut to the narration.
Each card: picture area with a slow Ken Burns move, the caption band slides in below it,
and (when available) a real photo from Wikimedia Commons pops in as a circular inset.
Usage: python3 scripts/render.py OUT.mp4 [START_S END_S]
"""
import sys, os, json, subprocess
import numpy as np, cv2

W, H, FPS = 1080, 1920, 30
LEAD = 0.6
# fact starts in narration time (from word timings), shifted by LEAD
VSTARTS = [0, 4.05, 9.0, 13.25, 17.6, 23.05, 26.8, 31.45, 36.52, 40.52, 45.62, 50.58]
CUTS = [0] + [v + LEAD for v in VSTARTS[1:]]
DUR = 53.2 + LEAD + 1.4
CUTS.append(DUR)
N = 12
PIC_H = 1330          # rows of the frame used by the picture
CAP_Y = 1330          # top of the caption band
XF = 0.3
TEXT = {int(k): v for k, v in json.load(open('temp/textrows.json')).items()}
# per card: (zoom0, zoom1, focus_x, focus_y, inset_key, inset_cx, inset_cy, inset_focus_x, inset_focus_y)
CFG = [
    (1.00, 1.10, 0.50, 0.42, 'intro',      0, 0, .5, .5),
    (1.00, 1.08, 0.55, 0.45, 'virginia',   250, 300, .5, .55),
    (1.08, 1.00, 0.40, 0.35, 'rushmore',   830, 1010, .5, .45),
    (1.00, 1.08, 0.50, 0.30, 'mcd',        250, 330, .5, .5),
    (1.00, 1.10, 0.48, 0.50, 'bill',       540, 260, .5, .5),
    (1.00, 1.08, 0.30, 0.45, 'dog',        820, 300, .5, .5),
    (1.06, 1.00, 0.50, 0.55, 'yankees',    250, 280, .5, .5),
    (1.00, 1.10, 0.35, 0.55, 'traffic',    820, 290, .5, .55),
    (1.00, 1.07, 0.55, 0.45, 'texas',      820, 290, .5, .5),
    (1.10, 1.00, 0.50, 0.55, 'yellowstone', 820, 300, .5, .5),
    (1.00, 1.08, 0.50, 0.60, 'alaska',     250, 300, .5, .5),
    (1.00, 1.05, 0.85, 0.35, None,         0, 0, .5, .5),
]
R_IN = 205  # inset radius

def ease(t):
    return t * t * (3 - 2 * t)

def load(i):
    im = cv2.imread(f'img/{i + 1:02d}.jpg')
    t0, t1 = TEXT[i + 1]
    pic = im[:max(t0 - 60, 900)]
    # picture stored at cover size * 1.15 for zoom headroom
    s = max(W / pic.shape[1], PIC_H / pic.shape[0]) * 1.15
    picS = cv2.resize(pic, (int(pic.shape[1] * s), int(pic.shape[0] * s)), interpolation=cv2.INTER_AREA)
    cap = im[t0 - 30:t1 + 30]
    cs = (W - 30) / cap.shape[1]
    capS = cv2.resize(cap, (W - 30, int(cap.shape[0] * cs)), interpolation=cv2.INTER_AREA).astype(np.float32)
    ins = None
    key = CFG[i][4]
    if key and os.path.exists(f'net/{key}.jpg'):
        ni = cv2.imread(f'net/{key}.jpg')
        d = 2 * R_IN
        sc = max(d / ni.shape[1], d / ni.shape[0]) * 1.2
        ins = cv2.resize(ni, (int(ni.shape[1] * sc) + 1, int(ni.shape[0] * sc) + 1), interpolation=cv2.INTER_AREA)
    return picS, s / 1.15, capS, ins

D = [load(i) for i in range(N)]
yy = np.arange(H, dtype=np.float32)[:, None, None]
PIC_FADE = np.clip((PIC_H - yy) / 260, 0, 1)            # picture melts into black above the caption
TOP_FADE = 0.75 + 0.25 * np.clip(yy / 220, 0, 1)         # slight darkening at the very top

def circle_mask(r, feather=1.5):
    y, x = np.mgrid[-r:r, -r:r].astype(np.float32)
    d = np.sqrt(x * x + y * y)
    return np.clip((r - d) / feather, 0, 1)

def card(k, tl, dur):
    picS, base, capS, ins = D[k]
    z0, z1, fx, fy, key, icx, icy, ifx, ify = CFG[k]
    p = ease(min(max(tl / dur, 0), 1))
    z = (z0 * (z1 / z0) ** p) / 1.15
    pw, ph = picS.shape[1] * z, picS.shape[0] * z
    ox = W / 2 - fx * pw + (fx - 0.5) * (pw - W) * 0.0
    ox = -(pw - W) * fx
    oy = -(ph - PIC_H) * fy
    A = np.float32([[z, 0, ox], [0, z, oy]])
    f = cv2.warpAffine(picS, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).astype(np.float32)
    f *= PIC_FADE * TOP_FADE
    # caption: fade + slide up over 0.35 s
    a = min(max((tl - 0.05) / 0.35, 0), 1) if k else 1.0
    if k == 0:
        a = min(max((tl - 0.3) / 0.5, 0), 1)
    dy = int(30 * (1 - ease(a)))
    y0 = CAP_Y + dy; x0 = 15
    hcap = min(capS.shape[0], H - y0)
    f[y0:y0 + hcap, x0:x0 + capS.shape[1]] = f[y0:y0 + hcap, x0:x0 + capS.shape[1]] * (1 - a) + capS[:hcap] * a
    # inset: pops in 1.0 s into the card, gentle drift inside the circle
    if ins is not None:
        t_in = tl - 1.0
        if t_in > 0:
            q = min(t_in / 0.35, 1)
            sc = 1 + 0.12 * np.sin(np.pi * q) if q < 1 else 1.0   # small overshoot
            sc *= ease(q) if q < 1 else 1
            r = max(int(R_IN * sc), 2)
            # content: slow push-in
            pz = 1 + 0.08 * min(t_in / max(dur - 1.0, 0.1), 1)
            src = ins
            cw = int(2 * R_IN / pz / 1.0)
            cx = int(ifx * (src.shape[1] - cw)); cy = int(ify * (src.shape[0] - cw))
            cx = min(max(cx, 0), src.shape[1] - cw); cy = min(max(cy, 0), src.shape[0] - cw)
            crop = cv2.resize(src[cy:cy + cw, cx:cx + cw], (2 * r, 2 * r), interpolation=cv2.INTER_AREA).astype(np.float32)
            rb = r + max(int(9 * sc), 1)
            # shadow, white ring, photo
            sh = circle_mask(rb + 14, 18)[..., None] * 0.55
            ring = circle_mask(rb)[..., None]
            ph_m = circle_mask(r)[..., None]
            def paste(img, mask, cx_, cy_, val):
                hh = mask.shape[0] // 2
                ya, yb = cy_ - hh, cy_ + hh; xa, xb = cx_ - hh, cx_ + hh
                sy0, sx0 = max(0, -ya), max(0, -xa)
                ya, xa = max(ya, 0), max(xa, 0); yb, xb = min(yb, H), min(xb, W)
                m = mask[sy0:sy0 + yb - ya, sx0:sx0 + xb - xa]
                v = val if np.isscalar(val) else val[sy0:sy0 + yb - ya, sx0:sx0 + xb - xa]
                img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - m) + v * m
            drift = 6 * np.sin(tl * 0.9)
            ccx, ccy = icx, int(icy + drift)
            paste(f, sh, ccx + 6, ccy + 10, 0.0)
            paste(f, ring, ccx, ccy, 255.0)
            paste(f, ph_m, ccx, ccy, crop)
    return f

def frame(t):
    k = max(i for i in range(N) if CUTS[i] <= t) if t < DUR else N - 1
    s0, s1 = CUTS[k], CUTS[k + 1]
    a0 = s0 - XF / 2 if k else 0
    out = card(k, t - a0, (s1 + XF / 2) - a0)
    if k + 1 < N and t > s1 - XF / 2:
        nk = k + 1; n0 = CUTS[nk] - XF / 2
        w = ease((t - (s1 - XF / 2)) / XF)
        out = out * (1 - w) + card(nk, t - n0, (CUTS[nk + 1] + XF / 2) - n0) * w
    elif k > 0 and t < s0 + XF / 2:
        pk = k - 1; p0 = CUTS[pk] - XF / 2 if pk else 0
        w = ease((t - (s0 - XF / 2)) / XF)
        out = card(pk, t - p0, (s0 + XF / 2) - p0) * (1 - w) + out * w
    if t < 0.3: out *= t / 0.3
    if t > DUR - 1.0: out *= max(0, (DUR - t) / 1.0)
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    out = sys.argv[1]
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
    if out.endswith('.jpg'):
        cv2.imwrite(out, frame(t0)); sys.exit()
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p',
                            '-g', '60', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for n in range(int(round(t0 * FPS)), int(round(t1 * FPS))):
        enc.stdin.write(frame(n / FPS).tobytes())
    enc.stdin.close(); enc.wait()
