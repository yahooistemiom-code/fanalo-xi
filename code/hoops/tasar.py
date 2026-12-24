# Fanalo Hoops look (approved by the owner, 24 Dec 2026). Layers: calm dimmed photo > three-point line > player > team colour > words.
import html as _h
CSS='''@font-face{font-family:S;font-weight:900;src:url(BigShoulders-900.woff2)}@font-face{font-family:L;font-weight:600;src:url(Barlow-600.woff2)}@font-face{font-family:L;font-weight:700;src:url(Barlow-700.woff2)}
*{margin:0;padding:0;box-sizing:border-box}body{width:1080px;height:1350px;position:relative;overflow:hidden;background:#07080b;color:#fff;font-family:L;font-weight:700}.a{position:absolute}
.num{font-family:S;font-weight:900;line-height:.8;white-space:nowrap;letter-spacing:-.01em;filter:drop-shadow(0 6px 24px rgba(0,0,0,.35))}.lab{font:700 30px/1 L;letter-spacing:.14em;text-transform:uppercase;white-space:nowrap}
.grain{position:absolute;inset:0;background:url(grain.png);opacity:.08;mix-blend-mode:overlay;pointer-events:none}.mark{position:absolute;top:48px;width:66px;filter:drop-shadow(0 2px 10px rgba(0,0,0,.6))}'''
# fits every text, then measures the finished page: a picture that did not load, text outside the card or text on text -> data-bad
JS='''<script>Promise.all([document.fonts.ready,new Promise(r=>document.readyState=='complete'?r():addEventListener('load',r))]).then(()=>{document.querySelectorAll('[data-w]').forEach(e=>{e.style.fontSize='100px';e.style.fontSize=Math.min(+e.dataset.m,e.dataset.w*100/e.offsetWidth)+'px'});
const bad=[];document.querySelectorAll('img').forEach(i=>{if(!i.complete||!i.naturalWidth)bad.push('image '+i.getAttribute('src'))});for(const f of['900 20px S','700 20px L'])if(!document.fonts.check(f))bad.push('font '+f);
const T=[...document.querySelectorAll('.num,.lab')].filter(e=>!e.querySelector('.num,.lab')&&e.textContent.trim()&&!e.dataset.free).map(e=>{const r=document.createRange();r.selectNodeContents(e);const b=r.getBoundingClientRect(),f=parseFloat(getComputedStyle(e).fontSize),m=(b.top+b.bottom)/2;return{t:e.textContent,l:b.left,r:b.right,a:m-f*.36,b:m+f*.36,f}});
T.forEach(x=>{if(x.l<28||x.r>1052||x.b>1322||x.a<700)bad.push('outside '+x.t);if(x.f<20)bad.push('tiny '+x.t)});
T.forEach((x,i)=>T.slice(i+1).forEach(y=>{if(x.l<y.r-2&&y.l<x.r-2&&x.a<y.b-1&&y.a<x.b-1)bad.push('overlap '+x.t+' / '+y.t)}));
document.body.dataset.bad=JSON.stringify(bad);document.body.dataset.ok='1'})</script>'''
W='#fff';GOLD='#ffc72c';SOFT='rgba(255,255,255,.72)';RED=('#b3061c','#2b0207')
TEAM=dict(ATL=('#a3122a','#3d0510'),BOS=('#007a33','#00290f'),BKN=('#262a31','#0a0b0e'),CHA=('#00606f','#00222b'),CHI=('#a80f2b','#38030d'),CLE=('#7a0f30','#2b0310'),DAL=('#00438f','#001a3d'),DEN=('#12305f','#060f20'),DET=('#1d428a','#0a1736'),GS=('#17408b','#071a40'),HOU=('#9c0c2f','#3f0312'),IND=('#0c2a55','#051226'),LAC=('#1c3f94','#0a1330'),LAL=('#4a2280','#190a30'),MEM=('#33507f','#0e1830'),MIA=('#8a0029','#2e000d'),MIL=('#0b5132','#03200f'),MIN=('#1c4a78','#081a2e'),NO=('#0c2f57','#051326'),NY=('#0a4fa0','#04214a'),OKC=('#0069a8','#00263f'),ORL=('#0a55b0','#03214a'),PHI=('#00498a','#001c3a'),PHX=('#3b1d82','#15082f'),POR=('#a3121c','#360307'),SAC=('#4d2680','#1a0b2e'),SA=('#23272e','#0a0b0e'),TOR=('#a50d2c','#38030e'),UTAH=('#3f0f78','#14042a'),WSH=('#0b2b57','#041024'))
e=lambda t:_h.escape(str(t),quote=False)
def fit(t,w,m,c=W): return '<div class="num" data-w="%d" data-m="%d" style="width:max-content;color:%s">%s</div>'%(w,m,c,e(t))
N=lambda t,s,c=W,st='':'<div class="num" style="font-size:%dpx;color:%s;%s">%s</div>'%(s,c,st,e(t))
L=lambda t,s=29,c=W,st='':'<div class="lab" style="font-size:%dpx;color:%s;%s">%s</div>'%(s,c,st,e(t))
row=lambda y,inner,gap=0:'<div class="a" style="left:0;right:0;top:%dpx;display:flex;justify-content:center;align-items:center;gap:%dpx">%s</div>'%(y,gap,inner)
def small(t,s,room,sp): return min(s,int(room/max(1,len(str(t)))/(.60+sp)))   # a long line gets smaller letters
def label(t,y=925,c='rgba(255,255,255,.92)',size=30): return '<div class="a" style="left:0;right:0;top:%dpx;display:flex;justify-content:center;align-items:center;gap:22px;color:%s"><i style="width:54px;height:3px;background:currentColor;opacity:.55"></i><span class="lab" style="font-size:%dpx">%s</span><i style="width:54px;height:3px;background:currentColor;opacity:.55"></i></div>'%(y,c,small(t,size,800,.14),e(t))
def under(t,b=52,s=29,c='rgba(255,255,255,.84)'): return '<div class="a lab" style="left:0;right:0;bottom:%dpx;text-align:center;font-size:%dpx;letter-spacing:.09em;color:%s">%s</div>'%(b,small(t,s,960,.09),c,e(t))
def nums(X,size,y=1000,g=26,lab=29):
    w=992/len(X);size=min([size]+[int((w-40)/(max(1,len(str(v))-.55*str(v).count('.')-.55*str(v).count('-'))*.50)) for v,_,_ in X]);lab=min([lab]+[small(l,lab,w-24,.14) for _,l,_ in X])
    return '<div class="a" style="left:44px;right:44px;top:%dpx;display:flex">'%y+''.join('<div style="flex:1 1 0;min-width:0;display:flex;flex-direction:column;align-items:center;%s">%s%s</div>'%('box-shadow:-2px 0 0 rgba(255,255,255,.22);' if i else '',N(v,size,c),L(l,lab,c,'margin-top:%dpx'%g)) for i,(v,l,c) in enumerate(X))+'</div>'
