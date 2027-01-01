# Hoops side of the shared piece code/ortak/yan.py: what stands behind the man, and the check afterwards. Anything in doubt = the plain photo.
import os,re,sys,numpy as np,cv2
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/../ortak')
import yan
from yuz import faces,is_him,who
from yerlesim import matte
def cut(im,name):   # the finished photo -> (his outline, his face) or None
    A=np.asarray(im.convert('RGB'));F=[f for f in faces(A[...,::-1].copy()) if is_him(f[2],name)]
    if len(F)!=1: return None
    x,y,w,h=F[0][0];m=matte(A);_,L,S,_=cv2.connectedComponentsWithStats((m>40).astype('u1'));l=L[int(y+h/2),int(x+w/2)]
    if not l or S[l][4]<.1*m.size: return None
    m=np.where(L==l,m,0).astype('u1');return (m,(x,y,w,h)) if ((m>40)&(m<215)).sum()<=.06*(m>=215).sum() else None
def logo(r,name,team,pics=None):   # r: (picture, photo key)
    try:
        c=cut(r[0],name);o=c and yan.logo(r[0],*c,pics or [Image.open(p) for p in(H+'/assets/logo/%s.png'%team,H+'/assets/logo/dark/%s.png'%team) if os.path.exists(p)])
    except Exception as e: print('   logo:',type(e).__name__,str(e)[:80]);o=None
    print('   logo',team,'behind' if o else 'has no place',name);return (o,r[1]) if o else r
def ring(r,name,z,other):   # z: (clean photo of the second man, its key) -> picture with him in the ring, or None
    try:
        c=cut(r[0],name);k=c and cut(z[0],other);o=k and yan.photo(r[0],*c,z[0],k[1],k[0])
        if o:   # seen again with fresh eyes
            x,y,w,h=[v*s for v,s in zip(o.info['yan'],(o.width,o.height)*2)];G=[f for f in faces(np.asarray(o)[...,::-1].copy()) if x<f[0][0]+f[0][2]/2<x+w and y<f[0][1]+f[0][3]/2<y+h]
            if len(G)!=1 or who(G[0][2],1)[0][0]!=other: print('   ring: his face is not clear in it');o=None
    except Exception as e: print('   ring:',type(e).__name__,str(e)[:80]);o=None
    print('   ring',other,'behind' if o else 'has no place',name);return o or None
MOVE=re.compile(r'\b(sign(s|ed|ing)?|joins?|joined|extension|re-sign\w*|agree[sd]?)\b',re.I)
def club(text,teams):   # a signing or a new deal: the one club the words name
    T=[t for t,i in teams.items() if re.search(r'\b%s\b'%re.escape(i['nick']),text)];return T[0] if MOVE.search(text.split('\n')[0]) and len(T)==1 else None
