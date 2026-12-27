"""Turn narration cues into the video timeline (adds alternate angles on long holds)."""
import json, sys
sys.path.insert(0, 'scripts'); from cues import CUES
LEAD, TAIL, PRE = 0.6, 3.5, 0.15
VOICE = 2733.216
log = [float(l.split()[0]) for l in open('temp/transcript.log') if l.strip()]
segs = sorted(set([t for t in log if t < 1617] + [x['start'] for x in json.load(open('temp/tB1.json')) if x['start'] >= 1617]
       + [json.loads(l)['start'] for l in open('temp/tB2.jsonl') if '"start"' in l]))
END = LEAD + VOICE + TAIL
res = [{'t': 0.0 if i == 0 else round(LEAD + c[0] - PRE, 3), 'img': c[1], 'mood': c[2]} for i, c in enumerate(CUES)]
for i, r in enumerate(res):
    r['dur'] = round((res[i + 1]['t'] if i + 1 < len(res) else END) - r['t'], 3)
out = []
for r in res:
    out.append(r)
    if r['dur'] > 16:
        mid = r['t'] + r['dur'] / 2
        c = [LEAD + s - PRE for s in segs if r['t'] + 6 <= LEAD + s - PRE <= r['t'] + r['dur'] - 6]
        if c:
            x = min(c, key=lambda v: abs(v - mid)); d0 = round(x - r['t'], 3)
            out.append({'t': round(x, 3), 'img': r['img'][:4] + 'x', 'mood': r['mood'], 'dur': round(r['dur'] - d0, 3)}); r['dur'] = d0
d = [r['dur'] for r in out]
print('shots', len(out), 'avg %.1f min %.1f max %.1f' % (sum(d) / len(d), min(d), max(d)), 'end', END)
for r in out:
    if r['dur'] > 16 or r['dur'] < 1.6: print('HOLD', r)
json.dump(out, open('analysis/timeline.json', 'w'), indent=0)
