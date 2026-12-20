import numpy as np, sys
from faster_whisper import WhisperModel
a=np.fromfile('temp/vo_16k.f32',dtype=np.float32); sr=16000
m=WhisperModel("small",device="cpu",compute_type="int8")
def test(pre,c0,c1,post):
    x=np.concatenate([a[int(pre*sr):int(c0*sr)],a[int(c1*sr):int(post*sr)]])
    segs,_=m.transcribe(x,word_timestamps=True,beam_size=5)
    print(f"cut {c0}-{c1}:", ' '.join(w.word for s in segs for w in s.words))
for c0,c1 in [(640.45,640.93),(640.45,640.72),(640.45,640.88)]: test(637.5,c0,c1,644)
for c0,c1 in [(1255.90,1256.34),(1255.90,1256.15),(1255.90,1256.40)]: test(1252.5,c0,c1,1259)
test(14.0,14.5,15.30,18.5)