def lines(X,y=1000,w=960,gap=20): return '<div class="a" style="left:0;right:0;top:%dpx;display:flex;flex-direction:column;align-items:center;gap:%dpx">'%(y,gap)+''.join(fit(t,w,m,c) for t,m,c in X)+'</div>'
def logo(t,s=205,o=1):   # same visual weight for every crest: wide ones may grow a little
    return '<img src="logo/%s.png" style="width:%dpx;height:%dpx;object-fit:contain;filter:%sdrop-shadow(0 4px 14px rgba(0,0,0,.45));opacity:%s">'%(t,s,s,'drop-shadow(0 0 2px rgba(255,255,255,.8)) ' if s>=150 else '',o)
def tag(t,c='#c30a22',y=842,s=112): return '<div class="a" style="left:0;right:0;top:%dpx;display:flex;justify-content:center;align-items:center"><i class="a" style="left:0;right:0;height:5px;background:linear-gradient(90deg,transparent,#fff 20%%,#fff 80%%,transparent)"></i><div class="num" style="position:relative;background:#fff;color:%s;font-size:%dpx;padding:.12em .28em .1em;letter-spacing:.01em">%s</div></div>'%(y,c,s,e(t))
def court(o=.9): return '<svg class="a" style="left:0;top:0" width="1080" height="1350"><defs><linearGradient id="q" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="%s"/><stop offset="1" stop-color="#fff" stop-opacity=".12"/></linearGradient></defs><circle cx="540" cy="1375" r="640" fill="none" stroke="url(#q)" stroke-width="5"/></svg>'%o
FLOOR='<svg class="a" style="left:0;top:0" width="1080" height="1350" fill="none" stroke="#fff" stroke-opacity=".055" stroke-width="4"><circle cx="540" cy="1375" r="640"/><path d="M330 1350V1040H750V1350"/><circle cx="540" cy="1040" r="150"/></svg>'
def back(q,cx=540):   # the calm background always fills the card; the empty place he left is where he stands again
    s=max(1080/q['w'],1000/q['h'])*1.04;w=q['w']*s;x=min(0,max(1080-w,cx-q['cx']*s))
    return '<img class="a" src="%s-bg.jpg" style="left:%.1fpx;top:%.1fpx;width:%.1fpx">'%(q['key'],x,-.02*q['h']*s,w)
