# Photos found with Google (searched in n8n, which also asked what stands on the shirt). WHO it is decides the face check here; no proof = no photo.
import io,json,hashlib
from PIL import Image
from veri import get
from yerlesim import C
import duz
def key(u): return 'g'+hashlib.sha1(u.encode()).hexdigest()[:10]
def best(name,pics,used=(),shirt=None,logo=True):   # pics: [{u: address, shirt: what is written on it}]; shirt(text) -> is it the right club -> (picture, photo key) or None
    R=[]
    for p in (pics or [])[:8]:
        u=str(p.get('u') or '');k=key(u)
        if not u.startswith('https://') or k in used: continue
        if shirt and not shirt(str(p.get('shirt') or '')): print('  ',k,'another shirt:',p.get('shirt'));continue
        try:
            b=get(u,20,1)
            if len(b)>25e6: continue
            im=Image.open(io.BytesIO(b)).convert('RGB')
            if min(im.size)<800: print('  ',k,'small',im.size);continue
            im.thumbnail((2400,2400),Image.LANCZOS);im.save(C+'/'+k+'.jpg',quality=93);json.dump(['',''],open(C+'/'+k+'.note.json','w'))
            r,no=duz.frame('https://web/'+k+'.jpg',name,need=800)
        except Exception as e: print('  ',k,type(e).__name__,str(e)[:80]);continue
        if not r: print('  ',k,no);continue
        print('  ',k,'ok %.2f'%r[0],r[1].size);R.append((r[0],k,r[1]))
        if len(R)==2: break
    if not R: print('no web photo of',name);return None
    _,k,im=max(R,key=lambda x:x[0]);return (duz.mark(im) if logo else im),k
