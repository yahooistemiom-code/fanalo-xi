# Fanalo Hoops, cinema look: real arena photo, player in front of the number, light and depth.
CSS='''@font-face{font-family:B;src:url(BebasNeue-Regular.ttf)}@font-face{font-family:M;src:url(Montserrat.ttf);font-weight:100 900}
*{margin:0;padding:0;box-sizing:border-box}body{width:1080px;height:1350px;position:relative;overflow:hidden;background:#050609;color:#fff;font-family:M;font-weight:700}
.a{position:absolute}.f{position:absolute;inset:0}.n{font-family:B;font-weight:400;line-height:.8;white-space:nowrap}
.g{background:linear-gradient(170deg,#fff 30%,#c9d2e0 62%,#7f8ca3 100%);-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-stroke:0}
.s{font:700 24px/1 M;letter-spacing:5px;text-transform:uppercase}.m{color:rgba(255,255,255,.62)}.mark{position:absolute;right:52px;top:50px;width:62px;opacity:.95}
.grain{position:absolute;inset:0;background:url(grain.png);mix-blend-mode:overlay;opacity:.17}'''
def page(b,mark=''): return '<!doctype html><meta charset="utf-8"><style>%s</style>%s<img class="mark" style="%s" src="fanalo_white.png"><div class="grain"></div>'%(CSS,b,mark)
def bg(f,x,y,w,tint,dark,top=0,blur=5):   # the arena behind: same photo, softened, darkened, washed in team light
    m='-webkit-mask-image:linear-gradient(180deg,transparent %dpx,#000 %dpx)'%(max(0,-0),top) if top else ''
    return '<div class="f" style="overflow:hidden"><img class="a" src="%s.jpg" style="left:-300px;top:-200px;width:1900px;filter:blur(46px) brightness(%.2f)"><img class="a" src="%s.jpg" style="left:%dpx;top:%dpx;width:%dpx;filter:blur(%dpx) brightness(%.2f) contrast(1.1);%s"></div><div class="f" style="background:%s;mix-blend-mode:color;opacity:.72"></div>'%(f,dark*.8,f,x,y,w,blur,dark,'-webkit-mask-image:linear-gradient(180deg,%s),linear-gradient(90deg,%s);-webkit-mask-composite:source-in;mask-composite:intersect'%('transparent 0,#000 260px' if y>0 else '#000,#000',('transparent 0,#000 300px' if x>0 else '#000 0')+(',#000 calc(100% - 300px),transparent 100%' if x+w<1080 else ',#000 100%')),tint)
def cut(f,x,y,w,rim,flt=''): return '<img class="a" src="%s.png" style="left:%dpx;top:%dpx;width:%dpx;filter:contrast(1.06) saturate(1.05) %s drop-shadow(0 0 22px %s18) drop-shadow(0 18px 46px rgba(0,0,0,.6))">'%(f,x,y,w,flt,rim)
def glow(c,x,y,r,o): return '<div class="f" style="background:radial-gradient(circle %dpx at %dpx %dpx,%s,transparent 72%%);mix-blend-mode:screen;opacity:%s"></div>'%(r,x,y,c,o)
FLOOR='<div class="f" style="background:linear-gradient(180deg,transparent 58%,rgba(4,5,9,.9) 75%,#040509 88%)"></div>'
def num(t,x,y,size,sk=-9): return '<div class="a n g" style="left:%dpx;top:%dpx;font-size:%dpx;transform:skewX(%ddeg) scaleY(1.12);transform-origin:0 0;padding:.12em 40px 0 6px;filter:drop-shadow(0 12px 40px rgba(0,0,0,.45))">%s</div>'%(x,y,size,sk,t)
def row(L): return '<div style="display:flex;gap:58px;align-items:baseline">%s</div>'%''.join('<div style="white-space:nowrap"><span class="n" style="font-size:92px">%s</span><span class="s m" style="margin-left:12px;font-size:22px;letter-spacing:3px">%s</span></div>'%x for x in L)
def hero(f,geo,color,tint,number,nx,ny,ns,unit,name,L,dark=.55,top=0):
    x,y,w=geo
    return page(bg(f,x,y,w,tint,dark,top)+glow(color,600,430,820,.6)+num(number,nx,ny,ns)+cut(f,x,y,w,color)+FLOOR+'<div class="a" style="left:60px;right:60px;bottom:62px"><div class="s" style="color:%s">%s</div><div class="n" style="font-size:%dpx;margin:20px 0 26px">%s</div>%s</div>'%(color,unit,min(158,int(960/(len(name)*.4))),name,row(L)))
