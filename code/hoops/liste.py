# The ranking picture (27 Dec 2026, second design): one real game photo fills the card, his number stands behind his head, the others follow in one clean row.
import io,base64,numpy as np,cv2
from PIL import Image
import tasar as X
SHORT={'Shai Gilgeous-Alexander':'SGA','Karl-Anthony Towns':'Towns','Giannis Antetokounmpo':'Giannis'}
BRIGHT=dict(ATL='#ff3d4f',BOS='#17c964',BKN='#ffffff',CHA='#19c3d6',CHI='#ff3347',CLE='#ffb81c',DAL='#2f8dff',DEN='#ffc627',DET='#ff3b52',GS='#ffc72c',HOU='#ff3150',IND='#ffc633',LAC='#ff3b52',LAL='#fdb927',MEM='#7fb2ff',MIA='#ff4a5c',MIL='#efe3c2',MIN='#7be34b',NO='#e6b866',NY='#ff7a1a',OKC='#ff7a3d',ORL='#2f9bff',PHI='#ff3b4e',PHX='#ff8a1f',POR='#ff3a45',SAC='#a678ff',SA='#ffffff',TOR='#ff3347',UTAH='#ffe14d',WSH='#ff3b52')
def layers(im,name):   # the finished clean photo -> (photo, him alone, his face), or None when he cannot be cut out cleanly
    from yerlesim import matte
    from yuz import faces,is_him
    im=im.convert('RGB').resize((1440,1800),Image.LANCZOS);A=np.asarray(im);F=[f for f in faces(A[...,::-1].copy()) if is_him(f[2],name)]
    if len(F)!=1: print('   %d faces are his'%len(F));return
    x,y,w,h=[float(v) for v in F[0][0]];m=matte(A);n,L,S,_=cv2.connectedComponentsWithStats((m>40).astype('u1'));l=L[int(y+h/2),int(x+w/2)]
    if not l or S[l][4]<.12*m.size: print('   he does not come off the ground cleanly');return
    m=np.where(L==l,m,0).astype('u1');edge=((m>40)&(m<215)).sum()/max(1,(m>=215).sum())
    if edge>.06: print('   soft edges %.3f'%edge);return
    a=im.copy();a.putalpha(Image.fromarray(m));u=[]
    for i,f,q in((im,'JPEG',dict(quality=92)),(a,'WEBP',dict(quality=92))): b=io.BytesIO();i.save(b,f,**q);u.append('data:image/%s;base64,%s'%(f.lower(),base64.b64encode(b.getvalue()).decode()))
    return u[0],u[1],(x/1440,y/1800,w/1440,h/1800),m
INK={0:(.040,.467),1:(.030,.234),2:(.040,.461),3:(.030,.464),4:(.030,.501),5:(.040,.475),6:(.040,.466),7:(.020,.455),8:(.038,.463),9:(.033,.459)}   # where the ink of each figure begins and ends (share of the letter size), measured in the font; .8 high
def place(m,M,face):   # a number with two figures: every figure must be SEEN beside his head (Derin, 1 Jan 2027: of Doncic's 11 one figure stood behind his head) -> [(figure, left, top, size)] or None
    M=cv2.resize(M,(1080,1350),interpolation=cv2.INTER_AREA)>100;x,y,w,h=[v*s for v,s in zip(face,(1080,1350,1080,1350))];D=[int(c) for c in str(m)];best=None
    if len(D)!=2: return None
    def seen(l,r,t,z):   # (the upper part, all of it down to the words) that no part of him covers
        b=t+.8*z;up=M[int(t):int(t+.48*z),int(l):int(r)];al=M[int(t):int(min(b,850)),int(l):int(r)];return 1-up.mean(),1-al.mean()
    for z in range(900,500,-20):
        W=[(INK[d][1]-INK[d][0])*z for d in D]
        for t in range(70,int(max(90,y+.2*h)),15):
            hair=np.where(M[t:int(y+.5*h),int(max(0,x-.8*w)):int(x+1.8*w)].any(0))[0]
            if not len(hair): continue
            L=max(0,x-.8*w)+hair[0];R=max(0,x-.8*w)+hair[-1];g=.045*z;edge=150 if t<135 else 44
            for kind,P in(('two',(L+.06*W[0]-W[0],R-.06*W[1])),('right',(R+.01*z,R+.01*z+W[0]+g)),('left',(L-.01*z-W[1]-g-W[0],L-.01*z-W[1]))):
                if P[0]<edge or P[1]+W[1]>1036: continue
                S=[seen(p,p+v,t,z) for p,v in zip(P,W)]
                if min(s[0] for s in S)<.84 or min(s[1] for s in S)<.6: continue
                q=z/900+.5*min(s[1] for s in S)+.25*(kind=='two')-.3*abs(t-max(110,y-60))/300
                if best is None or q>best[0]: best=(q,[(d,p-INK[d][0]*z,t-.175*z,z) for d,p in zip(D,P)],kind,[round(float(s[1]),2) for s in S])
    print('   number %d:'%m,'%s, size %d, seen %s'%(best[2],best[1][0][3],best[3]) if best else 'has no place beside his head');return best and best[1]
