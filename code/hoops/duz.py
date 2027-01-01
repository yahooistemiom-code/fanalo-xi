# Clean photo posts (27 Dec 2026): the photo stays a photo, the words stand in the post. Studied on 1,000 posts: plain photos beat designed cards.
import os,numpy as np,cv2,time
from PIL import Image
from foto import photos,game_photo
from yerlesim import people,note,matte,C
from yuz import faces,is_him
import ortak
H=os.path.dirname(os.path.abspath(__file__))
def sharp(A,x,y,w,h): return cv2.Laplacian(cv2.resize(cv2.cvtColor(A[int(y):int(y+h),int(max(0,x)):int(x+w)],cv2.COLOR_RGB2GRAY),(160,200),interpolation=cv2.INTER_AREA),cv2.CV_64F).var()
def mood(A,x,y,fw,s):   # (cloth over the mouth, hands around the head): a hidden or complaining face does not fit a post that praises him
    Y=lambda y0,y1,x0,x1:cv2.cvtColor(A[max(0,int(y0)):max(1,int(y1)),max(0,int(x0)):max(1,int(x1))],cv2.COLOR_RGB2YCrCb).astype(int)
    q=Y(y+.58*s,y+.98*s,x+.18*fw,x+.82*fw);hide=((q[...,0]>120)&(abs(q[...,1]-128)<9)&(abs(q[...,2]-128)<14)).mean()
    c=np.median(Y(y+.3*s,y+.62*s,x+.25*fw,x+.75*fw).reshape(-1,3),0)   # his own skin: a wooden floor or a yellow crowd is not a hand
    def sk(q):
        if not q.size: return 0
        m=((abs(q[...,0]-c[0])<55)&(abs(q[...,1]-c[1])<8)&(abs(q[...,2]-c[2])<8)).astype('u1');n=cv2.connectedComponentsWithStats(m)[2][1:];return max([0]+[int(v[4]) for v in n])/m.size
    return hide,max(sk(Y(y-.35*s,y+.75*s,x-1.0*fw,x-.22*fw)),sk(Y(y-.35*s,y+.75*s,x+1.22*fw,x+2.0*fw)),sk(Y(y-.75*s,y-.4*s,x-.2*fw,x+1.2*fw)))
NO={'r1645377','r1736369','r1761276','r1737482','r1746252','r1746253','r1632843','r1737262'}   # seen by eye: arms over the head, complaining, his back, a copy
def body(A,x,y,fw,s):   # his own outline: the piece of the cut-out that holds his face, small (300 px high)
    k=300/A.shape[0];m=cv2.resize(matte(A),None,fx=k,fy=k,interpolation=cv2.INTER_AREA)>110;L=cv2.connectedComponents(m.astype('u1'))[1];l=L[min(299,int((y+.5*s)*k)),min(L.shape[1]-1,int((x+fw/2)*k))]
    return (L==l if l else None),k
def sides(M,k,t,Hc):   # inside these rows: his left end, his right end, the middle of his weight (in photo pixels)
    q=M[max(0,int(t*k)):int((t+Hc)*k)];c=q.sum(0);X=np.where(c>max(1,.006*len(q)))[0]
    return X[0]/k,(X[-1]+1)/k,float((np.arange(len(c))*c).sum()/c.sum())/k
