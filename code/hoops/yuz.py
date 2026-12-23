# Who is in the photo? Local face check against ESPN's official portraits (OpenCV YuNet + SFace). Nothing leaves this computer.
import os,json,urllib.request
import numpy as np,cv2
D=os.environ.get('HOOPS_DATA') or os.path.dirname(os.path.abspath(__file__));M=D+'/yuz-model/'
_d=cv2.FaceDetectorYN.create(M+'face_detection_yunet_2023mar.onnx','',(320,320),.6,.3,50);_r=cv2.FaceRecognizerSF.create(M+'face_recognition_sface_2021dec.onnx','')
def faces(im,side=1600):   # bgr -> [(box x,y,w,h in the photo, detector score, feature)]
    h,w=im.shape[:2];s=min(1,side/max(h,w));a=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA) if s<1 else im
    _d.setInputSize((a.shape[1],a.shape[0]));_,F=_d.detect(a);o=[]
    for f in F if F is not None else []:
        if f[3]<28: continue
        v=_r.feature(_r.alignCrop(a,f)).flatten().astype('f4');o.append(([float(x/s) for x in f[:4]],float(f[14]),v/np.linalg.norm(v)))
    return sorted(o,key=lambda x:-x[0][3])
def portraits():
    P=D+'/portre.npz';R=json.load(open(D+'/kadro.json'))
    if os.path.exists(P):
        z=np.load(P);return list(z['names']),z['v']
    from concurrent.futures import ThreadPoolExecutor as T
    def get(r):
        try:
            b=urllib.request.urlopen(urllib.request.Request('https://a.espncdn.com/i/headshots/nba/players/full/%s.png'%r[0],headers={'User-Agent':'FanaloMatchDesk/1.0'}),timeout=20).read()
            a=cv2.imdecode(np.frombuffer(b,'u1'),cv2.IMREAD_UNCHANGED).astype('f4')
            if a.shape[2]==4: k=a[...,3:]/255;a=a[...,:3]*k+200*(1-k)
            return r[1],a[...,:3].astype('u1')
        except Exception: return r[1],None
    n=[];v=[]
    with T(4) as p:
        for name,a in p.map(get,R):
            f=faces(a) if a is not None else []
            if f: n.append(name);v.append(f[0][2])
    np.savez(P,names=np.array(n),v=np.array(v));return n,np.array(v)
_P=None
def who(v,top=3):
    global _P;_P=_P or portraits();n,V=_P;s=V@v;i=np.argsort(-s)[:top];return [(str(n[k]),round(float(s[k]),3)) for k in i]

SURE,GAP=.50,.10
def is_him(v,name): w=who(v,2);return w[0][0]==name and w[0][1]>=SURE and w[0][1]-w[1][1]>=GAP
_S=D+'/yuzler.json'
def seen(key,url):   # names surely in this photo, from the small web version; remembered
    J=json.load(open(_S)) if os.path.exists(_S) else {}
    if key not in J:
        try:
            b=urllib.request.urlopen(urllib.request.Request(url.replace('.jpg','_1296x729_16-9.jpg'),headers={'User-Agent':'FanaloMatchDesk/1.0'}),timeout=20).read()
            F=faces(cv2.imdecode(np.frombuffer(b,'u1'),1));J[key]=[w[0][0] for w in (who(f[2],2) for f in F[:8]) if w[0][1]>=SURE-.06 and w[0][1]-w[1][1]>=GAP-.04]
        except Exception: return None
        json.dump(J,open(_S,'w'))
    return J[key]
