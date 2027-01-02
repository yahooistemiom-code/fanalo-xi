# Fanalo Esports picture, made on a GitHub runner with nobody looking afterwards. A plain photo, 4:5, our small white mark at the top left. No sure photo = no post.
# job: { who, org, ref: [addresses that teach the face], pics: [{u, own, fit}], club, kind, used: [photo keys], resume } -> { ok, jpg, jpg2?, photos } or { ok: false, why }
# WHO it is: nobody has official portraits of players, so the face that returns in most photos found under this name is his. Photos stay on the runner.
import os,sys,json,base64,io,hashlib,urllib.request,re
from concurrent.futures import ThreadPoolExecutor as T
import numpy as np,cv2
from PIL import Image,ImageFilter,ImageOps
H=os.path.dirname(os.path.abspath(__file__));D=os.environ.get('ESPORTS_DATA',H+'/hd');UA={'User-Agent':'FanaloMatchDesk/1.0'};W_,H_=1080,1350
HF='https://huggingface.co/opencv/%s/resolve/main/%s'
MODELS=[('face_recognition_sface_2021dec.onnx',HF%('face_recognition_sface','face_recognition_sface_2021dec.onnx'),'0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79'),('face_detection_yunet_2023mar.onnx',HF%('face_detection_yunet','face_detection_yunet_2023mar.onnx'),'8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4')]
def get(u,t=15,most=25e6):
    if os.environ.get('ESPORTS_LOCAL') and u.startswith('/'): return open(u,'rb').read()
    if not u.startswith('https://'): raise Exception('not https')
    b=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t).read(int(most)+1)
    if len(b)>most: raise Exception('too big')
    return b
def models():
    os.makedirs(D,exist_ok=True)
    for n,u,sha in MODELS:
        if not os.path.exists(D+'/'+n): open(D+'/'+n,'wb').write(get(u,120,1e8))
        if hashlib.sha256(open(D+'/'+n,'rb').read()).hexdigest()!=sha: os.remove(D+'/'+n);raise Exception('model file changed')
    global _d,_r;_d=cv2.FaceDetectorYN.create(D+'/'+MODELS[1][0],'',(320,320),.6,.3,50);_r=cv2.FaceRecognizerSF.create(D+'/'+MODELS[0][0],'')
def faces(im):   # -> [(x,y,w,h), feature], biggest first
    a=np.asarray(im)[...,::-1].copy();h,w=a.shape[:2];s=min(1,1400/max(h,w));a=cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA) if s<1 else a
    _d.setInputSize((a.shape[1],a.shape[0]));_,F=_d.detect(a);o=[]
    for f in F if F is not None else []:
        if f[3]<26: continue
        v=_r.feature(_r.alignCrop(a,f)).flatten().astype('f4');o.append(([float(x/s) for x in f[:4]],v/np.linalg.norm(v)))
    return sorted(o,key=lambda x:-x[0][3])
LOG=[]
def say(*a): t=' '.join(str(x) for x in a);LOG.append(t);print('  ',t)
def key(u): return 'g'+hashlib.sha1(u.encode()).hexdigest()[:10]
def load(u):
    try: return u,ImageOps.exif_transpose(Image.open(io.BytesIO(get(u)))).convert('RGB')
    except Exception as e: say(key(u),type(e).__name__,str(e)[:60]);return u,None
def learn(F,need=5):   # F: {address: faces}. The biggest group of like faces from different photos; a second group may not come near it
    V=[(u,v) for u,L in F.items() for b,v in L[:6]]
    if len(V)<need: return None,'only %d faces'%len(V)
    A=np.array([v for _,v in V]);S=A@A.T;n=lambda k:len({V[i][0] for i in k});G=[np.where(S[i]>.42)[0] for i in range(len(V))];k=max(G,key=n);m=A[k].mean(0);m/=np.linalg.norm(m);rest=[g for g in G if not set(g)&set(k)];sec=max([n(g) for g in rest] or [0]);say('face: %d of %d photos alike, next person %d'%(n(k),len(F),sec))
    if n(k)<need or sec>.5*n(k): return None,'the face is not sure (%d alike, next person %d)'%(n(k),sec)
    return m,''
