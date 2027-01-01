# Shared by Hoops and Sports (1 Jan 2027, Derin: "ayni sistem"): FC's rule for a finished clean photo. A club logo (bare) or a second real photo (round, white ring)
# stands top right BEHIND the man. Nothing else changes: no glow, no shadow, no stretching, never over a face. No good place = None, and the plain photo goes out.
# No downloads, no face search, no cut-out in here: the caller brings them.
import numpy as np
from PIL import Image,ImageDraw
RING=10/1440
def place(M,face,kind,shape,pface=None,seen=None):   # M: his cut-out (0..255), face: (x,y,w,h) in pixels, shape(d) -> (size, mask) -> (left, top, d) or None
    H,W=M.shape;U=min(W,H*.8);x,y,w,h=face;best=None
    for k in ((.44,.43,.42,.41) if kind=='photo' else (.42,.41,.40,.39,.38)):   # never smaller than this: no room = None, and the caller slides the man aside or takes another photo, as FC does (Derin, 1 Jan 2027, on the small ones: "Armalar kucuk, FC'ye benzemiyor"; FC's ring is 41-44 %; a logo of .48 stood too big)
        d=int(k*U);(pw,ph),mask=shape(d);l=int(W-.045*U-pw)
        if x+w-l>.2*pw: continue   # it would stand behind his face
        for t in range(int(.035*H),int(.2*H),max(8,H//75)):
            c=M[t:t+ph,l:l+pw]>127;o=(c&mask).sum()/mask.sum()
            if o>(.22 if kind=='photo' else .14): continue
            if pface:   # the other man's face and hair stay free
                a,b,e,g=[int(v*d) for v in pface]
                if c[max(0,b-int(.25*g)):b+int(1.15*g),max(0,a-int(.15*e)):a+int(1.15*e)].any(): continue
            if seen and not seen(l,t,d): continue
            s=3*k-1.5*abs(o-.1)-.3*abs(t+ph/2-(y+.45*h))/H
            if best is None or s>best[0]: best=(s,l,t,d)
    return best and best[1:]
def over(im,M,p,l,t):   # the thing behind, then the man himself on top again
    b=im.convert('RGBA');b.alpha_composite(p,(l,t));a=im.convert('RGBA');a.putalpha(Image.fromarray(M));b.alpha_composite(a);return b.convert('RGB')
def logo(im,M,face,logos):   # logos: transparent pictures of the same emblem (normal, for dark grounds); the one that can be seen best is taken
    A=np.asarray(im.convert('RGB')).astype(float);R=[]
    for g in logos:
        g=g.convert('RGBA');g=g.crop(g.getbbox());memo={}
        def size(d,g=g,memo=memo):
            if d not in memo: z=min(1.2*d/g.width,1.06*d/g.height,d/(g.width*g.height)**.5*1.03);p=g.resize((int(g.width*z),int(g.height*z)),Image.LANCZOS);memo[d]=(p,np.asarray(p)[...,3]>200)
            return memo[d]
        def clear(l,t,d,ret=False):   # how much of the emblem differs from the ground behind it
            p,m=size(d);q=np.asarray(p).astype(float)[...,:3][m];b=A[t:t+p.height,l:l+p.width][m];v=(np.sqrt(((q-b)**2).sum(1))>90).mean();return v if ret else v>=.4   # measured on all 30 clubs: the darkest (Bucks, Spurs, .43) are still plain to see
        r=place(M,face,'logo',lambda d:(size(d)[0].size,size(d)[1]),seen=clear)
        if r: R.append((clear(*r,ret=True)+.6*r[2]/im.width,r,size(r[2])[0]))
    if not R: return None
    _,(l,t,d),p=max(R,key=lambda v:v[0]);o=over(im,M,p,l,t);o.info.update(im.info);o.info['yan']=(l/im.width,t/im.height,p.width/im.width,p.height/im.height);return o
POP=.075   # how far his hair rises over the top of the ring (share of the ring), as on FC
def photo(im,M,face,pic,pface,pM):   # pic: a real photo of the second man, pface: his face in it (x,y,w,h in pixels), pM: his cut-out: his head comes out of the ring at the top
    x,y,w,h=pface;hair=pM[:int(y+h),max(0,int(x-.3*w)):int(x+1.3*w)]>127;rows=np.where(hair.sum(1)>.06*w)[0]
    if not len(rows) or rows[0]<3: return None   # the photo cuts his hair
    top=float(rows[0]);s=min(h/.33,pic.width,(pic.height-top)/(1-POP));l=min(max(0,x+w/2-.54*s),pic.width-s);t=top+POP*s;f=((x-l)/s,(y-t)/s,w/s,h/s)
    if f[1]+f[3]>.62 or f[3]>.45 or not .3<f[0]+f[2]/2<.72: return None
    N=int(round(s));q=int(np.ceil(POP*s))+2;q=min(q,int(t));box=(int(l),int(t)-q,int(l)+N,int(t)+N);C=pic.convert('RGB').crop(box);A=np.asarray(Image.fromarray(pM).crop(box)).astype(float)/255
    yy,xx=np.mgrid[:q+N,:N];hx=abs(xx-(f[0]+f[2]/2)*N)<1.15*f[2]*N;head=A*hx*(yy<q+(f[1]+.8*f[3])*N)   # only his head may leave the ring, no arm and no neighbour
    memo={}
    def draw(d):
        if d in memo: return memo[d]
        z=d/N;u=int(round(q*z));hh=d+u;e=max(3,round(RING*im.width));g=4
        disc=lambda r:np.asarray((lambda m:(ImageDraw.Draw(m).ellipse([g*v for v in(r,u+r,d-r,u+d-r)],fill=255),m.resize((d,hh),Image.LANCZOS))[1])(Image.new('L',(g*d,g*hh),0))).astype(float)/255
        P=np.asarray(C.resize((d,hh),Image.LANCZOS)).astype(float);K=np.asarray(Image.fromarray((head*255).astype('u1')).resize((d,hh),Image.LANCZOS)).astype(float)/255;K[u+d//2:]=0
        a,b=disc(0),disc(e);c=P*b[...,None]+255*(1-b[...,None]);c=P*K[...,None]+c*(1-K[...,None]);al=np.maximum(a,K)
        memo[d]=(Image.fromarray(np.dstack([c,al*255]).clip(0,255).astype('u1'),'RGBA'),al>.5,u);return memo[d]
    shape=lambda d:(draw(d)[0].size,draw(d)[1])
    U=min(im.width,im.height*.8);up=q/N;r=place(M,face,'photo',shape,(f[0],f[1]+up,f[2],f[3]))
    if not r or N<.9*r[2]: return None   # never blown up
    L,T,d=r;p=draw(d)[0];o=over(im,M,p,L,T);o.info.update(im.info);o.info['yan']=(L/im.width,T/im.height,p.width/im.width,p.height/im.height);return o
