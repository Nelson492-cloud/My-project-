import numpy as np, sys
from faster_whisper import WhisperModel
a=np.fromfile('temp/vo_16k.f32',dtype=np.float32); sr=16000
m=WhisperModel("small",device="cpu",compute_type="int8")
def test(pre,c0,c1,post):
    x=np.concatenate([a[int(pre*sr):int(c0*sr)],a[int(c1*sr):int(post*sr)]])
    segs,_=m.transcribe(x,word_timestamps=True,beam_size=5)
    print(f"cut {c0}-{c1}:", ' '.join(w.word for s in segs for w in s.words))
for c0,c1 in [(751.0,751.58),(751.0,751.64),(751.0,751.70)]: test(748,c0,c1,755)
for c0,c1 in [(1289.6,1290.20),(1289.6,1290.26),(1289.6,1290.32)]: test(1286.5,c0,c1,1293.5)
test(19.5,21.5,22.60,26)

