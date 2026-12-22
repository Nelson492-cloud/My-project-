import json, re, sys
from collections import Counter
sys.path.insert(0,'scripts'); from cues import CUES
t=json.load(open('analysis/transcript.json')); ae=json.load(open('analysis/audio_edit.json'))
norm=lambda s: re.sub(r"[^a-z0-9' ]","",s.lower().replace('’',"'").replace('-',' '))
toks=[(w[0],x) for s in t['segments'] for w in s['words'] for x in norm(w[2]).split()]
def find(phrase,hint):
    p=norm(phrase).split()
    for i in range(len(toks)-len(p)+1):
        if toks[i][0]>=hint-8 and all(toks[i+k][1]==p[k] for k in range(len(p))): return toks[i][0]
def newt(old):
    acc=0
    for a,b in ae['kept']:
        if old<a: old=a
        if old>=a and (b is None or old<b): return ae['lead']+acc+(old-a)
        acc+=(b-a) if b else 0
res=[]; bad=False
for hint,anc,img,mood in CUES:
    tt=find(anc,hint)
    if tt is None or tt>hint+15: print("NOT FOUND/FAR:",hint,anc,tt); bad=True; continue
    res.append({"t_old":tt,"t":round(newt(tt),3),"img":img,"mood":mood,"anchor":anc})
res.sort(key=lambda r:r['t'])
for a,b in zip(res,res[1:]):
    if b['t']-a['t']<0.3: print("COLLISION",a['anchor'],'|',b['anchor'])
END=round(json.load(open('analysis/audio_dur.json'))['dur'],3)
res[0]['t']=0.0
for i,r in enumerate(res): r['dur']=round((res[i+1]['t'] if i+1<len(res) else END)-r['t'],2)
segst=[newt(sg['start']) for sg in t['segments'] if sg['start']>=22.6]
out=[]
for r in res:
    out.append(r)
    if r['dur']>17:
        mid=r['t']+r['dur']/2; c=[x for x in segst if r['t']+6<=x<=r['t']+r['dur']-6]
        if c:
            x=min(c,key=lambda v:abs(v-mid)); d0=round(x-r['t'],2)
            out.append({"t_old":None,"t":round(x,3),"img":r['img']+'x' if len(r['img'])==4 else r['img'][:4]+'x',"mood":r['mood'],"anchor":"(auto angle)","dur":round(r['dur']-d0,2)}); r['dur']=d0
res=out
man=json.load(open('analysis/manifest.json'))
print("shots:",len(res),"dup cue images:",[k for k,v in Counter(r['img'] for r in res if not r['img'].endswith('x')).items() if v>1])
used={r['img'][:4] for r in res}
print("unused:",[(m['id'],m['desc']) for m in man if m['id'] not in used and m['id']!='S176'])
print("base images whose first use is an alt:",[r['img'] for r in res if len(r['img'])>4 and not any(x['img']==r['img'][:4] and x['t']<=r['t'] for x in res)])
for r in res:
    if r['dur']>17 or r['dur']<1.8: print(f"HOLD {r['dur']:5.1f}s @{r['t']:7.1f} {r['img']} {r['anchor']}")
d=[r['dur'] for r in res]; print("avg %.1f max %.1f"%(sum(d)/len(d),max(d)))
json.dump(res,open('analysis/timeline.json','w'),indent=1)
