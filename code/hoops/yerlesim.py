# One player photo -> his cut-out + where his head is. The face check says which man is him; refuses photos that would look bad.
import sys,os,io,json,urllib.request
import numpy as np,cv2
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__));C=(os.environ.get('HOOPS_DATA') or H)+'/cache';os.makedirs(C,exist_ok=True)
sys.path.insert(0,H+'/..')
from circle import cut
from yuz import faces,is_him
def smooth(a): x=np.clip((a.astype('f4')-70)/150,0,1);return (x*x*(3-2*x)*255).astype('u1')
def prepare(url,name):
    k=url.split('/')[-1][:-4];t=k+'-'+''.join(c for c in name if c.isascii() and c.isalpha());j=C+'/'+t+'.json'
    if os.path.exists(j): return json.load(open(j))
    def out(**d): json.dump(d,open(j,'w'));return d
    jp=C+'/'+k+'.jpg'
    raw=open(jp,'rb').read() if os.path.exists(jp) else urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'FanaloMatchDesk/1.0'}),timeout=60).read()
    im=Image.open(io.BytesIO(raw)).convert('RGB')
    if min(im.size)<1000: return out(key=t,ok=False,why='small photo %dx%d'%im.size)
    if not os.path.exists(jp): im.thumbnail((2400,2400),Image.LANCZOS);im.save(jp,quality=92)
    F=faces(np.asarray(im)[...,::-1].copy());me=[f for f in F if is_him(f[2],name)]
    if len(me)!=1: return out(key=t,ok=False,why='face check: not surely him')
    x,y,fw,s=me[0][0];cx=x+fw/2;w,h=im.size
    if s<.07*h: return out(key=t,ok=False,why='player too small')
    mp=C+'/'+k+'-m.png'
    if not os.path.exists(mp): cut(im).save(mp)
    m=np.asarray(Image.open(mp));n,lab,st,_=cv2.connectedComponentsWithStats((m>110).astype('u1'))
    a=np.bincount(lab[int(y+.3*s):int(y+.8*s),int(x+.2*fw):int(x+.8*fw)].ravel()).argmax()
    if a==0: return out(key=t,ok=False,why='cut-out lost him')
    for b,_,_ in F:
        X,Y=int(b[0]+b[2]/2),int(b[1]+b[3]/2)
        if abs(X-cx)>.6*fw and b[3]>.4*s and lab[min(h-1,Y),min(w-1,X)]==a: return out(key=t,ok=False,why='a rival attached')
    body=lab==a;tall=(body&(m>128)).sum(0);far=[c for c in range(0,w,6) if abs(c-cx)>2.6*s and tall[c]>2.6*s]
    if len(far)*6>.8*s: return out(key=t,ok=False,why='a rival attached')
    m=np.where(cv2.dilate(body.astype('u1'),np.ones((9,9)))>0,m,0).astype('u1')
    face=m[int(y+.15*s):int(y+.85*s),int(x+.2*fw):int(x+.8*fw)]
    if (face>200).mean()<.97: return out(key=t,ok=False,why='hole in the face')
    col=np.where((m[:,int(x+.25*fw):int(x+.75*fw)]>128).any(1))[0];top=int(max(col[0],y-.6*s));hh=y+s-top
    if col[0]<y-.75*s: return out(key=t,ok=False,why='something above his head')
    A=np.where((m>128).any(0))[0];Image.fromarray(np.dstack([np.asarray(im),smooth(m)])).save(C+'/'+t+'.png')
    if not os.path.exists(C+'/'+t+'.jpg'): os.symlink(jp,C+'/'+t+'.jpg')
    return out(key=t,ok=True,w=w,h=h,cx=float(cx),top=top,hh=float(hh),bot=int(np.where((m>128).any(1))[0][-1]),left=int(A[0]),right=int(A[-1]))
def pair(url,names):
    A=[prepare(url,n) for n in names]   # each alone first: same tests, but standing apart
    if not all(a['ok'] for a in A): return dict(ok=False,why=' / '.join(a.get('why','ok') for a in A))
    k='-'.join(a['key'] for a in A);I=[np.asarray(Image.open(C+'/'+a['key']+'.png')) for a in A];o=I[0].copy();o[...,3]=np.maximum(I[0][...,3],I[1][...,3])
    Image.fromarray(o).save(C+'/'+k+'.png');j=C+'/'+k+'.jpg'
    if not os.path.exists(j): os.symlink(C+'/'+url.split('/')[-1],j)
    a,b=A;return dict(a,key=k,cx=(a['cx']+b['cx'])/2,top=min(a['top'],b['top']),hh=(a['hh']+b['hh'])/2,bot=max(a['bot'],b['bot']),left=min(a['left'],b['left']),right=max(a['right'],b['right']),gap=abs(a['cx']-b['cx']))
def fit(q,cx,top,hh,need):   # head centre x, head top y, head height; the body must reach `need`, a cropped side must stay outside the card
    s=hh/q['hh'];low=top+(q['bot']-q['top'])*s
    if low<need: s=(need-top)/(q['bot']-q['top'])
    if s*q['hh']>hh*1.4 or s>1.7: return None
    x,y=cx-q['cx']*s,top-q['top']*s
    if q['left']<=3 and x>0: x=0
    if q['right']>=q['w']-4 and x+q['w']*s<1080: x=1080-q['w']*s
    if abs(x+q['cx']*s-cx)>150: return None
    return round(x),round(y),round(q['w']*s)
