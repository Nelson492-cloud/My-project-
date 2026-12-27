"""~59 s vertical (1080x1920) 'how much is a human body worth' Short, cut to the narration.
Picture area gets a slow Ken Burns move; the sneaker name slides in at the cut and the
green price pops in exactly when the narrator says it. #1 gets a second, close-up angle.
Usage: python3 scripts/render.py OUT.mp4 [START_S END_S]   (or OUT.jpg T for a still)
"""
import sys, json, subprocess
import numpy as np, cv2

W, H, FPS = 1080, 1920, 30
LEAD = 0.4
DUR = 56.88 + LEAD + 1.3
# shots: (image, start in narration time, price time or None, zoom0, zoom1, fx, fy, continues_previous)
SHOTS = [
    (1, 0.00, None, 1.00, 1.12, 0.50, 0.45, False),
    (1, 3.00, None, 1.45, 1.65, 0.52, 0.48, True),
    (2, 6.10, None, 1.12, 1.00, 0.62, 0.55, False),
    (3, 10.15, None, 1.00, 1.12, 0.50, 0.40, False),
    (4, 12.65, None, 1.12, 1.00, 0.45, 0.50, False),
    (5, 16.35, None, 1.00, 1.12, 0.50, 0.45, False),
    (6, 18.90, None, 1.12, 1.00, 0.50, 0.50, False),
    (7, 21.05, None, 1.00, 1.15, 0.40, 0.65, False),
    (8, 25.05, None, 1.12, 1.00, 0.50, 0.45, False),
    (9, 28.35, None, 1.00, 1.12, 0.50, 0.50, False),
    (10, 30.35, None, 1.12, 1.00, 0.50, 0.55, False),
    (11, 32.35, None, 1.00, 1.15, 0.50, 0.45, False),
    (12, 34.75, None, 1.12, 1.00, 0.50, 0.35, False),
    (13, 37.45, None, 1.00, 1.12, 0.50, 0.55, False),
    (14, 40.40, None, 1.12, 1.00, 0.50, 0.60, False),
    (15, 42.90, None, 1.00, 1.12, 0.55, 0.45, False),
    (16, 46.15, None, 1.12, 1.00, 0.50, 0.60, False),
    (17, 48.90, None, 1.00, 1.12, 0.65, 0.40, False),
    (18, 52.00, None, 1.12, 1.00, 0.50, 0.50, False),
    (18, 54.25, None, 1.45, 1.65, 0.62, 0.30, True),
]
N = len(SHOTS)
CUTS = [0 if i == 0 else s[1] + LEAD for i, s in enumerate(SHOTS)] + [DUR]
PIC_H = 1180
CAP_Y = 1150
XF = 0.3
TEXT = {1: (775, 1181), 2: (823, 1200), 3: (758, 1156), 4: (774, 1156), 5: (772, 1111), 6: (814, 1155), 7: (693, 1160), 8: (815, 1162), 9: (733, 1145), 10: (730, 1156), 11: (809, 1174), 12: (787, 1159), 13: (721, 1126), 14: (790, 1188), 15: (836, 1187), 16: (821, 1130), 17: (751, 1168), 18: (734, 1155)}

def ease(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)

def feather(img, top=24, bot=24):
    a = np.ones(img.shape[:2], np.float32)
    a[:top] *= np.linspace(0, 1, top, dtype=np.float32)[:, None]
    a[-bot:] *= np.linspace(1, 0, bot, dtype=np.float32)[:, None]
    return a[..., None]