def frame(url,name,ratio=.8,want=(.17,.18,.19,.2,.155,.21,.14,.222,.235,.125,.247,.26),need=900,web=False,slide=0):   # slide: something stands behind him on the right, so he stands this share of the width left of the middle (FC's way)  # web: a photo from Google. There are few of them, so small flaws pass (Derin, 1 Jan 2027: "futbol cok guzel fotolar buluyor"); Gemini has looked at his hands and his face   # -> (score, picture) or (None, why)
    if url.split('/')[-1][:-4] in NO: return None,'seen by eye: no'
    note(url);A=np.asarray(Image.open(C+'/'+url.split('/')[-1][:-4]+'.jpg').convert('RGB'));h,w=A.shape[:2]
    F=faces(A[...,::-1].copy());me=[f for f in F if is_him(f[2],name)]
    if len(me)!=1: return None,'face check: not surely him'
    x,y,fw,s=me[0][0];cx=x+fw/2;k=sharp(A,x,y,fw,s)
    if s<110 or k<90: return None,'face small or soft (%d, %d)'%(s,k)
    hide,hand=mood(A,x,y,fw,s)
    if hide>.10: return None,'his mouth is covered (%.2f)'%hide
    if hand>.13 and not web: return None,'his hands are at his head (%.2f)'%hand
    ALL=people(A[...,::-1]);P=[b for b in ALL if b[0]<cx<b[2] and b[1]-.3*s<y+s/2<b[3]]
    if not P: return None,'no clear body'
    b=min(P,key=lambda b:abs((b[0]+b[2])/2-cx)+abs(b[1]-y+.4*s))
    M,k_=body(A,x,y,fw,s)
    if M is None: return None,'he does not come off the ground'
    crown=y-.42*s
    if web: v=np.where(M[:,max(0,int((cx-.3*fw)*k_)):int((cx+.3*fw)*k_)+1].any(1))[0];crown=max(crown,v[0]/k_) if len(v) else crown   # the real top of his hair, not a guess
    R=[]
    why='does not fit the frame'
    for ratio in ((ratio,) if ratio!=.8 else (.8,1,1.25)):   # a man with wide arms: a square or wide picture keeps both arms in
        if R: break
        wide=s/min(h,w/ratio)*1.0005   # the widest picture this photo can give
        for f in want+((wide,) if .105<=wide<=.27 else ()):
            Hc=s/f;Wc=Hc*ratio;top=y-.17*Hc
            if Hc>h or Wc>w or Hc<need: continue
            t=min(max(0,top),h-Hc);head=(crown-t)/Hc;x0,x1,g0=sides(M,k_,t,Hc);mid=(x0+x1)/2;whole=x1-x0<=.955*Wc   # Derin, 27 Dec: the WHOLE body stands in the middle, never one arm in and the other one out
            if not whole: mid=min(max(mid,cx-.09*Wc),cx+.09*Wc)   # a close-up: both arms leave the picture, the same on both sides
            l=min(max(0,mid-Wc/2+slide*Wc),w-Wc);off=abs(l+Wc/2-mid-slide*Wc)/Wc;a,z=(x0-l)/Wc,(l+Wc-x1)/Wc   # the air beside him, left and right (below zero = cut)
            if whole and (min(a,z)<(-.02 if web else .012) or abs(a-z+2*slide)>(.14 if web else .05)): why='not the same air on both sides (%.2f, %.2f)'%(a,z);continue
            if whole and abs(g0-l-Wc/2+slide*Wc)>(.12 if web else .09)*Wc: why='one arm reaches far out (%.2f)'%((g0-l)/Wc);continue
            if not whole and (max(a,z)>(.05 if web else -.01) or abs(a-z+2*slide)>(.26 if web else .2)): why='one arm in, the other one out (%.2f, %.2f)'%(a,z);continue
            if (x0<=2/k_ and l<=2 and whole or x1>=w-2/k_ and l+Wc>=w-2 and whole) and not web: why='the photo itself cuts his arm';continue
            if off>(.08 if web else .02) or abs(cx-l-Wc/2+slide*Wc)>(.15 if whole else .1)*Wc: why='he would not stand in the middle';continue
            if head<(.006 if web else .03): why='no air above his head';continue
            if head>.17: why='he would stand too low';continue
            O=[q for q in F if q is not me[0] and l<q[0][0]+q[0][2]/2<l+Wc and t<q[0][1]+q[0][3]/2<t+Hc]
            if any(q[0][3]>.62*s for q in O): why='another big face beside him';continue
            c=cv2.resize(A[int(t):int(t+Hc),int(l):int(l+Wc)],(240,int(240/ratio)),interpolation=cv2.INTER_AREA);e=240/Wc;m=cv2.cvtColor(c,cv2.COLOR_RGB2YCrCb).astype(int);m=((m[...,0]>45)&(m[...,1]>136)&(m[...,1]<180)&(m[...,2]>80)&(m[...,2]<128)).astype('u1')
            m[:,max(0,int((b[0]-l)*e)-4):int((b[2]-l)*e)+4]=0;r=cv2.connectedComponentsWithStats(m)[2];alien=max([0]+[int(q[4]) for q in r[1:]])/m.size   # the biggest piece of somebody else's skin
            if alien>.018: why='an arm or body of somebody else (%.3f)'%alien;continue
            near=max([0]+[(min(q[2],l+Wc)-max(q[0],l))/Wc for q in ALL if q is not b and min(q[3],t+Hc)-max(q[1],t)>.45*(min(b[3],t+Hc)-b[1])])   # a big man beside him, even one without a face in the picture
            if near>.13: why='another man reaches into the picture (%.2f)'%near;continue
            spot=corner(A,M,k_,l,t,Wc)   # the emblem always stands top left (Derin, 27 Dec): his hand or a restless ground there = another picture
            if not spot: why='no calm corner for the emblem';continue
            im=Image.fromarray(A[int(t):int(t+Hc),int(l):int(l+Wc)]);im.info['spot']=spot;g=(1440,int(1440/ratio))
            if im.height>g[1]: im=im.resize(g,Image.LANCZOS);im.info['spot']=spot
            if web and im.width<1080: im=im.resize((1080,int(1080/ratio)),Image.LANCZOS);im.info['spot']=spot
            q=min(k,900)/900-(.5*max(0,1-Wc/1000) if web else 0)+.5*(1-abs(f-.18)/.1)-.12*len(O)-2*off-(0 if web else 2.5)*max(0,hand-.05)
            q+=.35*whole-1.5*abs(cx-l-Wc/2+slide*Wc)/Wc-3*near-{.8:0,1:.1,1.25:.2}.get(ratio,0)
            if q<(.35 if web else .6): why='not good enough (%.2f)'%q;continue
            R.append((q,im))
    return (max(R,key=lambda v:v[0]),'') if R else (None,why)
