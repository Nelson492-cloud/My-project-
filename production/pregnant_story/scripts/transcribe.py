import numpy as np, json, sys
from faster_whisper import WhisperModel
a=np.fromfile(sys.argv[1],dtype=np.float32); t0=float(sys.argv[3]); t1=float(sys.argv[4])
seg=a[int(t0*16000):int(t1*16000)]
m=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4)
segs,_=m.transcribe(seg,word_timestamps=True,language='en')
with open(sys.argv[2],'w') as f:
    for s in segs:
        f.write(json.dumps({'start':s.start+t0,'end':s.end+t0,'text':s.text,'words':[[w.start+t0,w.end+t0,w.word] for w in s.words]})+'\n'); f.flush()
    f.write('{"done":true}\n')