def sharp(a,b):   # detail on the face, measured at one size
    x,y,w,h=[int(max(0,q)) for q in b];c=cv2.cvtColor(a[y:y+h,x:x+w],cv2.COLOR_RGB2GRAY);return float(cv2.Laplacian(cv2.resize(c,(160,160),interpolation=cv2.INTER_AREA),cv2.CV_64F).var()) if c.size else 0
def spot(im,ratio):   # the corner of our white mark: dark and calm enough to be seen
    k=im.width/W_;g=np.asarray(im.crop([int(q*k) for q in(40,38,142,142)]).convert('L')).astype('f4');return g.mean()<150 and np.percentile(g,96)<200
def seam(p):   # a dead straight edge through the whole picture = two pictures glued together, a screenshot or a frame
    g=np.asarray(p.convert('L').resize((540,int(540*p.height/p.width)),Image.BILINEAR)).astype('f4');o=0
    for a in(g,g.T):
        d=np.abs(a[:,2:]-a[:,:-2]);o=max(o,float((d>14).mean(0)[6:-6].max()))
    return o
def frame(im,b,others,ratio=.8,least=640):   # the best 4:5 cut: face 17 to 24 % of the height, near the middle, air above the head, free corner
    w,h=im.size;x,y,q,s=b;best=None
    for want in(.20,.18,.22,.16,.24,.27,.30):
        ch=min(s/want,h,w/ratio);cw=ch*ratio
        if cw<least or not .13<s/ch<.34: continue
        for up in(.16,.13,.20,.24):
            top=min(max(0,y-up*ch),h-ch)
            if y-top<.045*ch: continue
            for dx in(0,-.05,.05,-.1,.1,-.15,.15):
                left=min(max(0,x+q/2-cw/2+dx*cw),w-cw);c=(x+q/2-left)/cw
                if not .3<c<.7 or x-left<.02*cw or left+cw-x-q<.02*cw: continue
                cut=[int(left),int(top),int(left+cw),int(top+ch)]
                if x-left<.135*cw and y-top<.11*ch: continue   # the face is under the mark
                if any(o[3]>.62*s and left<o[0]+o[2]/2<left+cw and top<o[1]+o[3]/2<top+ch for o in others): continue
                p=im.crop(cut)
                if not spot(p,ratio): continue
                e=3*abs(c-.5)+2*abs(s/ch-.2)+abs((y-top)/ch-.16)+max(0,W_/cw-1)*.5
                if best is None or e<best[0]: best=(e,cut)
    return best
def finish(im,cut,size):
    p=im.crop(cut).resize(size,Image.LANCZOS);k=size[0]/(cut[2]-cut[0]);return p.filter(ImageFilter.UnsharpMask(2,45,2)) if k>1.15 else p
def mark(im,black=False):   # always the same place and size in all Fanalo accounts: x54 y52, 74 wide on 1080
    l=Image.open(H+'/assets/fanalo_%s.png'%('black' if black else 'white')).convert('RGBA');l=l.crop(l.getbbox());l=l.resize((74,round(74*l.height/l.width)),Image.LANCZOS);im.paste(l,(54,52),l);return im
def clubfile(c):
    c=re.sub(r'[^a-z0-9]','',(c or '').lower());M=json.load(open(H+'/logo/isim.json')) if os.path.exists(H+'/logo/isim.json') else {};f=M.get(c);return H+'/logo/'+f if f and os.path.exists(H+'/logo/'+f) else None
