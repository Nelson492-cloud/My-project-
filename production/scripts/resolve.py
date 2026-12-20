import json, re, sys
sys.path.insert(0,'scripts'); from cues import CUES, EXTRA
t=json.load(open('analysis/transcript.json')); ae=json.load(open('analysis/audio_edit.json'))
norm=lambda s: re.sub(r"[^a-z0-9'\- ]","",s.lower().replace('’',"'")).replace('-',' ')
words=[(w[0],norm(w[2]).strip()) for s in t['segments'] for w in s['words']]
words=[(a,b) for a,b in words if b]
toks=[]  # split multi-token words
for a,b in words:
    for x in b.split(): toks.append((a,x))
def find(phrase,after):
    p=norm(phrase).split()
    for i in range(len(toks)-len(p)+1):
        if toks[i][0]>=after and all(toks[i+k][1]==p[k] for k in range(len(p))): return toks[i][0]
    return None
def newt(old):  # map original time -> cleaned narration time
    off=0; kept=ae['kept']; acc=0
    for a,b in kept:
        if old<a: old=a
        if old>=a and (b is None or old<b): return ae['lead']+acc+(old-a)
        acc+= (b-a) if b else 0
    raise ValueError(old)
res=[];prev=0;ok=True
for anc,img,mood in CUES:
    tt=find(anc,prev)
    if tt is None: print("NOT FOUND:",anc); ok=False; continue
    res.append({"t_old":tt,"t":round(newt(tt),3),"img":img,"mood":mood,"anchor":anc}); prev=tt
for anc,img,mood,after in EXTRA:
    tt=find(anc,after)
    if tt is None: print("NOT FOUND:",anc); ok=False; continue
    res.append({"t_old":tt,"t":round(newt(tt),3),"img":img,"mood":mood,"anchor":anc})
res.sort(key=lambda r:r['t'])
END=1924.196
res[0]['t']=0.0
for i,r in enumerate(res): r['dur']=round((res[i+1]['t'] if i+1<len(res) else END)-r['t'],2)
# auto-split long holds at the sentence start nearest the midpoint -> alternate angle
segst=[newt(sg['start']) for sg in t['segments'] if not (14<sg['start']<15.3)]
out=[]
for r in res:
    out.append(r)
    if r['dur']>17 and not r['img'].endswith('x'):
        mid=r['t']+r['dur']/2
        c=[x for x in segst if r['t']+6<=x<=r['t']+r['dur']-6]
        if c:
            x=min(c,key=lambda v:abs(v-mid)); d0=round(x-r['t'],2)
            out.append({"t_old":None,"t":round(x,3),"img":r['img']+'x',"mood":r['mood'],"anchor":"(auto angle)","dur":round(r['dur']-d0,2)}); r['dur']=d0
res=out
ids=[r['img'][:4] for r in res]; full=[r['img'] for r in res]; man=json.load(open('analysis/manifest.json'))
from collections import Counter
print("cues:",len(res),"dups:",[k for k,v in Counter(full).items() if v>1])
print("unused:",[ (m['id'],m['desc']) for m in man if m['id'] not in ids and m['id']!='I096'])
for r in res:
    if r['dur']>17 or r['dur']<2.2: print(f"LONG {r['dur']:5.1f}s @{r['t_old']:7.1f} {r['img']} {r['anchor']}")
json.dump(res,open('analysis/timeline.json','w'),indent=1)
