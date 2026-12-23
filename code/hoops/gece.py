# Hoops, the three game-day cards: star of the night, final score, tonight's game. ESPN free data only, no AI.
import os,json,datetime
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor as T
from veri import g,get,S
import kart as K, kart_sec as Q, soz as Z
D=os.environ.get('HOOPS_DATA') or os.path.dirname(os.path.abspath(__file__));NY=ZoneInfo('America/New_York')
def board(day): return g(S+'v2/sports/basketball/nba/scoreboard?dates='+day.strftime('%Y%m%d')).get('events',[])
def logo(t):
    p=D+'/cache/logo-%s.png'%t['abbreviation']
    if not os.path.exists(p): open(p,'wb').write(get('https://a.espncdn.com/i/teamlogos/nba/500/%s.png'%t['abbreviation'].lower()))
    return 'logo-%s.png'%t['abbreviation']
def since(name):   # his first game in this shirt
    i=[r[0] for r in json.load(open(D+'/kadro.json')) if r[1]==name];G=Q.log(i[0]) if i else []
    for x in G:
        if x['team']!=G[0]['team']: break
        Q.SINCE[name]=x['date'][:10].replace('-','')
    if len({x['team'] for x in G})<2: Q.SINCE[name]='0'
def game(e):   # finished game -> teams, score, every player's line
    c=e['competitions'][0]['competitors'];d=g(S+'v2/sports/basketball/nba/summary?event='+e['id']);o=[]
    for b in d['boxscore']['players']:
        st=b['statistics'][0];k=st['keys']
        for a in st['athletes']:
            if not a.get('stats'): continue
            v=dict(zip(k,a['stats']));f=lambda x:int(v.get(x) or 0)
            o.append(dict(name=a['athlete']['displayName'],team=b['team']['abbreviation'],pts=f('points'),reb=f('rebounds'),ast=f('assists'),stl=f('steals'),blk=f('blocks'),fg=[int(q or 0) for q in (v.get('fieldGoalsMade-fieldGoalsAttempted') or '0-0').split('-')]))
    for p in o: p['s']=p['pts']+1.1*p['reb']+1.4*p['ast']+2*(p['stl']+p['blk'])
    W=next(t for t in c if t.get('winner'));L=next(t for t in c if t is not W)
    return dict(id=e['id'],date=e['date'],w=W,l=L,P=sorted(o,key=lambda p:-p['s']))
def finals(day,only=None):   # only: the id of the game that just ended
    E=[e for e in board(day) if e['status']['type'].get('completed') and (not only or e['id']==only)]
    with T(4) as p: return list(p.map(game,E))
FADE='<div class="f" style="background:linear-gradient(180deg,rgba(4,5,9,.35) 0,transparent 16%%,transparent 36%%,rgba(4,5,9,.74) %d%%,#040509 %d%%)"></div>'
tag=lambda t,c:'<div class="a n" style="left:52px;top:50px;font-size:46px;letter-spacing:2px;line-height:1;background:%s;color:#07080c;padding:10px 20px 11px;z-index:2">%s</div>'%(c,t)
def scene(f,geo,color,tint): return K.bg(f,*geo,tint,.85,1).replace('opacity:.72','opacity:.35')+K.glow(color,540,430,820,.25)+K.cut(f,*geo,color)
def side(t,score,win,right=0):
    a='<img src="%s" style="height:104px;width:104px;object-fit:contain">'%logo(t['team']);b='<div class="n" style="font-size:118px;color:%s">%s</div>'%('#fff' if win else 'rgba(255,255,255,.45)',score)
    return '<div style="display:flex;align-items:center;gap:22px">%s</div>'%(b+a if right else a+b)