def jpg(im): o=io.BytesIO();im.convert('RGB').save(o,'JPEG',quality=93,subsampling=0);return base64.b64encode(o.getvalue()).decode()
def run(job):
    models();pics=[p for p in job['pics'] if key(p['u']) not in set(job.get('used') or [])];A=list(dict.fromkeys([p['u'] for p in pics]+(job.get('ref') or [])))[:32]
    with T(6) as x: I={u:im for u,im in x.map(load,A) if im is not None and min(im.size)>=320}
    for u in I:
        if max(I[u].size)>3200: I[u].thumbnail((3200,3200),Image.LANCZOS)
    F={u:faces(im) for u,im in I.items()};club=clubfile(job.get('club')) if job.get('kind') in('move','rumour') else None;R=[]
    if job.get('org'):   # a story about a club: only the photo of the story itself, with the badge in it (read by Gemini)
        for p in pics:
            im=I.get(p['u'])
            if im is None: continue
            w,h=im.size;cw=min(w,h*.8);ch=cw/.8
            L=[f[0] for f in F[p['u']]];mid=sum(b[0]+b[2]/2 for b in L)/len(L) if L else w/2;x=min(max(0,mid-cw/2),w-cw);cut=[int(x),0,int(x+cw),int(ch)]
            if cw>=640 and spot(im.crop(cut),.8): return dict(ok=True,photos=[key(p['u'])],jpg=jpg(mark(finish(im,cut,(W_,H_)))))
        return dict(ok=False,why='no fitting photo of the club')
    m,why=learn(F)
    if m is None: return dict(ok=False,why=why)
    for i,p in enumerate(pics):
        im=I.get(p['u'])
        if im is None: continue
        L=[(float(v@m),b) for b,v in F[p['u']]];me=max(L,default=(0,None),key=lambda z:z[0])
        if me[0]<.5: say(key(p['u']),'not surely him %.2f'%me[0]);continue
        b=me[1];o=[q for s,q in L if q is not b];sh=sharp(np.asarray(im),b);r=frame(im,b,o,.875 if club else .8)
        if r and (r[0]>.8 or seam(im.crop(r[1]))>.86): say(key(p['u']),'odd cut or glued: error %.2f seam %.2f'%(r[0],seam(im.crop(r[1]))));continue
        if not r or sh<35: say(key(p['u']),im.size,'no good cut' if not r else 'blurred %d'%sh);continue
        R.append((r[0]-(.35 if p.get('own') else 0)-.12*(p.get('fit') or 0)-min(sh,400)/2000,p['u'],r[1]));say(key(p['u']),im.size,'like %.2f error %.2f sharp %d seam %.2f'%(me[0],r[0],sh,seam(im.crop(r[1]))))
    if not R: return dict(ok=False,why='no fitting photo')
    _,u,cut=min(R,key=lambda z:z[0])
    if club:   # two pictures: the man and the emblem of the club, both 7:8 so that X cuts nothing off
        c=Image.open(club).convert('RGB').resize((1050,1200),Image.LANCZOS);return dict(ok=True,photos=[key(u)],jpg=jpg(mark(finish(I[u],cut,(1050,1200)))),jpg2=jpg(c))
    return dict(ok=True,photos=[key(u)],jpg=jpg(mark(finish(I[u],cut,(W_,H_)))))
if __name__=='__main__':
    job=json.loads(os.environ.get('JOB') or sys.argv[1])
    try: res=run(job)
    except Exception as e: res=dict(ok=False,why='%s: %s'%(type(e).__name__,str(e)[:200]))
    print({k:(len(v) if k in('jpg','jpg2') else v) for k,v in res.items()})
    if not res.get('ok'): res['why']+=' | '+'; '.join(LOG)[:900]   # the desk keeps the reason
    if os.environ.get('OUT'):
        for k in('jpg','jpg2'):
            if res.get(k): open(os.environ['OUT']+('b' if k=='jpg2' else '')+'.jpg','wb').write(base64.b64decode(res[k]))
    if job.get('resume'): urllib.request.urlopen(urllib.request.Request(job['resume'],data=json.dumps(res).encode(),headers={'Content-Type':'application/json',**UA},method='POST'),timeout=60).read()
