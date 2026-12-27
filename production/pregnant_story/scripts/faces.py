import cv2, json, numpy as np
man=json.load(open('analysis/manifest.json'))
fc=cv2.CascadeClassifier('temp/haar/haarcascade_frontalface_default.xml')
pc=cv2.CascadeClassifier('temp/haar/haarcascade_profileface.xml')
out={}
for m in man:
    im=cv2.imread(m['path']); h,w=im.shape[:2]; g=cv2.equalizeHist(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY))
    mins=int(h*0.07)
    f=list(fc.detectMultiScale(g,1.1,6,minSize=(mins,mins)))
    f+=list(pc.detectMultiScale(g,1.1,7,minSize=(mins,mins)))
    f+=[(w-x-fw,y,fw,fh) for x,y,fw,fh in pc.detectMultiScale(cv2.flip(g,1),1.1,7,minSize=(mins,mins))]
    # merge overlaps, keep faces in upper 75% of frame
    boxes=[]
    for b in sorted(f,key=lambda b:-b[2]):
        x,y,bw,bh=map(int,b); cx,cy=x+bw/2,y+bh/2
        if cy>0.75*h: continue
        if any(abs(cx-(o[0]+o[2]/2))<o[2]*0.6 and abs(cy-(o[1]+o[3]/2))<o[3]*0.6 for o in boxes): continue
        boxes.append((x,y,bw,bh))
    out[m['id']]={"w":w,"h":h,"faces":[[x/w,y/h,bw/w,bh/h] for x,y,bw,bh in boxes[:4]]}
json.dump(out,open('analysis/faces.json','w'),indent=0)
print(sum(1 for v in out.values() if v['faces']),"of",len(out),"images with faces")
# check sheet
import math
th=[]
for m in man:
    im=cv2.resize(cv2.imread(m['path']),(344,192))
    for x,y,bw,bh in out[m['id']]['faces']:
        cv2.rectangle(im,(int(x*344),int(y*192)),(int((x+bw)*344),int((y+bh)*192)),(0,255,255),2)
    cv2.putText(im,m['id'],(4,16),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,0,255),2); th.append(im)
while len(th)%10: th.append(np.zeros_like(th[0]))
rows=[np.hstack(th[i:i+10]) for i in range(0,len(th),10)]
cv2.imwrite('analysis/faces_a.jpg',np.vstack(rows[:7]),[cv2.IMWRITE_JPEG_QUALITY,70])
cv2.imwrite('analysis/faces_b.jpg',np.vstack(rows[7:]),[cv2.IMWRITE_JPEG_QUALITY,70])