told=lambda i,avoid:any(a.endswith(':'+i) for a in avoid)   # one card per game
def when(d): return 'TONIGHT' if datetime.datetime.fromisoformat(d.replace('Z','+00:00')).astimezone(NY).hour>=17 else 'TODAY'
def night(day,avoid=(),rest=(),only=None):   # the best line of the night, if there is a sure photo of him
    F=finals(day,only);t=Q.load()[1];C=sorted(((p,G) for G in F for p in G['P'] if p['pts']>=25 or p['s']>=50),key=lambda x:-x[0]['s'])
    for p,G in C[:12]:
        n=p['name'];k='night:%s:%s'%(n,G['id'])
        if n in rest or told(G['id'],avoid): continue
        since(n);r=Q.pick(n,(540,96,330,960)) or Q.pick(n,(540,120,260,900))
        print('night',n,p['pts'],p['reb'],p['ast'],r and r[0])
        if not r: continue
        c,tint,_=Q.light(*t[p['team']]);c=K.bright(c);w,l=G['w'],G['l']
        X=[(p[q],q) for q in('reb','ast','stl','blk')];X=sorted([x for x in X if x[0]],key=lambda x:-x[0]*{'reb':1,'ast':1.2,'stl':2,'blk':2}[x[1]])[:2]
        ex=''.join('<span class="n" style="font-size:150px;text-align:right">%d</span><span class="s" style="font-size:40px;letter-spacing:3px;opacity:.75">%s</span>'%x for x in X)
        b=scene(r[0],r[1],c,tint)+FADE%(56,76)+tag(when(G['date']),c)+'''<div class="a" style="left:60px;right:60px;bottom:54px"><div class="n" data-w="960" data-m="150" style="width:max-content">%s</div>
<div style="display:flex;align-items:flex-end;justify-content:space-between;margin:38px 0 34px"><div style="display:flex;align-items:flex-end;gap:22px"><div class="n" style="font-size:350px;line-height:.8;color:%s">%d</div><div class="n" style="font-size:92px;color:%s">PTS</div></div><div style="display:grid;grid-template-columns:auto auto;align-items:baseline;gap:18px 18px">%s</div></div>
<div style="display:flex;align-items:center;justify-content:space-between;border-top:2px solid rgba(255,255,255,.18);padding-top:22px">%s<div class="s m" style="font-size:30px">Final</div>%s</div></div>'''%(Q.plain(n).upper(),c,p['pts'],c,ex,side(w,w['score'],1),side(l,l['score'],0,1))
        won=p['team']==w['team']['abbreviation'];o=(l if won else w)['team']['name']
        i=next((r[0] for r in json.load(open(D+'/kadro.json')) if r[1]==n),None);me=w if won else l;return k,[n],K.page(b),Z.night(k,Q.plain(n),p,Z.with_game(Q.log(i) if i else [],p,G['date'],won),i,won,o,me['team']['name'],Z.after(me['team']['id'],G['id'],won,Z.table().get(p['team'])),when(G['date']))
def final(day,avoid=(),rest=(),only=None):   # the biggest game of the night: score first
    F=finals(day,only);t=Q.load()[1]
    rec=lambda x:int((x.get('records') or [{'summary':'0-0'}])[0]['summary'].split('-')[0])
    for G in sorted(F,key=lambda G:-(rec(G['w'])+rec(G['l'])-abs(int(G['w']['score'])-int(G['l']['score']))*.4)):
        w,l=G['w'],G['l'];k='final:'+G['id'];A=w['team']['abbreviation']
        if told(G['id'],avoid): continue
        best=lambda a:[p for p in G['P'] if p['team']==a]
        for p in best(A)[:4]:
            if p['name'] in rest: continue
            since(p['name']);r=Q.pick(p['name'],(540,80,290,900)) or Q.pick(p['name'],(540,110,240,860));print('final',A,p['name'],p['pts'],r and r[0])
            if r: break
        else: continue
        c,tint,_=Q.light(*t[A]);c=K.bright(c);q=best(l['team']['abbreviation'])[0]
        col=lambda T_,sc,win:'<div style="flex:1;display:flex;flex-direction:column;align-items:center"><img src="%s" style="height:150px;width:150px;object-fit:contain;margin-bottom:16px;filter:drop-shadow(0 0 26px rgba(0,0,0,.9))"><div class="n" style="font-size:330px;line-height:.82;color:%s">%s</div><div class="n" data-w="440" data-m="76" style="width:max-content;margin-top:26px;color:%s">%s</div></div>'%(logo(T_['team']),c if win else 'rgba(255,255,255,.5)',sc,'#fff' if win else 'rgba(255,255,255,.6)',T_['team']['name'].upper())
        ln=lambda p:'%s <span style="color:#fff">%d PTS</span>'%(Q.last(p['name']),p['pts'])
        b=scene(r[0],r[1],c,tint)+FADE%(50,63)+tag('FINAL',c)+'<div class="a" style="left:40px;right:40px;bottom:50px"><div style="display:flex;align-items:flex-end">%s%s</div><div class="s" style="display:flex;margin-top:30px;padding-top:26px;border-top:2px solid rgba(255,255,255,.18);font-size:32px;letter-spacing:2px;color:rgba(255,255,255,.65)"><div style="flex:1;text-align:center">%s</div><div style="flex:1;text-align:center">%s</div></div></div>'%(col(w,w['score'],1),col(l,l['score'],0),ln(p),ln(q))
        return k,[p['name']],K.page(b),Z.final(k,(w['team']['name'],A),(l['team']['name'],l['team']['abbreviation']),int(w['score']),int(l['score']),*[max(((Q.plain(x['name']),x['pts']) for x in best(a)),key=lambda x:x[1]) for a in(A,l['team']['abbreviation'])],{x['team']['abbreviation']:Z.after(x['team']['id'],G['id'],x is w,T0.get(x['team']['abbreviation'])) for T0 in[Z.table()] for x in(w,l)})