def page(rows,pic,man,face,M=None,title='40-POINT GAMES',alone=True):
    """rows: (number, full name, last name, team, headshot); pic: the photo (4:5); man: the same photo without its ground; face: (x,y,w,h) as shares of the photo"""
    m,name,last,t,_=rows[0];a=BRIGHT[t];c,d=X.TEAM[t];R=rows[1:7];n=len(R);x,y,w,h=[v*s for v,s in zip(face,(1080,1350,1080,1350))];mid=x+w/2
    z=900 if m>9 else 880;Y=max(110,y-150)-.2*z   # the box is taller than the figures, so their round tops are never cut
    spots=[(m,'right:20px' if mid<560 else 'left:20px',Y,z)] if m<10 else [(d,'left:%.0fpx'%l,t,s) for d,l,t,s in place(m,M,face)]
    num=''.join('<div style="position:absolute;%s;top:%.0fpx;font-family:S;font-weight:900;font-size:%dpx;line-height:1.2;color:%s;white-space:nowrap;-webkit-mask-image:linear-gradient(180deg,#000 60%%,rgba(0,0,0,.25) 86%%)">%d</div>'%(l,t,s,a,d) for d,l,t,s in spots)
    g=14;tw=(1080-2*46-g*(6-1))/6;left=46 if n==6 else (1080-n*tw-(n-1)*g)/2;T=''
    for i,(k,nm,ls,tm,shot) in enumerate(R):
        T+='<div style="position:absolute;left:%.1fpx;top:1064px;width:%.1fpx"><div style="position:relative;height:150px;border-radius:18px;overflow:hidden;background:linear-gradient(160deg,%s,%s);box-shadow:inset 0 0 0 2px rgba(255,255,255,.14)"><img src="%s" style="position:absolute;bottom:0;left:50%%;height:146px;transform:translateX(-50%%)"></div><div style="text-align:center;font:900 82px/.8 S;margin-top:15px;color:#fff">%d</div><div style="text-align:center;font:700 25px/1 L;margin-top:10px;color:rgba(255,255,255,.78);white-space:nowrap">%s</div></div>'%(left+i*(tw+g),tw,X.TEAM[tm][0],X.TEAM[tm][1],shot,k,X.e(SHORT.get(nm,ls)))
    head=('%s LEADS THE NBA IN'%name if alone else 'THE NBA THIS SEASON: MOST').upper()
    words='<div style="position:absolute;left:46px;right:46px;top:858px;display:flex;justify-content:center"><div class="lab" style="font-size:%dpx;letter-spacing:.13em;color:%s">%s</div></div><div style="position:absolute;left:0;right:0;top:905px;display:flex;justify-content:center">%s</div>'%(X.small(head,31,960,.13),a,X.e(head),X.fit(title,988,176))
    shade='<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(5,5,9,.10) 0,transparent 200px,transparent 560px,rgba(5,5,9,.62) 800px,rgba(5,5,9,.93) 960px,rgba(5,5,9,.97) 1350px)"></div><div style="position:absolute;inset:0;background:linear-gradient(180deg,transparent 820px,%s 1350px);opacity:.38"></div>'%c
    return '<!doctype html><meta charset="utf-8"><style>%s</style><body><img src="%s" style="position:absolute;inset:0;width:1080px;height:1350px"><div style="position:absolute;inset:0;background:rgba(5,5,9,.30)"></div>%s<img src="%s" style="position:absolute;inset:0;width:1080px;height:1350px">%s%s%s<div class="grain" style="opacity:.05"></div><img class="mark" src="fanalo_white.png" style="left:54px;top:52px;width:74px;filter:none">%s'%(X.CSS,pic,num,man,shade,words,T,X.JS)
