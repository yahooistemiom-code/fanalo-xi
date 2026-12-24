# One player photo -> his clean cut-out, a calm background without him, and where his head is. Refuses every photo that would look bad.
import os,io,json,glob,re
import numpy as np,cv2
from PIL import Image
from veri import get
from yuz import faces,is_him,who
D=os.environ['HOOPS_DATA'];C=D+'/cache';os.makedirs(C,exist_ok=True)
_S={}
def matte(rgb):   # BiRefNet lite, straight through onnxruntime (rembg keeps several GB between two photos)
    import onnxruntime as o
    if 'cut' not in _S:
        q=o.SessionOptions();q.enable_cpu_mem_arena=False;q.enable_mem_pattern=False;_S['cut']=o.InferenceSession(os.path.expanduser('~/.u2net/birefnet-general-lite.onnx'),q,providers=['CPUExecutionProvider'])
    s=_S['cut'];h,w=rgb.shape[:2];a=cv2.resize(rgb,(1024,1024),interpolation=cv2.INTER_AREA if max(h,w)>1024 else cv2.INTER_CUBIC).astype('f4')/255
    a=((a-[.485,.456,.406])/[.229,.224,.225]).astype('f4').transpose(2,0,1)[None];m=s.run(None,{s.get_inputs()[0].name:a})[0][0,0];m=1/(1+np.exp(-m))
    return (cv2.resize(m,(w,h),interpolation=cv2.INTER_CUBIC).clip(0,1)*255).astype('u1')
def people(bgr,sure=.4):   # YOLOX: every person in the picture -> [(x0,y0,x1,y1,score)]
    import onnxruntime as o
    s=_S.get('yolo') or o.InferenceSession(D+'/yuz-model/yolox.onnx',providers=['CPUExecutionProvider']);_S['yolo']=s
    h,w=bgr.shape[:2];r=min(640/h,640/w);a=cv2.resize(bgr,(int(w*r),int(h*r)));p=np.full((640,640,3),114,'u1');p[:a.shape[0],:a.shape[1]]=a
    q=s.run(None,{s.get_inputs()[0].name:p.transpose(2,0,1)[None].astype('f4')})[0][0];G=[];Z=[]
    for t in(8,16,32): n=640//t;y,x=np.mgrid[:n,:n];G.append(np.stack([x,y],2).reshape(-1,2));Z.append(np.full((n*n,1),t))
    G,Z=np.concatenate(G),np.concatenate(Z);c=(q[:,:2]+G)*Z;d=np.exp(q[:,2:4])*Z;k=q[:,4]*q[:,5];m=k>sure;c,d,k=c[m],d[m],k[m]
    if any((q[:,4]*q[:,5+i]).max()>.5 for i in(27,40,67,75)): raise Exception('not a game photo')   # a tie, a glass, a phone, a trophy
    B=np.concatenate([c-d/2,d],1)/r;i=cv2.dnn.NMSBoxes(B.tolist(),k.tolist(),sure,.55) if len(B) else []
    return [(B[j][0],B[j][1],B[j][0]+B[j][2],B[j][1]+B[j][3],float(k[j])) for j in np.array(i).flatten()]
def calm(rgb,m):   # the photo without him (nothing of him can bleed out as a halo), soft, and no bright spots
    s=600/max(rgb.shape[:2]);a=cv2.resize(rgb,None,fx=s,fy=s,interpolation=cv2.INTER_AREA).astype('f4')/255;k=cv2.resize(m,(a.shape[1],a.shape[0]),interpolation=cv2.INTER_AREA)
    w=(cv2.dilate(k,np.ones((13,13)))<20).astype('f4');o=np.zeros_like(a);left=np.ones(w.shape,'f4')
    for g in(5,14,40,110):
        W=cv2.GaussianBlur(w,(0,0),g);B=cv2.GaussianBlur(a*w[...,None],(0,0),g)/np.maximum(W,1e-4)[...,None];t=np.clip(W/.35,0,1)*left if g<110 else left;o+=B*t[...,None];left=left-t
    o=cv2.GaussianBlur(o,(0,0),9);L=o.max(2);T=.34*(1-np.exp(-L/.34));o*=(T/np.maximum(L,1e-3))[...,None]   # soft ceiling for lamps and white shirts
    return (np.clip(o,0,1)*255).astype('u1')
