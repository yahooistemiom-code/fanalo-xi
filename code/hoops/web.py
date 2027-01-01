# Photos found with Google (searched in n8n, which also asked what stands on the shirt). WHO it is decides the face check here; no proof = no photo.
# The way of the football desk (1 Jan 2027): many addresses, all loaded at once, big files first, a site that refuses us costs nothing.
import io,json,hashlib,time
from concurrent.futures import ThreadPoolExecutor as T
import numpy as np
from PIL import Image,ImageOps
from veri import get
from yerlesim import C
from yuz import faces,is_him
import duz,ortak
def key(u): return 'g'+hashlib.sha1(u.encode()).hexdigest()[:10]
def load(p):   # -> (key, faces quality) or None; kept for duz.frame
    u=p['u'];k=key(u)
    try:
        b=get(u,12,1)
        if len(b)>25e6: return k,None,'too big a file'
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert('RGB')   # a photo taken upright lies on its side without this
        if min(im.size)<700: return k,None,'small %dx%d'%im.size
        im.thumbnail((2400,2400),Image.LANCZOS);im.save(C+'/'+k+'.jpg',quality=93);json.dump(['',''],open(C+'/'+k+'.note.json','w'));return k,im.size,''
    except Exception as e: return k,None,'%s %s'%(type(e).__name__,str(e)[:60])
def best(name,pics,used=(),shirt=None,logo=True,limit=150):   # pics: [{u: address, shirt: what is written on it}]; shirt(text) -> is it the right club -> (picture, photo key) or None
    t0=time.time();L=[];R=[]
    for p in (pics or [])[:30]:
        u=str(p.get('u') or '')
        if not u.startswith('https://') or key(u) in used: continue
        if shirt and not shirt(str(p.get('shirt') or '')): print('  ',key(u),'another shirt:',p.get('shirt'));continue
        L.append(p)
    with T(8) as x: G=list(x.map(load,L))
    Q=[]
    for k,z,no in G:
        if not z: print('  ',k,no);continue
        a=np.asarray(Image.open(C+'/'+k+'.jpg'))[...,::-1].copy();me=[f for f in faces(a) if is_him(f[2],name)]   # quick: only photos that surely show him are worked on
        if len(me)!=1: print('  ',k,z,'not surely him');continue
        f=me[0][0][3]/min(z[1],z[0]/.8)
        if f>.33 or me[0][0][3]<110: print('  ',k,z,'face too %s'%('big' if f>.33 else 'small'));continue
        Q.append((-abs(f-.17)-.1*(z[0]>z[1]),k))   # the whole man first, close faces last
    for s,k in sorted(Q,reverse=True):
        if time.time()-t0>limit or time.time()>ortak.END[0]: print('  enough time spent');break
        try: r,no=duz.frame('https://web/'+k+'.jpg',name,need=780,web=True)
        except Exception as e: r,no=None,'%s %s'%(type(e).__name__,str(e)[:80])
        if not r: print('  ',k,no);continue
        print('  ',k,'ok %.2f'%r[0],r[1].size);R.append((r[0],k,r[1]))
        if len(R)==3: break
    print('  web:',len(pics or []),'addresses,',sum(1 for g in G if g[1]),'loaded,',len(Q),'surely him,',len(R),'good, %ds'%(time.time()-t0))
    if not R: print('no web photo of',name);return None
    _,k,im=max(R,key=lambda x:x[0]);return (duz.mark(im) if logo else im),k
