# The photo stays a photo: one person whole and in the middle, our flat emblem top left. The rules are the owner's (27 and 29 Dec 2026).
import re,os,time,numpy as np,cv2
from PIL import Image
from veri import D,sport
from foto import photos,fits,note,C
from yuz import faces,is_him,maybe,who
H=os.path.dirname(os.path.abspath(__file__));END=[time.time()+480];_S={};LOG=[]
def matte(rgb):   # BiRefNet lite: the person cut out, 0-255
    import onnxruntime as o
    if 'cut' not in _S:
        q=o.SessionOptions();q.enable_cpu_mem_arena=False;q.enable_mem_pattern=False;_S['cut']=o.InferenceSession(os.path.expanduser('~/.u2net/birefnet-general-lite.onnx'),q,providers=['CPUExecutionProvider'])
    s=_S['cut'];h,w=rgb.shape[:2];a=cv2.resize(rgb,(1024,1024),interpolation=cv2.INTER_AREA if max(h,w)>1024 else cv2.INTER_CUBIC).astype('f4')/255
    a=((a-[.485,.456,.406])/[.229,.224,.225]).astype('f4').transpose(2,0,1)[None];m=s.run(None,{s.get_inputs()[0].name:a})[0][0,0];m=1/(1+np.exp(-m))
    return (cv2.resize(m,(w,h),interpolation=cv2.INTER_CUBIC).clip(0,1)*255).astype('u1')
def people(bgr,sure=.4):   # YOLOX: every person -> [(x0,y0,x1,y1,score)]
    import onnxruntime as o
    s=_S.get('yolo') or o.InferenceSession(D+'/yuz-model/yolox.onnx',providers=['CPUExecutionProvider']);_S['yolo']=s
    h,w=bgr.shape[:2];r=min(640/h,640/w);a=cv2.resize(bgr,(int(w*r),int(h*r)));p=np.full((640,640,3),114,'u1');p[:a.shape[0],:a.shape[1]]=a
    q=s.run(None,{s.get_inputs()[0].name:p.transpose(2,0,1)[None].astype('f4')})[0][0];G=[];Z=[]
    for t in(8,16,32): n=640//t;y,x=np.mgrid[:n,:n];G.append(np.stack([x,y],2).reshape(-1,2));Z.append(np.full((n*n,1),t))
    G,Z=np.concatenate(G),np.concatenate(Z);c=(q[:,:2]+G)*Z;d=np.exp(q[:,2:4])*Z;k=q[:,4]*q[:,5];m=k>sure;c,d,k=c[m],d[m],k[m]
    if any((q[:,4]*q[:,5+i]).max()>.5 for i in(27,67)): raise Exception('a tie or a phone in the picture')
    B=np.concatenate([c-d/2,d],1)/r;i=cv2.dnn.NMSBoxes(B.tolist(),k.tolist(),sure,.55) if len(B) else []
    return [(B[j][0],B[j][1],B[j][0]+B[j][2],B[j][1]+B[j][3],float(k[j])) for j in np.array(i).flatten()]
def sharp(A,x,y,w,h): return cv2.Laplacian(cv2.resize(cv2.cvtColor(A[int(max(0,y)):int(y+h),int(max(0,x)):int(x+w)],cv2.COLOR_RGB2GRAY),(160,200),interpolation=cv2.INTER_AREA),cv2.CV_64F).var()
def mood(A,x,y,fw,s):   # (cloth over the mouth, hands around the head)
    Y=lambda y0,y1,x0,x1:cv2.cvtColor(A[max(0,int(y0)):max(1,int(y1)),max(0,int(x0)):max(1,int(x1))],cv2.COLOR_RGB2YCrCb).astype(int)
    q=Y(y+.58*s,y+.98*s,x+.18*fw,x+.82*fw);hide=((q[...,0]>120)&(abs(q[...,1]-128)<9)&(abs(q[...,2]-128)<14)).mean();c=np.median(Y(y+.3*s,y+.62*s,x+.25*fw,x+.75*fw).reshape(-1,3),0)
    def sk(q):
        if not q.size: return 0
        m=((abs(q[...,0]-c[0])<55)&(abs(q[...,1]-c[1])<8)&(abs(q[...,2]-c[2])<8)).astype('u1');n=cv2.connectedComponentsWithStats(m)[2][1:];return max([0]+[int(v[4]) for v in n])/m.size
    return hide,max(sk(Y(y-.35*s,y+.75*s,x-1.0*fw,x-.22*fw)),sk(Y(y-.35*s,y+.75*s,x+1.22*fw,x+2.0*fw)))