def kit(A,m,x,y,fw,s,cx):   # how much his shoulders differ in colour from his chest: a game jersey is bare or shows another shirt there, a hoodie or a warm-up shirt is one colour all over
    L=cv2.cvtColor(A,cv2.COLOR_RGB2LAB).astype('f4');o=[]
    for t in(1.75,1.9,2.05):
        r=int(y+t*s)
        if r>=A.shape[0]-3: continue
        X=np.where((m[max(0,r-2):r+3]>128).all(0))[0];X=X[(X>cx-2.2*fw)&(X<cx+2.2*fw)]
        if len(X)<fw: continue
        a,w=X[0],X[-1]-X[0];g=lambda u,v:np.median(L[r-int(.05*s):r+int(.05*s)+1,int(a+u*w):int(a+v*w)].reshape(-1,3),0);c=g(.42,.58)
        o.append([float(np.hypot(.5*(g(u,v)-c)[0],np.hypot(*(g(u,v)-c)[1:]))) for u,v in((.06,.16),(.84,.94))])
    return [round(float(np.median(np.max(o,1))),1),round(float(np.median(np.min(o,1))),1)] if o else [0,0]
def note(url):   # -> (day it was taken, the agency's own words inside the file); the photo is kept for prepare()
    k=url.split('/')[-1][:-4];jp=C+'/'+k+'.jpg';t=C+'/'+k+'.note.json'
    if os.path.exists(t) and os.path.exists(jp): return json.load(open(t))
    raw=get(url,60);im=Image.open(io.BytesIO(raw));e=im.getexif();w=re.sub(r'\s+',' ',str(e.get(270) or '')).strip();d=str(e.get_ifd(0x8769).get(36867) or '')[:10].replace(':','')
    if not re.fullmatch(r'20\d{6}',d):
        m=re.search(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2}),? (20\d\d)',w);d='%s%02d%02d'%(m[3],'JanFebMarAprMayJunJulAugSepOctNovDec'.index(m[1])//3+1,int(m[2])) if m else ''
    im=im.convert('RGB')
    if min(im.size)>=1000: im.thumbnail((2400,2400),Image.LANCZOS)
    im.save(jp,quality=93);json.dump([d,w],open(t,'w'));return [d,w]
