"""Politely fetch one free photo per topic from Wikimedia Commons (~1 request/min, backoff on 429)."""
import json, subprocess, time, os, re
UA='VideoEditBot/1.0 (https://claude.ai/code; generic client)'
TOPICS=[('virginia','Monticello Jefferson house'),('rushmore','Mount Rushmore construction'),('mcd','McDonald\'s Downey oldest'),
 ('bill','100000 dollar gold certificate'),('dog','Rabbit Hash General Store'),('yankees','Yankee Stadium interior'),
 ('traffic','Los Angeles freeway traffic'),('texas','Texas oil pumpjack'),('yellowstone','Old Faithful eruption'),
 ('alaska','Utqiagvik Alaska'),('intro','American flag waving sky')]
OK_LIC=re.compile(r'^(Public domain|PD|CC0|CC BY(-SA)? [0-9.]+)',re.I)
def get(args,out):
    while True:
        r=subprocess.run(['curl','-s','-m','40','-A',UA,'-o',out,'-w','%{http_code}']+args,capture_output=True,text=True)
        code=r.stdout.strip(); print(time.strftime('%H:%M:%S'),code,args[-1][:90],flush=True)
        if code=='200':
            if out.endswith('.json') and '"error"' in open(out).read(300): time.sleep(75); continue
            return True
        if code in ('404','400'): return False
        time.sleep(75)
meta=json.load(open('net/meta.json')) if os.path.exists('net/meta.json') else {}
for key,term in TOPICS:
    if key in meta: continue
    ok=get(['-G','--data-urlencode','action=query','--data-urlencode','format=json',
        '--data-urlencode','generator=search','--data-urlencode',f'gsrsearch={term} filetype:bitmap','--data-urlencode','gsrnamespace=6',
        '--data-urlencode','gsrlimit=12','--data-urlencode','prop=imageinfo','--data-urlencode','iiprop=url|size|extmetadata',
        '--data-urlencode','iiextmetadatafilter=LicenseShortName|Artist|ObjectName','--data-urlencode','iiurlwidth=1280',
        'https://commons.wikimedia.org/w/api.php'],'temp/q.json')
    time.sleep(60)
    if not ok: continue
    pages=sorted(json.load(open('temp/q.json')).get('query',{}).get('pages',{}).values(),key=lambda p:p.get('index',99))
    cands=[]
    for p in pages:
        i=p['imageinfo'][0]; m=i.get('extmetadata',{}); lic=m.get('LicenseShortName',{}).get('value','')
        if OK_LIC.match(lic) and i['width']>=1200 and i['width']>=i['height']*0.9:
            cands.append(dict(title=p['title'],lic=lic,artist=re.sub('<[^>]+>','',m.get('Artist',{}).get('value',''))[:120],
                              thumb=i['thumburl'],page=i['descriptionurl'],w=i['width'],h=i['height']))
    json.dump(cands,open(f'net/{key}_cands.json','w'),indent=1)
    if not cands: print('no candidates',key); continue
    c=cands[0]
    if get([c['thumb']],f'net/{key}.jpg'):
        meta[key]=c; json.dump(meta,open('net/meta.json','w'),indent=1); print('GOT',key,c['title'],c['lic'],flush=True)
    time.sleep(60)
print('DONE')