def man(q,at,st=''): x,y,s=at;return '<img class="a" src="%s.png" style="left:%.1fpx;top:%.1fpx;width:%.1fpx;%s">'%(q['key'],x,y,q['w']*s,st)
def tint(c,o=.55): return '<div class="a" style="inset:0;background:%s;mix-blend-mode:color;opacity:%s"></div><div class="a" style="inset:0;background:radial-gradient(620px 560px at 50%% 27%%,%s55,transparent 75%%);mix-blend-mode:screen"></div><div class="a" style="inset:0;background:radial-gradient(900px 760px at 50%% 30%%,transparent 35%%,rgba(0,0,0,.5))"></div>'%(c,o,c)
def dark(): return '<div class="a" style="inset:0;mix-blend-mode:multiply;background:linear-gradient(180deg,#fff 600px,#77777c 940px)"></div>'
def fade(c,d): return dark()+'<div class="a" style="inset:0;background:linear-gradient(180deg,transparent 690px,%s 940px,%s 1350px)"></div>'%(c,d)
def fade2(a,b): return dark()+'<div class="a" style="inset:0;background:linear-gradient(90deg,%s 36%%,%s 64%%);-webkit-mask-image:linear-gradient(180deg,transparent 690px,#000 940px)"></div><div class="a" style="inset:0;background:linear-gradient(180deg,transparent 1000px,rgba(0,0,0,.45))"></div>'%(a,b)
def mark(side='left'): return '<img class="mark" src="fanalo_white.png" style="%s:52px">'%side
def page(b): return '<!doctype html><meta charset="utf-8"><style>%s</style><body>%s%s'%(CSS,b,JS)
def card(q,at,col,text,mid='',t=.6,side='left',ln=.9): return page(back(q,at[0]+q['cx']*at[2])+tint(col[0],t)+court(ln)+mid+man(q,at)+fade(*col)+FLOOR+text+'<div class="grain"></div>'+mark(side))
def half(m,b,c): return '<div class="a" style="inset:0;-webkit-mask-image:linear-gradient(80deg,%s)"><div class="a" style="inset:0;background:#0a0a0c"></div>%s%s</div>'%(m,b,tint(c,.8))
def duo(q1,a1,c1,q2,a2,c2,text,first=1,side='left'):   # two men; `first` stands in front
    rgb=lambda c:[int(c[i:i+2],16) for i in(1,3,5)]
    if sum((x-y)**2 for x,y in zip(rgb(c1),rgb(c2)))<58**2: c2='#101319'   # two teams in the same colour: the second side goes dark
    m=[man(q2,a2),man(q1,a1)] if first==1 else [man(q1,a1),man(q2,a2)]
    return page(half('#000 42%,transparent 58%',back(q1,270),c1)+half('transparent 42%,#000 58%',back(q2,810),c2)+court()+''.join(m)+fade2(c1,c2)+FLOOR+text+'<div class="grain"></div>'+mark(side))
def ring(q,cx=775,cy=345,D=440,share=.42,bg='radial-gradient(circle at 50% 35%,#2b63b8,#0a1c44)',up=.16):   # football rule: head about 40% of the ring, shoulders seen, head comes out over the ring
    s=share*D/q['hh'];x=cx-q['cx']*s;y=cy-D/2-up*D-q['top']*s;h=D/2;a,b,hw=cx-x,cy-y,.8*share*D
    return '<div class="a" style="left:%.0fpx;top:%.0fpx;width:%.0fpx;height:%.0fpx;border-radius:50%%;background:%s;box-shadow:0 0 0 7px #fff,8px 18px 50px 8px rgba(0,0,0,.6)"></div>'%(cx-h,cy-h,D,D,bg)+man(q,(x,y,s),"clip-path:path('M%.0f %.0fA%.0f %.0f 0 0 1 %.0f %.0fA%.0f %.0f 0 0 1 %.0f %.0fZM%.0f -90H%.0fV%.0fH%.0fZ')"%(a-h,b,h,h,a+h,b,h,h,a-h,b,a-hw,a+hw,b-.2*D,a-hw))