def cut(url,A):   # the cut-out, 300 px high; kept, because this is the slow step
    p=C+'/'+url.split('/')[-1][:-4]+'.cut.png';k=300/A.shape[0]
    if not os.path.exists(p): cv2.imwrite(p,cv2.resize(matte(A),None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
    return cv2.imread(p,0)>110,k
def body(url,A,x,y,fw,s):   # the outline of the piece that holds this face
    m,k=cut(url,A);L=cv2.connectedComponents(m.astype('u1'))[1];l=L[min(299,int((y+.5*s)*k)),min(L.shape[1]-1,int((x+fw/2)*k))]
    return (L==l if l else None),k
def sides(M,k,t,Hc):   # inside these rows: left end, right end, middle of the weight
    q=M[max(0,int(t*k)):int((t+Hc)*k)];c=q.sum(0);X=np.where(c>max(1,.006*len(q)))[0];return X[0]/k,(X[-1]+1)/k,float((np.arange(len(c))*c).sum()/c.sum())/k
def picture(url): note(url);return np.asarray(Image.open(C+'/'+url.split('/')[-1][:-4]+'.jpg').convert('RGB'))
def find(F,name,words):   # the one face of this person: sure by likeness, or a little less sure and named alone by the agency
    me=[f for f in F if is_him(f[2],name)] or [f for f in F if maybe(f[2],name,words)];return me[0] if len(me)==1 else None
def frame(url,name,ratio=.8,want=(.17,.18,.19,.2,.155,.21,.14,.222,.235,.125,.247,.26,.29),tall=False,need=1080,emblem=True,loose=False,web=False):   # web: a photo from Google, there are few of them: small flaws pass, as on Fanalo Hoops; -> (score, picture) or (None, why); loose: a little less air above the head or on one side, only when a star has no better photo
    w_=note(url)[1];A=picture(url);h,w=A.shape[:2];F=faces(A[...,::-1].copy());me=find(F,name,w_)
    if not me: return None,'face check: not surely this person'
    x,y,fw,s=me[0];cx=x+fw/2;k=sharp(A,x,y,fw,s)
    if tall: want=want+(.115,.105,.095,.085)   # basketball: the whole player in the middle is the look the owner approved for Hoops
    if s<(80 if tall else 110) or k<80: return None,'face small or soft (%d, %d)'%(s,k)
    hide,hand=mood(A,x,y,fw,s)
    if hide>.14: return None,'the mouth is covered (%.2f)'%hide
    ALL=people(A[...,::-1]);P=[b for b in ALL if b[0]<cx<b[2] and b[1]-.3*s<y+s/2<b[3]]
    if not P: return None,'no clear body'
    b=min(P,key=lambda b:abs((b[0]+b[2])/2-cx)+abs(b[1]-y+.4*s));M,k_=body(url,A,x,y,fw,s)
    if M is None: return None,'does not come off the ground'
    clear=lambda q:sharp(A,*q[0])>max(60,.3*k)   # a blurred face in the crowd or on a big screen disturbs nobody
    crown=np.where(M[:int((y+.3*s)*k_)+1,max(0,int((cx-.45*fw)*k_)):int((cx+.45*fw)*k_)+1].any(1))[0];crown=crown[0]/k_ if len(crown) else 0   # the real top of the hair or cap, from the cut-out
    if tall and crown<y-.6*s: crown=y-.35*s   # arms up for a shot: that is no hair
    R=[];why='does not fit the frame';LOG.clear()
    for ratio in (ratio,):   # always upright 4:5, never square or wide (the owner, 27 Dec 2026)
        if R: break
        wide=s/min(h,w/ratio)*1.0005
        for f in want+((wide,) if (.065 if tall else .105)<=wide<=.37 else ()):
            Hc=s/f;Wc=Hc*ratio;top=y-.17*Hc
            if Hc>h or Wc>w or Hc<need: continue
            t=min(max(0,top),h-Hc);head=(y-.42*s-t)/Hc;x0,x1,g0=sides(M,k_,t,Hc);mid=(x0+x1)/2;whole=x1-x0<=.955*Wc
            if not whole: mid=min(max(mid,cx-.05*Wc),cx+.05*Wc)   # a close-up: both arms leave the picture, the same on both sides
            l=min(max(0,mid-Wc/2),w-Wc);off=abs(l+Wc/2-mid)/Wc;a,z=(x0-l)/Wc,(l+Wc-x1)/Wc
            if whole and (min(a,z)<(-.02 if web else .012) or abs(a-z)>(.14 if web else .12 if loose else .05)): why='not the same air on both sides (%.2f, %.2f)'%(a,z);LOG.append((ratio,round(f,3),why));continue
            if whole and abs(g0-l-Wc/2)>(.12 if web else .09)*Wc: why='one arm reaches far out (%.2f)'%((g0-l)/Wc);LOG.append((ratio,round(f,3),why));continue
            if not whole and ((max(a,z)>.05 or abs(a-z)>.26) if web else (max(a,z)>.08 or min(a,z)<-.14) if loose else (max(a,z)>-.01 or abs(a-z)>(.2 if max(a,z)>-.06 else .45))): why='one arm in, the other one out (%.2f, %.2f)'%(a,z);LOG.append((ratio,round(f,3),why));continue
            if whole and not web and (x0<=2/k_ and l<=2 or x1>=w-2/k_ and l+Wc>=w-2): why='the photo itself cuts an arm';LOG.append((ratio,round(f,3),why));continue
            if off>(.08 if web else .065 if loose else .02) or abs(cx-l-Wc/2)>(.1 if web else .08 if whole else .07)*Wc: why='would not stand in the middle';LOG.append((ratio,round(f,3),why));continue
            if (crown-t)/Hc<(.006 if web else .012 if loose else .025): why='no air above the head';LOG.append((ratio,round(f,3),why));continue
            if head>.26: why='would stand too low';LOG.append((ratio,round(f,3),why));continue
            O=[q for q in F if q is not me and l<q[0][0]+q[0][2]/2<l+Wc and t<q[0][1]+q[0][3]/2<t+Hc]
            if any(q[0][3]>.62*s and clear(q) for q in O): why='another big face in the picture';LOG.append((ratio,round(f,3),why));continue
            c=cv2.resize(A[int(t):int(t+Hc),int(l):int(l+Wc)],(240,int(240/ratio)),interpolation=cv2.INTER_AREA);e=240/Wc;m=cv2.cvtColor(c,cv2.COLOR_RGB2YCrCb).astype(int);m=((m[...,0]>45)&(m[...,1]>136)&(m[...,1]<180)&(m[...,2]>80)&(m[...,2]<128)).astype('u1')
            m[:,max(0,int((b[0]-l)*e)-4):int((b[2]-l)*e)+4]=0;r=cv2.connectedComponentsWithStats(m)[2];alien=max([0]+[int(q[4]) for q in r[1:]])/m.size
            if alien>.02: why='an arm or body of somebody else (%.3f)'%alien;LOG.append((ratio,round(f,3),why));continue
            near=max([0]+[(min(q[2],l+Wc)-max(q[0],l))/Wc for q in ALL if q is not b and min(q[3],t+Hc)-max(q[1],t)>.45*(min(b[3],t+Hc)-b[1])])
            if near>.13: why='another person reaches into the picture (%.2f)'%near;LOG.append((ratio,round(f,3),why));continue
            high=M[max(0,int(t*k_)):int((t+.012*Hc)*k_)+1,int(l*k_):int((l+Wc)*k_)].any()   # a raised hand cut off at the top
            spot=corner(A,M,k_,l,t,Wc,Hc) if emblem else ('white',MARK[1])
            if not spot: why='no calm corner for the emblem';LOG.append((ratio,round(f,3),why));continue
            im=Image.fromarray(A[int(t):int(t+Hc),int(l):int(l+Wc)]);g=(1440,int(1440/ratio))
            if im.height>g[1]: im=im.resize(g,Image.LANCZOS)
            if web and im.width<1080: im=im.resize((1080,int(1080/ratio)),Image.LANCZOS)
            im.info['spot']=spot;im.info['box']=(int(l),int(t),int(l+Wc),int(t+Hc));q=min(k,900)/900+.5*(1-abs(f-.18)/.1)-.12*sum(clear(q) for q in O)-2*off+.35*whole-3*abs(cx-l-Wc/2)/Wc-3*near-.25*(hand>.16)-.45*bool(high)-{.8:0,1:.1,1.25:.2}.get(ratio,0)   # a fist or a trophy beside the head is fine in sport, a free head is nicer
            if web: q-=.5*max(0,1-Wc/1000)
            if q<(.35 if web else .55): why='not good enough (%.2f)'%q;LOG.append((ratio,round(f,3),why));continue
            R.append((q,im))
    return (max(R,key=lambda v:v[0]),'') if R else (None,why)
def group(url,names,need=900):   # a human moment: everybody of the story is in it, whole heads, the group in the middle; 5:4, else square
    w_=note(url)[1];A=picture(url);h,w=A.shape[:2];F=[f for f in faces(A[...,::-1].copy()) if f[1]>.7];big=[f for f in F if f[0][3]>.45*F[0][0][3]] if F else [];ids=[who(f[2],1)[0] for f in big]
    sure=[n for n in names if any(i[0]==n and i[1]>=.42 for i in ids)];named=[n for n in names if n.lower() in w_.lower()]
    if not sure or len(named)<len(names) or len(big)<min(2,len(names)) or len(big)>5: return None,'the group is not sure: %s, %d big faces'%(sure,len(big))
    if sharp(A,*big[0][0])<70 or big[0][0][3]<80: return None,'soft or small'
    x0=min(f[0][0] for f in big);x1=max(f[0][0]+f[0][2] for f in big);y0=min(f[0][1] for f in big);s=max(f[0][3] for f in big);M,k=cut(url,A);R=[]
    for ratio in(.8,):
        for f in(.2,.17,.15,.13,.22,.11,.1,.09):
            Hc=min(h,s/f);Wc=Hc*ratio
            if Wc>w or Hc<need: continue
            X=np.where(M[:,:].any(0))[0]/k;P=X[(X>x0-1.6*s)&(X<x1+1.6*s)]
            if not len(P): continue
            mid=(P[0]+P[-1])/2;mid=min(max(mid,(x0+x1)/2-.06*Wc),(x0+x1)/2+.06*Wc);l=min(max(0,mid-Wc/2),w-Wc);t=min(max(0,y0-.6*s-.05*Hc),h-Hc)
            if x0-l<.05*Wc or l+Wc-x1<.05*Wc or abs((x0+x1)/2-l-Wc/2)>.09*Wc: continue
            spot=corner(A,M,k,l,t,Wc,Hc)
            if not spot: continue
            im=Image.fromarray(A[int(t):int(t+Hc),int(l):int(l+Wc)]);g=(1600,int(1600/ratio));im=im.resize(g,Image.LANCZOS) if im.width>g[0] else im;im.info['spot']=spot;R.append((1-abs(f-.17)*3-{1.25:0,1:.1,.8:.2}[ratio],im))
    return (max(R,key=lambda v:v[0]),'') if R else (None,'the group does not fit')
MARK=(54/1080,52/1080,74/1080)   # left, top, width
def corner(A,M,k,l,t,W,Hc):   # -> (white or black, how far down): the emblem top left on calm ground
    x,y,z=[v*W for v in MARK];p=.18*z
    for down in(0,):   # one place and one size on every picture (the owner, 30 Dec 2026); no calm ground there = another frame or another photo
        d=down*W;x0,x1,y0,y1=l+x-p,l+x+z+p,t+y-p+d,t+y+z+p+d
        if y1>t+.4*Hc: break
        if M[max(0,int(y0*k)):int(y1*k)+1,int(x0*k):int(x1*k)+1].any(): continue
        q=cv2.resize(A[int(max(0,y0)):int(y1),int(x0):int(x1)],(48,48),interpolation=cv2.INTER_AREA);v=(q@np.array([.2126,.7152,.0722])/255);a,c,b=np.percentile(v,[4,50,96])
        if b-a>.55 or cv2.Laplacian((v*255).astype('f4'),cv2.CV_32F).var()>650: continue   # letters, a fence, a crowd
        if b<.66 and c<.5: return 'white',MARK[1]+down
        if a>.46 and c>.6: return 'black',MARK[1]+down
    return ''
def mark(im):
    c,d=im.info.get('spot') or ('white',MARK[1]);im=im.convert('RGBA');x,y,z=int(MARK[0]*im.width),int(d*im.width),int(MARK[2]*im.width);m=Image.open(H+'/assets/fanalo_%s.png'%c).convert('RGBA');m=m.crop(m.getbbox());m=m.resize((z,int(z*m.height/m.width)),Image.LANCZOS);im.alpha_composite(m,(x,y));return im.convert('RGB')
def ahead(L,n=4):   # the next photos load while this one is looked at
    from concurrent.futures import ThreadPoolExecutor as T
    ex=T(n);J=[]
    try:
        for i,p in enumerate(L):
            while len(J)<min(len(L),i+n): J.append(ex.submit(note,L[len(J)]['url']))
            try: J[i].result()
            except Exception: pass   # the caller loads it again and tells why
            yield p
    finally: ex.shutdown(wait=False,cancel_futures=True)
def best(name,used=(),day=None,words=(),ratio=.8,logo=True,look=5,good=1.45,plain=False):   # the best of the first good photos -> (picture, key); plain: no trophy of another event; 'win': the same, a happy photo first; 'calm': no joy either, for bad news
    if day is None:   # first the photos somebody has looked at and approved
        import havuz
        for p in sorted(havuz.chosen(name,used),key=lambda p:plain=='win' and not p.get('happy')):   # a winner is shown happy
            if plain and p.get('cup') or plain=='calm' and p.get('happy'): continue
            try: im=havuz.crop(p,None if logo else ratio);print('   chosen photo',p['key'],im.size);return (mark(im) if logo else im),p['key']
            except Exception as e: print('   chosen photo',p['key'],e)
    R=[];near=[]
    for loose in(False,True):   # the cut-outs of the first round are kept: a second, milder look at the nearly good ones costs a second each
        if loose and R: break
        for p in (near[:8] if loose else ahead(photos(name,used,day,words))):
            if time.time()>END[0]: print('out of time');break
            try:
                no='' if loose else fits(p,name,day);r=None
                if not no: r,no=frame(p['url'],name,ratio,emblem=logo,loose=loose,tall=sport(name)=='nba')
            except Exception as e: r,no=None,'%s %s'%(type(e).__name__,str(e)[:80])
            print('  ',p['key'],('ok %.2f %s%s'%(r[0],r[1].size,' (milder)' if loose else '')) if r else no)
            if r: R.append((r[0],p['key'],r[1]))
            elif not loose and re.match('no air above|not the same air|would not stand in the middle|one arm in',no): near.append(p)
            if len(R)==look or r and r[0]>=good: break
    if not R: print('no clean photo of',name);return None
    _,k,im=max(R,key=lambda x:x[0]);return (mark(im) if logo else im),k
def moment(names,used=(),day=None,words=(),free=False):   # one photo with all of them, from the day of the story
    for p in photos(names[0],used,day,words,free=free):
        if time.time()>END[0]: break
        try:
            no=fits(p,names[0],day,free) or ('' if any(v in flat_(p) for v in words) else 'the note does not show this moment')
            r=None
            if not no: r,no=group(p['url'],names)
        except Exception as e: r,no=None,'%s %s'%(type(e).__name__,str(e)[:80])
        print('  ',p['key'],'ok' if r else no)
        if r: return mark(r[1]),p['key']
def flat_(p):
    from veri import flat
    return flat(p['cap']+' '+note(p['url'])[1])
