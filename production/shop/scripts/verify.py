"""Verify the final export: format, full decode, black frames, silence, image coverage, audio identity."""
import json, subprocess, sys, re, collections
import numpy as np, cv2
F = sys.argv[1]
rep = {}
def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

# 1. format
p = json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', F]).stdout)
v = [s for s in p['streams'] if s['codec_type'] == 'video'][0]
a = [s for s in p['streams'] if s['codec_type'] == 'audio'][0]
rep['video'] = f"{v['codec_name']} ({v.get('profile')}), {v['width']}x{v['height']}, {v['r_frame_rate']} fps, {v['pix_fmt']}, DAR {v.get('display_aspect_ratio')}"
rep['audio'] = f"{a['codec_name']} {a['sample_rate']} Hz, {a['channels']} ch, {int(a.get('bit_rate', 0)) // 1000} kbps"
dur = float(p['format']['duration'])
rep['duration'] = f"{int(dur // 60)}:{dur % 60:05.2f} ({dur:.2f}s)"
rep['size_MB'] = round(int(p['format']['size']) / 1e6, 1)
rep['bitrate_Mbps'] = round(int(p['format']['bit_rate']) / 1e6, 2)
with open(F, 'rb') as fh:
    head = fh.read(4096)
rep['faststart(moov at front)'] = head.find(b'moov') != -1 and (head.find(b'mdat') == -1 or head.find(b'moov') < head.find(b'mdat'))

# 2-4. full decode + black + silence in one pass
r = run(['ffmpeg', '-v', 'error', '-i', F, '-vf', 'blackdetect=d=0.3:pix_th=0.08', '-af', 'silencedetect=n=-45dB:d=2',
         '-f', 'null', '-', '-loglevel', 'info'])
errs = [l for l in r.stderr.splitlines() if 'error' in l.lower() and 'black' not in l.lower()]
rep['decode_errors'] = len(errs)
rep['black_segments'] = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', r.stderr)
rep['silences_over_2s'] = list(zip(re.findall(r'silence_start: ([\d.]+)', r.stderr), re.findall(r'silence_end: ([\d.]+)', r.stderr)))
fr = re.findall(r'frame=\s*(\d+)', r.stderr)
rep['frames_decoded'] = int(fr[-1]) if fr else None

# 5. image coverage: identify the picture on screen at the middle of each image's first main shot
tl = json.load(open('analysis/timeline.json'))
man = json.load(open('analysis/manifest.json'))
orb = cv2.ORB_create(1500)
bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
def desc(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = cv2.resize(g, (960, int(960 * g.shape[0] / g.shape[1])))
    return orb.detectAndCompute(g, None)[1]
src = {m['id']: desc(cv2.imread(m['path'])) for m in man if m['id'] != 'S176'}
first = collections.OrderedDict()
for s in tl:
    if s['img'][:4] not in first:
        first[s['img'][:4]] = s
cap = cv2.VideoCapture(F)
ok_n, wrong = 0, []
for iid, s in first.items():
    cap.set(cv2.CAP_PROP_POS_MSEC, (s['t'] + s['dur'] / 2) * 1000)
    ret, fr_ = cap.read()
    if not ret:
        wrong.append((iid, 'no frame')); continue
    d = desc(fr_)
    scores = {k: (len([m for m in bf.match(d, sd) if m.distance < 40]) if sd is not None and d is not None else 0) for k, sd in src.items()}
    best = max(scores, key=scores.get)
    if best == iid or (iid == 'S111' and best == 'S176'):
        ok_n += 1
    else:
        wrong.append((iid, best, scores[iid], scores[best]))
rep['images_expected'] = len(first)
rep['images_identified_on_screen'] = ok_n
rep['image_mismatches'] = wrong

# 6. audio identity vs cleaned narration (sync): cross-correlate 3 windows
def pcm_b(path, t0, d=20):
    o = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(d), '-i', path, '-ac', '1', '-ar', '8000', '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(o, dtype=np.float32)
lags = []
for t0 in (60, 960, 1800):
    x, y = pcm_b(F, t0), pcm_b('temp/narration_clean.wav', t0)
    n = min(len(x), len(y)); x, y = x[:n] - x[:n].mean(), y[:n] - y[:n].mean()
    c = np.fft.irfft(np.fft.rfft(x, 2 * n) * np.conj(np.fft.rfft(y, 2 * n)))
    lag = int(np.argmax(c)); lag = lag if lag < n else lag - 2 * n
    lags.append(round(lag / 8000 * 1000, 1))
rep['audio_offset_ms_at_1m_16m_30m'] = lags
print(json.dumps(rep, indent=1))
json.dump(rep, open('analysis/verification.json', 'w'), indent=1)
