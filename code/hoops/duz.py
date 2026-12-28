# Clean photo posts (27 Dec 2026): the photo stays a photo, the words stand in the post. Studied on 1,000 posts: plain photos beat designed cards.
import os,numpy as np,cv2,time
from PIL import Image
from foto import photos,game_photo
from yerlesim import people,note,C
from yuz import faces,is_him
import ortak
H=os.path.dirname(os.path.abspath(__file__))
def sharp(A,x,y,w,h): return cv2.Laplacian(cv2.resize(cv2.cvtColor(A[int(y):int(y+h),int(max(0,x)):int(x+w)],cv2.COLOR_RGB2GRAY),(160,200),interpolation=cv2.INTER_AREA),cv2.CV_64F).var()
def frame(url,name,ratio=.8,want=(.17,.19,.155,.21,.14,.235,.125),need=1000):   # -> (score, picture) or (None, why)
    note(url);A=np.asarray(Image.open(C+'/'+url.split('/')[-1][:-4]+'.jpg').convert('RGB'));h,w=A.shape[:2]
    F=faces(A[...,::-1].copy());me=[f for f in F if is_him(f[2],name)]
    if len(me)!=1: return None,'face check: not surely him'
    x,y,fw,s=me[0][0];cx=x+fw/2;k=sharp(A,x,y,fw,s)
    if s<110 or k<90: return None,'face small or soft (%d, %d)'%(s,k)
    P=[b for b in people(A[...,::-1]) if b[0]<cx<b[2] and b[1]-.3*s<y+s/2<b[3]]
    if not P: return None,'no clear body'
    b=min(P,key=lambda b:abs((b[0]+b[2])/2-cx)+abs(b[1]-y+.4*s));mid=.6*cx+.4*min(max((b[0]+b[2])/2,cx-1.1*s),cx+1.1*s)   # head AND body together stand in the middle
    why='does not fit the frame'
    for f in want:
        Hc=s/f;Wc=Hc*ratio;top=y-.17*Hc
        if Hc>h or Wc>w or Hc<need: continue
        l=min(max(0,mid-Wc/2),w-Wc);t=min(max(0,top),h-Hc);off=abs(l+Wc/2-mid)/Wc;head=(y-.42*s-t)/Hc
        if off>.035: why='he would not stand in the middle';continue
        if head<.03: why='no air above his head';continue
        O=[q for q in F if q is not me[0] and l<q[0][0]+q[0][2]/2<l+Wc and t<q[0][1]+q[0][3]/2<t+Hc]
        if any(q[0][3]>.62*s for q in O): why='another big face beside him';continue
        im=Image.fromarray(A[int(t):int(t+Hc),int(l):int(l+Wc)]);g=(1440,int(1440/ratio))
        if im.height>g[1]: im=im.resize(g,Image.LANCZOS)
        return (min(k,900)/900+.5*(1-abs(f-.18)/.1)-.12*len(O)-2*off,im),''
    return None,why
def mark(im):   # our small emblem, top left, readable on light and dark ground
    im=im.convert('RGBA');s=int(im.width*.062);m=Image.open(H+'/assets/fanalo_white.png').convert('RGBA');m=m.resize((s,int(s*m.height/m.width)),Image.LANCZOS);x=y=int(im.width*.048)
    from PIL import ImageFilter
    a=Image.new('L',im.size,0);a.paste(m.split()[3],(x,y));a=a.filter(ImageFilter.GaussianBlur(im.width*.008)).point(lambda v:min(255,int(v*.9)));im.paste(Image.new('RGBA',im.size,(0,0,0,255)),(0,0),a)
    im.alpha_composite(m,(x,y));return im.convert('RGB')
def best(name,used=(),old=None,ratio=.8,look=6,logo=True):   # the best of his first good photos -> (picture, photo key)
    R=[]
    for p in photos(name,old,used):
        if time.time()>ortak.END[0]: break
        try:
            no=game_photo(p,name,old)
            if no: print('  ',p['key'],no);continue
            r,no=frame(p['url'],name,ratio)
        except Exception as e: print('  ',p['key'],type(e).__name__,str(e)[:80]);continue
        if not r: print('  ',p['key'],no);continue
        print('  ',p['key'],'ok %.2f'%r[0],r[1].size);R.append((r[0],p['key'],r[1]))
        if len(R)==look: break
    if not R: print('no clean photo of',name);return None
    _,k,im=max(R,key=lambda x:x[0]);return (mark(im) if logo else im),k
