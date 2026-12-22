"""YouTube thumbnail (1280x720) composed from the story's own images. Originals are only read."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps

W, H = 1280, 720
MAN = {m['id']: m for m in json.load(open('analysis/manifest.json'))}
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
OUT = sys.argv[1] if len(sys.argv) > 1 else 'thumbnail/thumbnail.jpg'

def load(i):
    return Image.open(MAN[i]['path']).convert('RGB')

def crop_fill(im, box, size):
    """box = (cx, cy, width) in source fractions; crop to size's aspect around (cx,cy) and resize."""
    cx, cy, bw = box
    w, h = im.size
    tw = bw * w; th = tw * size[1] / size[0]
    if th > h:   # never crop outside the picture
        th = h; tw = th * size[0] / size[1]
    x0 = min(max(cx * w - tw / 2, 0), w - tw); y0 = min(max(cy * h - th / 2, 0), h - th)
    return im.crop((int(x0), int(y0), int(x0 + tw), int(y0 + th))).resize(size, Image.LANCZOS)

def punch(im, sat=1.25, con=1.12, bri=1.04):
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(con)
    return ImageEnhance.Brightness(im).enhance(bri)

canvas = Image.new('RGB', (W, H), 'black')

# Right: Ivana on stage, pointing (full height)
iv = punch(crop_fill(load('S120'), (0.50, 0.42, 0.50), (820, H)), sat=1.15, con=1.15, bri=1.12)
canvas.paste(iv, (W - 820, 0))

# Left: So-yeon shocked, with a slanted edge
sy = punch(crop_fill(load('S126'), (0.60, 0.42, 0.40), (640, H)), sat=1.2, con=1.15, bri=1.05)
mask = Image.new('L', (640, H), 0)
ImageDraw.Draw(mask).polygon([(0, 0), (600, 0), (500, H), (0, H)], fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(2))
canvas.paste(sy, (0, 0), mask)
# glowing divider along the slant
glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.line([(600, 0), (500, H)], fill=(255, 214, 0, 255), width=10)
glow = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)), glow)
canvas = Image.alpha_composite(canvas.convert('RGBA'), glow)

# Inset: Min-jae panicking, circle with yellow ring, upper middle-right of So-yeon panel
mj = punch(crop_fill(load('S052'), (0.52, 0.36, 0.30), (210, 210)), sat=1.15, con=1.15)
cm = Image.new('L', (210, 210), 0); ImageDraw.Draw(cm).ellipse((0, 0, 209, 209), fill=255)
ring = Image.new('RGBA', (230, 230), (0, 0, 0, 0))
ImageDraw.Draw(ring).ellipse((0, 0, 229, 229), fill=(255, 214, 0, 255))
rx, ry = 34, 34
canvas.alpha_composite(ring, (rx - 10, ry - 10))
canvas.paste(mj, (rx, ry), cm)

# bottom gradient for text legibility
grad = np.zeros((H, W, 4), np.uint8)
ys = np.linspace(0, 1, H)[:, None]
G0 = 0.52 if len(sys.argv) < 3 or '|' not in sys.argv[2] else 0.40
grad[..., 3] = (np.clip((ys - G0) / (1 - G0), 0, 1) ** 1.3 * 235).astype(np.uint8)
canvas = Image.alpha_composite(canvas, Image.fromarray(grad, 'RGBA'))

d = ImageDraw.Draw(canvas)
def text(xy, s, size, fill, stroke=8, anchor='la'):
    f = ImageFont.truetype(FONT, size)
    x, y = xy
    d.text((x + 6, y + 7), s, font=f, fill=(0, 0, 0, 200), stroke_width=stroke, stroke_fill=(0, 0, 0, 200), anchor=anchor)
    d.text((x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill='black', anchor=anchor)

# title lines: auto-fit to the available width
TITLE = (sys.argv[2] if len(sys.argv) > 2 else "SHE OWNS IT ALL").split("|")
HOOK = sys.argv[3] if len(sys.argv) > 3 else "HIS MISTRESS HAD NO IDEA..."
def fit(s, maxw, start):
    size = start
    while size > 40:
        f = ImageFont.truetype(FONT, size)
        if d.textbbox((0, 0), s, font=f, stroke_width=10)[2] <= maxw: return size
        size -= 2
    return size
sizes = [fit(t, W - 72, 118) for t in TITLE]
size = min(sizes)
line_h = int(size * 1.02)
y_title = H - 40 - line_h * len(TITLE)
fh = ImageFont.truetype(FONT, 46)
hy = y_title - 66
bx0, by0, bx1, by1 = d.textbbox((40, hy), HOOK, font=fh)
d.rectangle((bx0 - 16, by0 - 12, bx1 + 16, by1 + 12), fill=(214, 18, 32))
d.text((40, hy), HOOK, font=fh, fill='white')
for k, t in enumerate(TITLE):
    text((36, y_title + k * line_h), t, size, (255, 214, 0), stroke=10)

canvas = canvas.convert('RGB')
canvas.save(OUT, quality=92, optimize=True)
print(OUT, canvas.size)