def ring_ok(q,D=440,share=.42,up=.16):   # his body must reach the bottom of the ring
    s=share*D/q['hh'];return s<1.6 and (q['bot']-q['top'])*s>=(1+up)*D-4 and not(q['cl'] and (q['cx']-q['left'])*s<.5*D) and not(q['cr'] and (q['right']-q['cx'])*s<.5*D)
ARROW='<svg width="96" height="60" viewBox="0 0 96 60" fill="none" stroke="#fff" stroke-width="11"><path d="M0 30H84M58 6L84 30L58 54"/></svg>'
DASH='<div style="width:26px;height:9px;background:#fff;opacity:.6"></div>'
BAR='<i style="width:2px;height:%dpx;background:rgba(255,255,255,.3)"></i>'
# --- words of each card ---
def t_final(a,b,sa,sb,la,lb):   # three wide figures (107-104) get a little less room than two
    big=max(len(str(sa)),len(str(sb)))>2;w,g,l=(484,14,164) if big else (440,20,200);em=lambda v:sum(.36 if ch=='1' else .5 for ch in str(v));z=min(225,int((w-g-l-6)/max(em(sa),em(sb))))
    c=lambda x:'<div style="width:%dpx;display:flex;justify-content:center;align-items:center;gap:%dpx">%s</div>'%(w,g,x)
    return label('Final',922)+row(980,c(logo(a,l)+N(sa,z,GOLD))+DASH+c(N(sb,z)+logo(b,l)),12)+row(1238,'<div style="width:490px;text-align:center">%s</div>%s<div style="width:490px;text-align:center">%s</div>'%(L(la,small(la,31,460,.14)),BAR%44,L(lb,small(lb,31,460,.14))))
def t_night(title,pts,two,foot): r=lambda v,l:'<div style="display:flex;align-items:flex-end;gap:16px">%s%s</div>'%(N(v,124),L(l,34));return label(title,915)+row(975,'<div style="display:flex;align-items:flex-end;gap:20px">%s<div style="padding-bottom:6px">%s</div></div>%s<div style="display:flex;flex-direction:column;gap:40px">%s</div>'%(N(pts,320,GOLD),L('Points',36,GOLD),BAR%240,''.join(r(v,l) for v,l in two)),46)+under(foot)
def t_vs(title,a,b,foot,size=245): return label(title)+nums([a,b],size,1003)+(under(foot) if foot else '')
def t_game(when,a,ra,b,rb,foot):   # a,b: team nicknames, both in the same letter size
    z=min(160,int(440/max(1,max(len(a),len(b)))/.50));z=min(z,160)
    return label(when,915)+nums([(a,ra,W),(b,rb,W)],z,1000+(160-z)//3,30,48)+under(foot,52,31,GOLD)
def t_three(title,X,foot): return label(title)+nums(X,195,1015)+under(foot)
def t_big(title,v,foot): return label(title,905)+lines([(v,285,GOLD)],972)+under(foot,48,31)
def t_ring(a,b,foot): return lines([(a,150,W),(b,150,GOLD)],985)+under(foot,56)
def t_break(h1,h2,foot,word='BREAKING'): return tag(word)+lines([(h1,175,W)]+([(h2,116,GOLD)] if h2 else []),1002 if h2 else 1040,960,26)+(under(foot) if foot else '')
def t_trade(name,a,b,foot,c):   # a,b: team nicknames
    z=min(92,int(800/max(1,len(a)+len(b))/.50));return tag('TRADE',c)+lines([(name,185,W)],1000,960)+row(1163,N(a,z,SOFT)+ARROW+N(b,z,GOLD),30)+(under(foot,52,28) if foot else '')
def t_streak(team,k,opps): 
    n=len(opps);s=min(96,int((980-12*(n-1))/n));return label(team,895)+row(948,N(k,240,GOLD)+'<div style="display:flex;flex-direction:column;gap:20px">%s%s</div>'%(N('STRAIGHT',100),N('WINS',100)),34)+row(1172,''.join(logo(t,s) for t in opps),12)+under('Beaten in this run',46,24,'rgba(255,255,255,.7)')
