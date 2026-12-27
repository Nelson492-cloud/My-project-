"""Clean and loudness-normalise the narration (two-pass). The original MP3 is only read."""
import subprocess, json, re, sys
SRC = sys.argv[1]; OUT = 'temp/narration_clean.wav'
chain = ("aresample=48000,highpass=f=70,equalizer=f=3000:t=q:w=1.2:g=1.5,"
         "acompressor=threshold=-20dB:ratio=2.5:attack=15:release=200,adelay=600:all=1,apad=pad_dur=3.5")
ln = "loudnorm=I=-14:TP=-1.5:LRA=11"
r = subprocess.run(['ffmpeg', '-hide_banner', '-y', '-i', SRC, '-af', chain + "," + ln + ":print_format=json", '-f', 'null', '-'], capture_output=True, text=True)
j = json.loads(re.findall(r'\{[^{}]*\}', r.stderr)[-1]); print('pass1', j['input_i'], j['input_tp'])
f2 = chain + f",{ln}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-af', f2, '-ac', '2', '-c:a', 'pcm_s16le', OUT], check=True)