def versus(A,B,rows,sub,NA,NB):
    o='';P=((A,'polygon(0 0,56% 0,44% 100%,0 100%)'),(B,'polygon(56% 0,100% 0,100% 100%,44% 100%)'))
    for (f,geo,color,tint,gx),clip in P: o+='<div class="f" style="clip-path:%s">%s%s</div>'%(clip,bg(f,*geo,tint,.5,1),glow(color,gx,380,640,.6))
    for (f,geo,color,tint,gx),clip in P: o+=cut(f,*geo,color)
    o+='<div class="f" style="background:linear-gradient(180deg,transparent 34%,rgba(4,5,9,.93) 58%,#040509 72%)"></div>'
    t=''.join('<div style="display:grid;grid-template-columns:1fr 250px 1fr;align-items:center;height:112px;border-top:1px solid rgba(255,255,255,.15)"><div class="n" style="font-size:102px;color:%s">%s</div><div class="s m" style="text-align:center;font-size:21px;letter-spacing:4px">%s</div><div class="n" style="font-size:102px;text-align:right;color:%s">%s</div></div>'%('#fff' if a>=b else 'rgba(255,255,255,.4)',fa,l,'#fff' if b>=a else 'rgba(255,255,255,.4)',fb) for l,a,b,fa,fb in rows)
    n=lambda s,al:'<div class="n" style="font-size:%dpx;text-align:%s">%s</div>'%(min(124,int(400/(len(s)*.4))),al,s)
    return page(o+'<div class="a" style="left:60px;right:60px;bottom:52px"><div style="display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:26px">%s<div class="s" style="padding-bottom:22px;font-size:20px;letter-spacing:4px">%s</div>%s</div>%s</div>'%(n(NA,'left'),sub,n(NB,'right'),t))
def leaders(f,geo,color,tint,title,L):
    n0,v0=L[0];r='<div class="n" style="font-size:270px">%s</div><div class="n" style="font-size:%dpx;margin:26px 0 40px">%s</div>'%(v0,min(92,int(600/(len(n0)*.4))),n0.upper())
    r+=''.join('<div style="display:flex;align-items:baseline;gap:26px;padding:17px 0;border-top:1px solid rgba(255,255,255,.16)"><div class="n" style="font-size:80px;width:132px">%s</div><div class="s" style="font-size:25px;letter-spacing:2px;opacity:.8">%s</div></div>'%(v,n) for n,v in L[1:])
    return page(bg(f,*geo,tint,.62,0,3)+glow(color,760,420,700,.35)+cut(f,*geo,color)+'<div class="f" style="background:linear-gradient(90deg,rgba(4,5,9,.94) 0%%,rgba(4,5,9,.8) 42%%,transparent 70%%)"></div><div class="f" style="background:linear-gradient(180deg,transparent 50%%,rgba(4,5,9,.72) 100%%)"></div><div class="a" style="left:60px;bottom:62px;width:660px"><div class="s" style="margin-bottom:30px">%s</div>%s</div>'%(title,r))
def big(h):   # the headline as one or two giant lines: (lines, font size, height in px)
    W=h.upper().split();L=[' '.join(W)]
    if len(L[0])>8 and len(W)>1: L=min(([' '.join(W[:i]),' '.join(W[i:])] for i in range(1,len(W))),key=lambda q:max(map(len,q)))
    fs=min(600 if len(L)==1 else 350,int(930/(max(map(len,L))*.405)));return L,fs,int(fs*.7*1.12*len(L)+(len(L)-1)*fs*.1)
def room(h,two=False):   # where his head goes: over the foot of the headline, never over more of it
    top=int(74+big(h)[2]*(.8 if len(big(h)[0])>1 else .74));return (560,top,min(300,int(.36*(1190-top))),1010)
def news(f,geo,color,tint,head,label,name,small):
    L,fs,_=big(head);t=''.join('<div class="n g" style="font-size:%dpx;height:%dpx;line-height:%dpx;transform:skewX(-9deg) scaleY(1.12);transform-origin:0 0;padding:0 40px 0 6px;width:max-content;margin:0 auto">%s</div>'%(fs,int(fs*.884),int(fs*.78),q) for q in L)
    n=name.upper();b='<div class="a" style="left:60px;right:60px;bottom:58px"><div style="display:inline-block;background:%s;color:#07080c;font:800 27px/1 M;letter-spacing:3px;padding:13px 18px 12px;transform:skewX(-9deg)">%s</div><div class="n" style="font-size:%dpx;margin:26px 0 24px">%s</div><div style="font:600 34px/1.34 M;max-width:950px;color:rgba(255,255,255,.88)">%s</div></div>'%(color,label,min(150,int(960/(len(n)*.4))),n,small)
    return page(bg(f,*geo,tint,.6,1)+glow(color,560,430,860,.6)+'<div class="a" style="left:0;right:0;top:66px;filter:drop-shadow(0 12px 40px rgba(0,0,0,.45))">%s</div>'%t+cut(f,*geo,color)+'<div class="f" style="background:linear-gradient(180deg,transparent 50%,rgba(4,5,9,.88) 69%,#040509 82%)"></div>'+b,'top:auto;right:60px;bottom:330px')
