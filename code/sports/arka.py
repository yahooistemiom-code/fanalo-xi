# Sports side of the shared piece code/ortak/yan.py: a club's emblem or a second person stands behind the man. Anything in doubt = None, and the plain photo goes out.
# For now only test sheets use it (job key "yan"): nothing live changes before the owner has approved the look on Sports.
import os,sys,re,glob,numpy as np,cv2
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/../ortak')
import yan,kare
from yuz import faces,is_him,who
def cut(im,name):   # the finished photo -> (his outline, his face) or None
    A=np.asarray(im.convert('RGB'));F=[f for f in faces(A[...,::-1].copy()) if is_him(f[2],name)]
    if len(F)!=1: print('   behind: %d sure faces of %s'%(len(F),name));return None
    x,y,w,h=F[0][0];m=kare.matte(A);_,L,S,_=cv2.connectedComponentsWithStats((m>40).astype('u1'));l=L[min(m.shape[0]-1,int(y+h/2)),min(m.shape[1]-1,int(x+w/2))]
    if not l or S[l][4]<.1*m.size: return None
    m=np.where(L==l,m,0).astype('u1')
    if ((m>40)&(m<215)).sum()>.06*(m>=215).sum(): print('   behind: a soft outline of',name);return None
    return m,(x,y,w,h)
def logos(sport,team):   # football: the FC desk's emblems (real-madrid), basketball: the Hoops desk's (GS)
    d=H+'/../fc/kart/arma/' if sport=='football' else H+'/../hoops/assets/logo/'
    return [Image.open(p) for p in ((d+team+'.png',d+team+'-beyaz.png') if sport=='football' else (d+team+'.png',d+'dark/'+team+'.png')) if os.path.exists(p)]
def logo(im,name,sport,team):
    L=logos(sport,team);c=L and cut(im,name);o=c and yan.logo(im,*c,L);print('   logo',team,'behind' if o else 'has no place',name);return o or None
def ring(im,name,pic,other):   # pic: a clean photo of the second person
    c=cut(im,name);k=c and cut(pic,other);o=k and yan.photo(im,*c,pic,k[1],k[0])
    if o:   # seen again with fresh eyes
        x,y,w,h=[v*s for v,s in zip(o.info['yan'],(o.width,o.height)*2)];G=[f for f in faces(np.asarray(o)[...,::-1].copy()) if x<f[0][0]+f[0][2]/2<x+w and y<f[0][1]+f[0][3]/2<y+h]
        if len(G)!=1 or who(G[0][2],1)[0][0]!=other: print('   ring: the face is not clear in it');o=None
    print('   ring',other,'behind' if o else 'has no place',name);return o or None
def add(r,y,used=()):   # r: a finished post, y: {logo: team} or {ring: name} -> the same post with the thing behind, or unchanged
    from veri import sport
    n=r['players'][0];im=r['imgs'][0]
    try:
        if y.get('logo'): o=logo(im,n,sport(n),y['logo'])
        else: p=kare.best(y['ring'],set(used)|set(r['photos']),None,(),logo=False,look=1,good=1.2,plain=True);o=p and ring(im,n,p[0],y['ring'])
    except Exception as e: print('   behind:',type(e).__name__,str(e)[:120]);o=None
    return dict(r,imgs=[o]) if o else r
