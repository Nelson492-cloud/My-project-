"""Cut leaked prompt text + stray 'Writing' words, clean and loudness-normalise narration.
Original file is only read, never modified."""
import subprocess, json, re, sys
SRC=sys.argv[1]; OUT='temp/narration_clean.wav'
LEAD=0.6; TAIL=4.0
CUTS=[(15.30,640.45),(640.88,1255.90),(1256.34,None)]   # kept ranges (original seconds)
parts=[];labels=[]
split=f"[0:a]aresample=48000,asplit={len(CUTS)}"+''.join(f"[k{i}]" for i in range(len(CUTS)))
for i,(a,b) in enumerate(CUTS):
    tr=f"atrim={a}:{b}" if b else f"atrim=start={a}"
    fo=f",afade=t=out:st={b-a-0.012:.3f}:d=0.012" if b else ""
    parts.append(f"[k{i}]{tr},asetpts=N/SR/TB,afade=t=in:d={0.04 if i==0 else 0.012}{fo}[s{i}]")
chain=(";".join([split]+parts)+";"+''.join(f"[s{i}]" for i in range(len(CUTS)))+
  f"concat=n={len(CUTS)}:v=0:a=1,highpass=f=70,equalizer=f=3000:t=q:w=1.2:g=1.5,"
  f"acompressor=threshold=-20dB:ratio=2.5:attack=15:release=200,adelay={int(LEAD*1000)}:all=1,apad=pad_dur={TAIL}")
ln="loudnorm=I=-14:TP=-1.5:LRA=11"
r=subprocess.run(['ffmpeg','-hide_banner','-y','-i',SRC,'-filter_complex',chain+","+ln+":print_format=json",'-f','null','-'],capture_output=True,text=True)
j=json.loads(re.findall(r'\{[^{}]*\}',r.stderr)[-1]); print('pass1',j['input_i'],j['input_tp'])
f2=chain+f",{ln}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000"
subprocess.run(['ffmpeg','-v','error','-y','-i',SRC,'-filter_complex',f2,'-ac','2','-c:a','pcm_s16le',OUT],check=True)
json.dump({"lead":LEAD,"tail":TAIL,"kept":CUTS},open('analysis/audio_edit.json','w'))
