# Who is in the photo? Local face check against ESPN's official portraits (OpenCV YuNet + SFace). Nothing leaves this machine.
import os
import numpy as np,cv2
from veri import D,get,roster
M=D+'/yuz-model/'
_d=cv2.FaceDetectorYN.create(M+'face_detection_yunet_2023mar.onnx','',(320,320),.6,.3,50);_r=cv2.FaceRecognizerSF.create(M+'face_recognition_sface_2021dec.onnx','')
def faces(im,side=1600):   # bgr -> [(box x,y,w,h in the photo, detector score, feature)], biggest first
    h,w=im.shape[:2];s=min(1,side/max(h,w));a=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA) if s<1 else im
    _d.setInputSize((a.shape[1],a.shape[0]));_,F=_d.detect(a);o=[]
    for f in F if F is not None else []:
        if f[3]<28: continue
        v=_r.feature(_r.alignCrop(a,f)).flatten().astype('f4');o.append(([float(x/s) for x in f[:4]],float(f[14]),v/np.linalg.norm(v)))
    return sorted(o,key=lambda x:-x[0][3])
def portraits():
    P=D+'/portre.npz'
    if os.path.exists(P): z=np.load(P);return list(z['names']),z['v']
    from concurrent.futures import ThreadPoolExecutor as T
    def one(r):
        try:
            a=cv2.imdecode(np.frombuffer(get('https://a.espncdn.com/i/headshots/%s/players/full/%s.png'%(r[1],r[2]),20,2),'u1'),cv2.IMREAD_UNCHANGED).astype('f4')
            if a.shape[2]==4: k=a[...,3:]/255;a=a[...,:3]*k+200*(1-k)
            f=faces(a[...,:3].astype('u1'));return r[0],f[0][2] if f else None
        except Exception: return r[0],None
    with T(4) as p: R=[x for x in p.map(one,roster()) if x[1] is not None]
    if len(R)<60: raise Exception('only %d portraits'%len(R))
    n=[x[0] for x in R];v=np.array([x[1] for x in R]);np.savez(P,names=np.array(n),v=v);return n,v
_P=None
def who(v,top=3):
    global _P;_P=_P or portraits();n,V=_P;s=V@v;i=np.argsort(-s)[:top];return [(str(n[k]),round(float(s[k]),3)) for k in i]
def known(name):
    global _P;_P=_P or portraits();return name in _P[0]
SURE,GAP=.50,.10
def is_him(v,name): w=who(v,2);return w[0][0]==name and (w[0][1]>=SURE and w[0][1]-w[1][1]>=GAP or w[0][1]>=.42 and w[0][1]-w[1][1]>=.18)
# A cap or a side view costs likeness (Verstappen under a cap: .31). Then the face must still be nearest to him, and the photo agency's own note must name him and no other person we know.
def maybe(v,name,note): w=who(v,2);return w[0][0]==name and w[0][1]>=.36 and w[0][1]-w[1][1]>=.06 and alone(note,name)
def alone(note,name):
    from veri import flat,last
    t=flat(note);import re
    has=lambda n:re.search(r'\b%s\b'%re.escape(flat(last(n))),t);return bool(flat(name) in t and not any(has(r[0]) for r in roster() if r[0]!=name and flat(last(r[0]))!=flat(last(name)) and flat(r[0]) in t))
