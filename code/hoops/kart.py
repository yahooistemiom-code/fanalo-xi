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
NEWS_CSS="""<style>@font-face{font-family:S;font-weight:900;src:url(BigShoulders-900.woff2)}@font-face{font-family:L;font-weight:600;src:url(Barlow-600.woff2)}
.h{font-family:S;font-weight:900;white-space:nowrap;width:max-content;line-height:.9;padding:.03em 0}.grain{z-index:1}.top{z-index:2}</style>"""
# every giant line is measured in the browser and sized to the card, so no letter is ever cut or runs out
FIT="""<script>document.fonts.ready.then(()=>document.querySelectorAll('[data-w]').forEach(e=>{e.style.fontSize='100px';e.style.fontSize=Math.min(+e.dataset.m,e.dataset.w*100/e.offsetWidth)+'px'}))</script>"""
def lines(h,n=14):
    W=h.upper().split();L=[' '.join(W)]
    if len(L[0])>n and len(W)>1: L=min(([' '.join(W[:i]),' '.join(W[i:])] for i in range(1,len(W))),key=lambda q:max(map(len,q)))
    return L
def bright(c):   # team colour for giant words on black: lightened until it reads well
    v=[int(c[i:i+2],16)/255 for i in (1,3,5)];lum=lambda v:sum(k*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for k,x in zip((.2126,.7152,.0722),v))
    while lum(v)<.21: v=[x+(1-x)*.06 for x in v]
    return '#%02x%02x%02x'%tuple(round(x*255) for x in v)
def room(h): return (540,96,350 if len(lines(h))==1 else 320,1000)   # his head: large, high, clear of every word
def news(f,geo,color,tint,head,label,name,small):   # the photo, his face clean, then the news as one sentence: NAME / WHAT HAPPENED
    L=lines(head);one=len(L)==1;color=bright(color)
    t='<div class="h" data-w="960" data-m="%d">%s</div>'%(190 if one else 150,name.upper())+''.join('<div class="h" data-w="960" data-m="%d" style="color:%s">%s</div>'%(290 if one else 180,color,q) for q in L)
    dark='<div class="f" style="background:linear-gradient(180deg,rgba(4,5,9,.35) 0,transparent 16%,transparent 40%,rgba(4,5,9,.72) 58%,rgba(4,5,9,.95) 72%,#040509 84%)"></div><div class="f" style="background:radial-gradient(900px 330px at 540px 1400px,'+color+',transparent);opacity:.42"></div><div class="a" style="left:0;right:0;bottom:0;height:12px;background:'+color+'"></div>'
    return page(NEWS_CSS+bg(f,*geo,tint,.92,1).replace('opacity:.72','opacity:.3')+glow(color,540,430,820,.22)+cut(f,*geo,color)+dark+'<div class="a top h" style="left:52px;top:50px;font-size:46px;letter-spacing:2px;line-height:1;background:%s;color:#07080c;padding:10px 20px 11px">%s</div><div class="a top" style="left:60px;right:60px;bottom:66px;display:flex;flex-direction:column;align-items:center">%s<div style="font:600 38px/1.28 L;color:rgba(255,255,255,.92);text-align:center;max-width:940px;text-wrap:balance;margin-top:20px">%s</div></div>'%(color,label,t,small)+FIT)
