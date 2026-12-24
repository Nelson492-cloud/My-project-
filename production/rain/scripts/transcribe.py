import json, sys, time
from faster_whisper import WhisperModel
audio, out = sys.argv[1], sys.argv[2]
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
t=time.time()
import numpy as np; audio=np.fromfile(audio,dtype=np.float32)
segs, info = m.transcribe(audio, word_timestamps=True, vad_filter=False, beam_size=5)
res=[]
for s in segs:
    res.append({"start":s.start,"end":s.end,"text":s.text.strip(),
                "words":[[w.start,w.end,w.word] for w in s.words]})
    print(f"{s.start:7.1f} {s.text.strip()}", flush=True)
json.dump({"language":info.language,"duration":info.duration,"segments":res}, open(out,"w"), indent=1)
print("DONE", time.time()-t, flush=True)