MARK=(54/1080,52/1080,74/1080)   # left, top, width: a little smaller than on the football cards (84), a photo without words needs less (Derin, 27 Dec)
def corner(A,M,k,l,t,W):   # -> 'white' or 'black', the flat emblem that can be read there without a shadow; '' = none
    x,y,z=[v*W for v in MARK];p=.18*z;x0,x1,y0,y1=l+x-p,l+x+z+p,t+y-p,t+y+z+p
    if M[int(y0*k):int(y1*k)+1,int(x0*k):int(x1*k)+1].any(): return ''
    q=cv2.resize(A[int(y0):int(y1),int(x0):int(x1)],(48,48),interpolation=cv2.INTER_AREA);v=(q@np.array([.2126,.7152,.0722])/255).ravel();a,b=np.percentile(v,[4,96])
    return 'white' if b<.52 else 'black' if a>.56 else ''
def mark(im):   # our flat emblem, no shadow
    im=im.convert('RGBA');x,y,z=[int(v*im.width) for v in MARK];m=Image.open(H+'/assets/fanalo_%s.png'%im.info.get('spot','white')).convert('RGBA');m=m.crop(m.getbbox());m=m.resize((z,int(z*m.height/m.width)),Image.LANCZOS);im.alpha_composite(m,(x,y));return im.convert('RGB')
NONE=set()   # men who had no usable photo in this run
def best(name,used=(),old=None,ratio=.8,look=6,logo=True,quick=False,every=False):   # the best of his first good photos -> (picture, photo key)
    R=[];t0=time.time()
    if (name,old) in NONE: print('no clean photo of',name,'(looked already)');return None
    for p in photos(name,old,used,40):
        if time.time()>ortak.END[0]: break
        if time.time()-t0>(240 if R else 170): print('  enough time spent on',name);break   # one man without a good photo must not eat the time of all the others (30 Dec 2026: Curry, four times in a row, no post all day)
        try:
            no=game_photo(p,name,old)
            if no: print('  ',p['key'],no);continue
            r,no=frame(p['url'],name,ratio)
        except Exception as e: print('  ',p['key'],type(e).__name__,str(e)[:80]);continue
        if not r: print('  ',p['key'],no);continue
        print('  ',p['key'],'ok %.2f'%r[0],r[1].size);R.append((r[0],p['key'],r[1]))
        if len(R)==(2 if quick else look) or (r[0]>=(1.1 if quick else 1.6) and not every): break   # news must not wait, a planned post takes the most beautiful one
    if not R: NONE.add((name,old));print('no clean photo of',name);return None
    if every: return [(im,k) for _,k,im in sorted(R,key=lambda x:-x[0])]   # all good ones, the best first
    _,k,im=max(R,key=lambda x:x[0]);return (mark(im) if logo else im),k
