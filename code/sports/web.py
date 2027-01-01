# Photos found with Google (searched in n8n, only when ESPN had nothing; the free Gemini has read the shirts). The same way as on Fanalo Hoops (code/hoops/web.py).
# WHO it is decides the face check here; no proof = no photo.
import io,json,hashlib,time
from concurrent.futures import ThreadPoolExecutor as T
import numpy as np
from PIL import Image,ImageOps
from veri import get,flat,sport,shirt,PATH
from foto import C,known,photos
from yuz import faces,is_him
import kare
def key(u): return 'g'+hashlib.sha1(u.encode()).hexdigest()[:10]
def load(p):
    u=p['u'];k=key(u)
    try:
        b=get(u,12,1)
        if len(b)>25e6: return k,None,'too big a file'
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert('RGB')
        if min(im.size)<700: return k,None,'small %dx%d'%im.size
        im.thumbnail((2400,2400),Image.LANCZOS);im.save(C+'/'+k+'.jpg',quality=93);json.dump(['',''],open(C+'/'+k+'.note.json','w'));return k,im.size,''
    except Exception as e: return k,None,'%s %s'%(type(e).__name__,str(e)[:60])
def right(name,club=''):   # -> the test for the words on the shirt: his team of today or the one the post names; tennis and golf have no team; a coach has no proof at all
    if sport(name) not in PATH: return (lambda s:True) if sport(name) in('tennis','golf') else None
    s=shirt(name);W=[w for w in [*(s[0] if s else []),flat(club)] if w]
    return (lambda t:any(w in flat(t) for w in W)) if s else None
def best(name,pics,used=(),club='',logo=True,limit=150):   # pics: [{u: address, shirt: what is written on it}] -> (picture, photo key) or None
    t0=time.time();ok=right(name,club);L=[];R=[];Q=[]
    if not ok: print('no web photo: no way to prove the shirt of',name);return None
    if not known(name): photos(name,used)   # learns the face from captioned press photos
    for p in (pics or [])[:30]:
        u=str(p.get('u') or '')
        if not u.startswith('https://') or key(u) in used: continue
        if not ok(str(p.get('shirt') or '')): print('  ',key(u),'another shirt:',str(p.get('shirt'))[:40]);continue
        L.append(p)
    with T(8) as x: G=list(x.map(load,L))
    for k,z,no in G:
        if not z: print('  ',k,no);continue
        a=np.asarray(Image.open(C+'/'+k+'.jpg'))[...,::-1].copy();me=[f for f in faces(a) if is_him(f[2],name)]
        if len(me)!=1: print('  ',k,z,'not surely this person');continue
        f=me[0][0][3]/min(z[1],z[0]/.8)
        if f>.33 or me[0][0][3]<110: print('  ',k,z,'face too %s'%('big' if f>.33 else 'small'));continue
        Q.append((-abs(f-.17)-.1*(z[0]>z[1]),k))
    for s,k in sorted(Q,reverse=True):
        if time.time()-t0>limit or time.time()>kare.END[0]: print('  enough time spent');break
        try: r,no=kare.frame('https://web/'+k+'.jpg',name,need=780,web=True,tall=sport(name)=='nba',emblem=logo)
        except Exception as e: r,no=None,'%s %s'%(type(e).__name__,str(e)[:80])
        print('  ',k,'ok %.2f %s'%(r[0],r[1].size) if r else no)
        if r: R.append((r[0],k,r[1]))
        if len(R)==3: break
    print('  web: %d addresses, %d loaded, %d surely this person, %d good, %ds'%(len(pics or []),sum(1 for g in G if g[1]),len(Q),len(R),time.time()-t0))
    if not R: return None
    _,k,im=max(R,key=lambda x:x[0]);return (kare.mark(im) if logo else im),k