def tonight(day,avoid=(),rest=()):   # two stars with a sure photo each, and nobody who is out
    E=[e for e in board(day) if e['status']['type']['state']=='pre'];c,t=Q.load();_,A=Q.ideas(c)
    out={i['athlete']['displayName'] for x in g(S+'v2/sports/basketball/nba/injuries')['injuries'] for i in x['injuries'] if i['status']!='Active'}
    O=[]
    for e in E:
        H=e['competitions'][0]['competitors'];M=[[n for n in A if A[n][0]==x['team']['abbreviation'] and n not in out and n not in rest] for x in H]
        for a in M[0]:
            for b in M[1]: O.append((A[a][1]['pts']+A[b][1]['pts'],e,H,a,b))
    for sc,e,H,a,b in sorted(O,key=lambda x:-x[0]):
        k='tonight:'+e['id']
        if k in avoid: continue
        ra=Q.pick(a,(275,150,235,900));rb=ra and Q.pick(b,(805,150,235,900));print('tonight',a,b,ra and ra[0],rb and rb[0])
        if not rb: continue
        ca,cb=Q.light(*t[A[a][0]]),Q.light(*t[A[b][0]])
        if abs(ca[2]-cb[2])<.09 or ca[0]==cb[0]: cb=('#E8ECF4','#4A5262',0)
        h=''
        P=((ra,ca,265,'polygon(0 0,50% 0,50% 100%,0 100%)'),(rb,cb,815,'polygon(50% 0,100% 0,100% 100%,50% 100%)'))
        for r,x,gx,cl in P: h+='<div class="f" style="clip-path:%s">%s%s%s</div>'%(cl,K.bg(r[0],*r[1],x[1],.6,1),K.glow(x[0],gx,400,620,.6),K.cut(r[0],*r[1],x[0]))
        tm=datetime.datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(NY).strftime('%-I:%M %p ET')
        cl=lambda x,n,s,al:'<div style="width:450px;display:flex;flex-direction:column;align-items:center"><img src="%s" style="height:170px;width:170px;object-fit:contain;margin-bottom:14px"><div class="n" data-w="440" data-m="150" style="width:max-content">%s</div><div class="s" style="font-size:32px;letter-spacing:2px;margin-top:16px;color:rgba(255,255,255,.7);white-space:nowrap">%s <span style="color:#fff">%.1f PPG</span></div></div>'%(logo(x['team']),x['team']['name'].upper(),Q.last(n),A[n][1]['pts'])
        h+='<div class="a" style="left:538px;top:0;width:4px;height:800px;background:linear-gradient(180deg,rgba(255,255,255,.7),transparent)"></div>'+FADE%(58,74)+tag('TONIGHT','#fff')
        h+='<div class="a" style="left:60px;right:60px;bottom:52px"><div style="display:flex;justify-content:space-between;align-items:flex-end">%s%s</div><div class="n" style="font-size:112px;text-align:center;margin-top:34px;padding-top:28px;border-top:2px solid rgba(255,255,255,.18)">%s</div></div>'%(cl(H[0],a,0,0),cl(H[1],b,0,0),tm)
        return k,[a,b],K.page(h),Z.tonight(k,Q.plain(a),Q.plain(b),A[a][2],A[b][2],Q.last(a),Q.last(b),H[0]['team']['name'],H[1]['team']['name'],tm)
