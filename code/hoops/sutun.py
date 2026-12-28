# The one drawn picture (27 Dec 2026): every man stands in his own column, one floor for every game. The higher, the more. Readable without a word.
import tasar as X
SHORT={'Shai Gilgeous-Alexander':'SGA','Karl-Anthony Towns':'TOWNS','Giannis Antetokounmpo':'GIANNIS'}
def heroes(M):   # how many men stand far above the rest; without such a group the first man, or the men who share the first place
    k=next((k for k in(1,2,3) if len(M)>k and M[k-1]>=1.8*M[k]),0);return k or M.count(M[0])
def page(rows,title=('40+','POINT','GAMES'),foot='THIS SEASON'):   # rows: (number, name, short last name, team, headshot, cut-out or None)
    M=[r[0] for r in rows];n=len(rows);k=heroes(M);ww={1:300,2:236,3:196}[k];w2=(1080-k*ww)/(n-k);u=min(850/M[0],575/M[k]);H='';x=0
    for i,(m,name,last,t,shot,q) in enumerate(rows):
        w=ww if i<k else w2;h=m*u;c,d=X.TEAM[t];y=1350-h;hero=i<k;b=''
        if hero and q:   # a real game photo: his body fills the column, his head comes out of it
            s=.44*w/q['fw'];left=w/2-q['cx']*s;up=q['hh']*s*1.02;iw=q['w']*s;ih=q['h']*s
            pic=lambda extra:'<img src="%s.png" style="position:absolute;left:%.1fpx;top:%.1fpx;width:%.1fpx;%s">'%(q['key'],left,-q['top']*s,iw,extra)
            body=w*1.5;b='<div style="position:absolute;left:0;top:%.1fpx;width:%.1fpx;height:%.1fpx;overflow:hidden;-webkit-mask-image:linear-gradient(180deg,#000 %.0f%%,transparent)">%s</div>'%(-up,w,up+body*.62,70,pic(''));ny=body*.62-10
        else:
            z=w*(1.36 if not hero else 1.3);b='<div style="position:absolute;left:0;top:%.1fpx;width:%.1fpx;height:%.1fpx;overflow:hidden"><img src="%s" style="position:absolute;bottom:0;left:50%%;width:%.1fpx;transform:translateX(-50%%)"></div>'%(-z*.731+1,w,z*.731,shot,z);ny=w*.16
        floors=''.join('<i style="position:absolute;left:0;right:0;top:%.1fpx;height:3px;background:linear-gradient(90deg,rgba(0,0,0,.34),rgba(0,0,0,.2))"></i><i style="position:absolute;left:0;right:0;top:%.1fpx;height:2px;background:rgba(255,255,255,.13)"></i>'%(j*u-1,j*u+2) for j in range(1,m))
        num=w*(.92 if hero else .98)*(.86 if m>9 else 1)
        H+='<div style="position:absolute;left:%.1fpx;top:%.1fpx;width:%.1fpx;height:%.1fpx"><div style="position:absolute;inset:0;background:linear-gradient(180deg,%s,%s)">%s<i style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(255,255,255,.13),transparent 14%%,transparent 80%%,rgba(0,0,0,.26))"></i></div>%s<div class="num" data-free="1" style="position:absolute;left:0;right:0;top:%.0fpx;text-align:center;font-size:%.0fpx;line-height:.8">%d</div><div style="position:absolute;left:0;right:0;top:%.0fpx;display:flex;justify-content:center"><div class="num" data-w="%d" data-m="%d" data-free="1">%s</div></div></div>'%(x,y,w,h,c,d,floors,b,ny,num,m,ny+num*.8+(16 if hero else 12),w*.84,60 if hero else 38,X.e(SHORT.get(name,last).upper()))
        x+=w
    W=1080-k*ww-92;size=min(236,W/(.494*max(len(l) for l in title)))
    T='<div style="position:absolute;right:46px;top:%.0fpx;text-align:right;font:900 %.0fpx/.83 S;letter-spacing:-.012em;color:#14110f">%s</div><div style="position:absolute;right:50px;top:%.0fpx;font:700 33px/1 L;letter-spacing:.17em;color:#14110f">%s</div>'%(158,size,'<br>'.join(X.e(l).replace('+','<span style="color:#ee6b1f">+</span>') for l in title),158+size*.83*len(title)+26,X.e(foot))
    court='<svg style="position:absolute;left:0;top:0" width="1080" height="1350" fill="none" stroke="#14110f" stroke-opacity=".07" stroke-width="5"><circle cx="0" cy="250" r="250"/><circle cx="0" cy="250" r="470"/></svg>'
    return '<!doctype html><meta charset="utf-8"><style>%s</style><body style="background:#f4eee3">%s%s%s<div class="grain" style="opacity:.05"></div><img src="fanalo_white.png" style="position:absolute;right:50px;top:50px;width:74px;filter:brightness(0)">%s'%(X.CSS,court,T,H,X.JS)