CACHE = {}
def load(i):
    if i in CACHE: return CACHE[i]
    im = cv2.imread(f'img/{i:02d}.jpg')
    if i not in TEXT:      # follow card: whole image fills the frame, text stays inside it
        s = max(W / im.shape[1], H / im.shape[0]) * 1.8
        picS = cv2.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv2.INTER_CUBIC)
        CACHE[i] = (picS, s, None, None); return CACHE[i]
    t0, t1 = TEXT[i]
    pic = im[:t0 - 20]
    s = max(W / pic.shape[1], PIC_H / pic.shape[0]) * 1.8   # headroom for the close-up angle
    picS = cv2.resize(pic, (int(pic.shape[1] * s), int(pic.shape[0] * s)), interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
    def textmask(c):
        c = c.astype(np.float32); mx = c.max(axis=2); mn = c.min(axis=2)
        white = np.clip((mn - 150) / 60, 0, 1)
        gold = np.clip((c[..., 2] - c[..., 0] - 50) / 40, 0, 1) * np.clip((c[..., 2] - 130) / 50, 0, 1)
        return np.maximum(white, gold)
    full = im[t0 - 10:t1 + 10]
    cols = np.where(textmask(full).max(axis=0) > 0.5)[0]
    xa, xb = max(cols.min() - 12, 0), min(cols.max() + 12, im.shape[1])
    cs = min(1.25, (W - 40) / (xb - xa))
    def band(a, b):
        c = im[a:b, xa:xb]
        m = textmask(c)
        c = cv2.resize(c, (int((xb - xa) * cs), int(c.shape[0] * cs)), interpolation=cv2.INTER_AREA).astype(np.float32)
        m = cv2.resize(m, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_AREA)[..., None]
        return c, m
    name = band(t0 - 10, t1 + 10); price = None
    CACHE[i] = (picS, s, name, price)
    return CACHE[i]

yy = np.arange(H, dtype=np.float32)[:, None, None]
PIC_FADE = np.clip((PIC_H - yy) / 240, 0, 1)

def over(f, img_a, x0, y0, alpha):
    img, a = img_a
    h = min(img.shape[0], H - y0); w = img.shape[1]
    if h <= 0 or alpha <= 0: return
    a = a[:h] * alpha
    f[y0:y0 + h, x0:x0 + w] = f[y0:y0 + h, x0:x0 + w] * (1 - a) + img[:h] * a

def shot(k, tl, dur):
    i, vstart, ptime, z0, z1, fx, fy, cont = SHOTS[k]
    picS, s, name, price = load(i)
    p = ease(tl / dur)
    z = (z0 * (z1 / z0) ** p) / 1.8
    pw, ph = picS.shape[1] * z, picS.shape[0] * z
    region = PIC_H if name is not None else H
    ox = -(pw - W) * fx; oy = -(ph - region) * fy
    A = np.float32([[z, 0, ox], [0, z, oy]])
    f = cv2.warpAffine(picS, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).astype(np.float32)
    if name is None:
        return f
    f *= PIC_FADE
    # absolute (video) time of this frame
    t_abs = CUTS[k] - (XF / 2 if k else 0) + tl
    # name: slide up + fade at the cut (already visible on a continued shot)
    a = 1.0 if cont else ease((tl - 0.1) / 0.35)
    if k == 0: a = ease((tl - 0.4) / 0.6)
    over(f, name, (W - name[0].shape[1]) // 2, CAP_Y + int(30 * (1 - a)), a)
    if price is not None:
        pt = ptime + LEAD
        q = (t_abs - pt) / 0.28
        if q > 0:
            qa = ease(q)
            sc = 1 + 0.25 * (1 - qa)            # pops from 125 % to 100 %
            img, m = price
            if sc != 1:
                img2 = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR)
                m2 = cv2.resize(m, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR)[..., None]
                xo = (W - img2.shape[1]) // 2
                cx0 = max(0, -xo); img2 = img2[:, cx0:cx0 + W]; m2 = m2[:, cx0:cx0 + W]; xo = max(xo, 0)
                img2 = img2[:, :W - xo]; m2 = m2[:, :W - xo]
                over(f, (img2, m2), xo, CAP_Y + name[0].shape[0] - (img2.shape[0] - img.shape[0]) // 2, qa)
            else:
                over(f, price, (W - price[0].shape[1]) // 2, CAP_Y + name[0].shape[0], 1.0)
    return f

def frame(t):
    k = max(i for i in range(N) if CUTS[i] <= t) if t < DUR else N - 1
    s0, s1 = CUTS[k], CUTS[k + 1]
    a0 = s0 - XF / 2 if k else 0
    out = shot(k, t - a0, (s1 + XF / 2) - a0)
    if k + 1 < N and t > s1 - XF / 2:
        nk = k + 1; n0 = CUTS[nk] - XF / 2
        w = ease((t - (s1 - XF / 2)) / XF)
        out = out * (1 - w) + shot(nk, t - n0, (CUTS[nk + 1] + XF / 2) - n0) * w
    elif k > 0 and t < s0 + XF / 2:
        pk = k - 1; p0 = CUTS[pk] - XF / 2 if pk else 0
        w = ease((t - (s0 - XF / 2)) / XF)
        out = shot(pk, t - p0, (s0 + XF / 2) - p0) * (1 - w) + out * w
    if t < 0.25: out *= t / 0.25
    if t > DUR - 0.8: out *= max(0, (DUR - t) / 0.8)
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