def prepare(url,name):
    k=url.split('/')[-1][:-4];t=k+'-'+''.join(c for c in name if c.isascii() and c.isalpha())+'-e';j=C+'/'+t+'.json'
    if os.path.exists(j): return json.load(open(j))
    def out(**d): json.dump(d,open(j,'w'));return d
    no=lambda why:out(key=t,ok=False,why=why)
    jp=C+'/'+k+'.jpg'
    if not os.path.exists(jp): note(url)
    im=Image.open(jp).convert('RGB')
    if min(im.size)<1000: return no('small photo %dx%d'%im.size)
    A=np.asarray(im);F=faces(A[...,::-1].copy());me=[f for f in F if is_him(f[2],name)]
    if len(me)!=1: return no('face check: not surely him')
    x,y,fw,s=me[0][0];cx=x+fw/2;w,h=im.size
    if s<.065*h or s<95: return no('player too small')
    if y<.12*s: return no('head cut by the photo')
    if cv2.Laplacian(cv2.resize(cv2.cvtColor(A[int(y):int(y+s),int(max(0,x)):int(x+fw)],cv2.COLOR_RGB2GRAY),(160,200)),cv2.CV_64F).var()<60: return no('face not sharp')
    x0,x1,y0,y1=int(max(0,cx-4.3*s)),int(min(w,cx+4.3*s)),int(max(0,y-2.4*s)),int(min(h,y+6.2*s));A=A[y0:y1,x0:x1];cl,cr=x0==0,x1==w;x-=x0;cx-=x0;y-=y0;k_=min(1,340/s)
    if k_<1:   # as large as the card can show, not larger
        A=cv2.resize(A,None,fx=k_,fy=k_,interpolation=cv2.INTER_AREA);x,cx,y,fw,s=[v*k_ for v in(x,cx,y,fw,s)]
    h,w=A.shape[:2];Y=people(A[...,::-1]);fx,fy=cx,y+s/2
    main=sorted([b for b in Y if b[0]<fx<b[2] and b[1]-.3*s<fy<b[1]+.42*(b[3]-b[1])+.3*s],key=lambda b:abs((b[0]+b[2])/2-fx)+abs(b[1]-y+.4*s))
    if not main: return no('no clear body')
    m=matte(A)
    n,lab,st,_=cv2.connectedComponentsWithStats((m>90).astype('u1'));a=np.bincount(lab[int(y+.3*s):int(y+.8*s),int(x+.2*fw):int(x+.8*fw)].ravel()).argmax()
    if a==0: return no('cut-out lost him')
    body=lab==a
    for b,sc,_ in F:
        X,V=int((b[0]-x0+b[2]/2)*k_),int((b[1]-y0+b[3]/2)*k_)
        if abs(X-cx)>.6*fw and b[3]*k_>.3*s and 0<=X<w and 0<=V<h and body[V,X]: return no('a rival attached')
    for b in Y:   # another person (even half hidden) must not be inside the cut-out
        if b is main[0]: continue
        X0,Y0,X1,Y1=[int(v) for v in(max(0,b[0]),max(0,b[1]),min(w,b[2]),min(h,b[3]))]
        if (X1-X0)*(Y1-Y0)<1.2*s*s: continue
        ix=max(0,min(X1,main[0][2])-max(X0,main[0][0]))*max(0,min(Y1,main[0][3])-max(Y0,main[0][1]))/max(1,(X1-X0)*(Y1-Y0));q=body[Y0:Y1,X0:X1].copy()
        if ix<.97: q[:,max(0,int(main[0][0])-X0):max(0,int(main[0][2])-X0)]=False
        if q.sum()>.12*s*s: return no('another person attached')
    m=np.where(cv2.dilate(body.astype('u1'),np.ones((7,7)))>0,m,0).astype('u1')
    if (m[int(y+.15*s):int(y+.85*s),int(x+.2*fw):int(x+.8*fw)]>200).mean()<.97: return no('hole in the face')
    if kit(A,m,x,y,fw,s,cx)[0]<10: return no('no game jersey')
    col=np.where((m[:,int(x+.25*fw):int(x+.75*fw)]>128).any(1))[0];top=int(max(col[0],y-.6*s))
    if (m[:int(max(0,y-.62*s)),int(max(0,x-.35*fw)):int(x+1.35*fw)]>128).sum()>.004*s*s: return no('a hand or something else above his head')
    if col[0]+y0*k_<3: return no('head cut by the photo')
    neck=m[int(min(h-1,y+1.5*s)):int(min(h,y+2.6*s))]>128
    if not neck.size or neck.any(0).sum()<1.5*fw: return no('no shoulders')
    from pymatting import estimate_foreground_ml
    al=m.astype('f8')/255;al=np.clip((al-.06)/.9,0,1);fg=estimate_foreground_ml(A/255.,al)
    Image.fromarray(np.dstack([(fg*255).clip(0,255).astype('u1'),(al*255).astype('u1')])).save(C+'/'+t+'.png',compress_level=1)
    Image.fromarray(calm(A,m)).save(C+'/'+t+'-bg.jpg',quality=92)
    Q=np.where((m>128).any(0))[0];bot=int(np.where((m>128).any(1))[0][-1])
    return out(key=t,ok=True,w=w,h=h,cx=float(cx),kit=kit(A,m,x,y,fw,s,cx),x=float(x),y=float(y),fw=float(fw),top=top,hh=float(y+s-top),face=float(s),bot=bot,left=int(Q[0]),right=int(Q[-1]),cl=bool(cl and Q[0]<=3),cr=bool(cr and Q[-1]>=w-4),name=name)
def fit(q,cx,top,hh,need,hi=1.15,side=1080):   # head centre x, head top y, FACE height -> (left, top, scale); the body must reach `need`, a cropped side stays outside the card
    s=hh/q['face'];r=(need-top)/(q['bot']-q['top'])
    if r>s: s=r
    if s*q['face']>hh*hi or s>1.75: return None
    x,y=cx-q['cx']*s,top-q['top']*s
    if q['cl'] and x+q['left']*s>0: x=-q['left']*s
    if q['cr'] and x+q['right']*s<side: x=side-q['right']*s
    if abs(x+q['cx']*s-cx)>130: return None
    return x,y,s
