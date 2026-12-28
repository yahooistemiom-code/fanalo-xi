# The posts of 27 Dec 2026. A clean photo (or two), the story in the words. Every number is counted from ESPN's own logs; what cannot be counted is not said.
import datetime
from concurrent.futures import ThreadPoolExecutor as T
from veri import season,teams,g,W,team_totals,games
from ortak import *
import soz as Z,duz,fikir as F
from fikir import now,day,date,NY,fresh
STARS=['LeBron James','Luka Doncic','Victor Wembanyama','Cooper Flagg','Kevin Durant','Stephen Curry','Nikola Jokic','Shai Gilgeous-Alexander','Jayson Tatum','Giannis Antetokounmpo','Anthony Edwards','Jalen Brunson','Jaylen Brown','Devin Booker','Donovan Mitchell','Cade Cunningham','Ja Morant','Tyrese Maxey','James Harden','Austin Reaves','Kawhi Leonard','Paul George','Jimmy Butler III','Kyrie Irving','Zion Williamson','Trae Young','LaMelo Ball','Jamal Murray','Karl-Anthony Towns','Joel Embiid']
fame=lambda n:STARS.index(n) if n in STARS else 99
def post(key,names,shots,text): return dict(key=key,players=names,photos=[s[1] for s in shots],imgs=[s[0] for s in shots],html='',text=text,faces=names)
def solo(key,n,used,text): r=duz.best(n,used);return r and post(key,[n],[r],text)
def logs():   # the games of every man who scores, for counting
    def f():
        S=[r['name'] for r in season() if r['ppg']>=15 and r['gp']>=3 and pid(r['name'])]
        with T(5) as p: G=dict(zip(S,p.map(played,S)))
        if len(S)<50 or any(not v for v in G.values()): raise Exception('a game log is missing')
        return G
    return once('logs',f)
def fark(a,rest,used):   # one man has more big games than the next men together
    G=logs()
    for q,w in((50,'50'),(40,'40'),(35,'35'),(30,'30')):
        C=sorted(((sum(x['pts']>=q for x in v),n) for n,v in G.items()),reverse=True);m,n=C[0];k=0;s=0
        while k<9 and s+C[k+1][0]<m: k+=1;s+=C[k][0]
        key='fark:%s:%s'%(w,n)
        if key in a or n in rest or m<5 or k<2 or C[k][0]<2 or not true(n): continue
        o=solo(key,n,used,Z.join('%s has %d %s-point games this season.'%(n,m,w),'The next %d players have %d COMBINED 🤯'%(k,s)))
        if o: yield o
def tek(a,rest,used):   # the only one in the league with this line
    S=[r for r in season() if r['gp']>=15];C=[]
    for r in S[:60]:
        for f in((1,1,1),(1,1,0),(1,0,1)):
            V=[int(r[x]) if y else 0 for x,y in zip(('ppg','rpg','apg'),f)]
            if V[0]<20 or (f[1] and V[1]<6) or (f[2] and V[2]<6): continue
            if sum(all(q[x]>=v for x,v in zip(('ppg','rpg','apg'),V)) for q in season() if q['gp']>=8)==1: C.append((-fame(r['name']),sum(f),r['name'],V))
    for _,_,n,V in sorted(C,reverse=True):
        key='tek:'+n;r=true(n)
        if key in a or n in rest or not r or not fresh(r) or any(v and int(r[x])!=v for x,v in zip(('ppg','rpg','apg'),V)): continue
        y=int((now().astimezone(NY).date()-F.birth(pid(n))).days//365.2425)
        o=solo(key,n,used,Z.join('%s is the ONLY player in the NBA averaging %s 🤯'%(n,Z_and(['%d+ %s'%(v,u) for v,u in zip(V,('points','rebounds','assists')) if v])),'He is %d years old.'%y if y<=21 or y>=36 else ''))
        if o: yield o
Z_and=lambda L:', '.join(L[:-1])+' and '+L[-1] if len(L)>1 else L[0]
def ikili(a,rest,used):   # two stars, the same stretch, close numbers: people decide themselves
    N=[n for n in STARS[:18] if n not in rest];R={n:true(n) for n in N};R={n:r for n,r in R.items() if r and r['gp']>=12 and fresh(r,5)};C=[]
    for i,n in enumerate(R):
        for m in list(R)[i+1:]:
            if R[n]['team']==R[m]['team']: continue
            for k in(10,0):
                A,B=[F.avg(R[q]['G'][:k] if k else R[q]['G']) for q in(n,m)]
                if min(A['pts'],B['pts'])<24: continue
                d=abs(A['pts']-B['pts'])
                if d<=2.5: C.append((fame(n)+fame(m)+d*1.5-(A['pts']+B['pts'])/8-(2 if k else 0),n,m,k,A,B))
    for _,n,m,k,A,B in sorted(C,key=lambda x:x[0])[:6]:
        key='ikili:%s:%s'%(n,m)
        if key in a or any(x.startswith('ikili:') and (n in x and m in x) for x in a): continue
        p=duz.best(n,used,ratio=.875,logo=False);z=p and duz.best(m,used,ratio=.875,logo=False)
        if not z: continue
        w='last 10 games' if k else 'season';l=lambda q,x:'%s: %.1f PTS | %.1f REB | %.1f AST'%(last(q),x['pts'],x['reb'],x['ast'])
        yield post(key,[n,m],[p,z],Z.join("Left is %s's %s.\nRight is %s's %s."%(n,w,m,w),l(n,A)+'\n'+l(m,B)))
def ogun(a,rest,used):   # years ago today: a monster night of a man who still plays in the same shirt
    t=now().astimezone(NY).date();C=[]
    def f(n):
        i=pid(n);o=[]
        if not i or n in rest: return o
        for y in range(t.year-12,t.year+1):
            s=y+1 if t.month>=9 else y
            if s>=(t.year+1 if t.month>=9 else t.year): continue
            try: d=g(W+'athletes/%s/gamelog?season=%d'%(i,s))
            except Exception: continue
            for q in d.get('seasonTypes',[]):
                if 'Regular' not in q['displayName']: continue
                for c in q['categories']:
                    for e in c.get('events',[]):
                        m=d['events'].get(e['eventId'])
                        if not m or day(m['gameDate'])!=t.replace(year=y) or (m.get('team') or {}).get('abbreviation')!=team(n): continue
                        v=dict(zip(d['names'],e['stats']));p,r,s_=[int(v[x]) for x in('points','totalRebounds','assists')]
                        if p>=45 or (p>=35 and r>=10 and s_>=10): o.append((p+r/2+s_/2,n,t.year-y,p,r,s_,(m.get('opponent') or {}).get('abbreviation'),m.get('gameResult')))
        return o
    with T(4) as p: C=sum(p.map(f,STARS[:22]),[])
    for _,n,y,p,r,s,op,res in sorted(C,reverse=True):
        key='ogun:%s:%s'%(n,t)
        if key in a: continue
        nick=(teams().get(op) or {}).get('nick')
        o=nick and solo(key,n,used,Z.join('%d year%s ago today, %s did this to the %s:'%(y,'s' if y>1 else '',n,nick),'%d PTS\n%d REB\n%d AST'%(p,r,s),'The %s %s.'%(teams()[team(n)]['nick'],'won' if res=='W' else 'still lost')))
        if o: yield o
def takim(a,rest,used):   # one man against a whole team
    for o in F.team_man(a,rest,used,plain=solo): yield o
def seri(a,rest,used):
    for o in F.streak(a,rest,used,plain=solo): yield o
def sicak(a,rest,used):   # five games on fire, told as a list
    for r in sorted(season()[:40],key=lambda r:fame(r['name'])):
        n=r['name'];key='sicak:'+n
        if n in rest or key in a or r['gp']<12 or fame(n)==99: continue
        q=true(n)
        if not q or not fresh(q,3): continue
        L=q['G'][:5];v=F.avg(L)
        if v['pts']<30 or v['pts']-q['ppg']<3: continue
        o=solo(key,n,used,Z.join('%s, last 5 games:'%n,'\n'.join('%d PTS | %d REB | %d AST'%(x['pts'],x['reb'],x['ast']) for x in L),'%.1f points a night 🔥'%v['pts']))
        if o: yield o
def sira(a,rest,used):   # the picture that tells itself: faces and a row of balls
    G=logs();q=40;C=sorted(((sum(x['pts']>=q for x in v),-fame(n),n) for n,v in G.items()),reverse=True);C=[(m,n) for m,_,n in C if m]
    if len(C)<6 or C[0][0]<5 or any(x.startswith('sira:') for x in a[:12] if isinstance(a,list)): return
    k=next((k for k in(7,6,5) if len(C)>k and C[k][0]<C[k-1][0]),0)   # men with the same number are never cut off
    if not k: return
    C=C[:k];w=max(m for m,_ in C);cell=min(76,690/w);b=lambda k:'<i style="width:%.0fpx;height:%.0fpx"></i>'%(cell-6,cell-6)*k
    rows=''.join('<div class="r"><div class="h" style="background:%s"><img src="https://a.espncdn.com/i/headshots/nba/players/full/%s.png"></div><div class="c"><div class="n">%s</div><div class="b">%s</div></div><div class="k">%d</div></div>'%(X.TEAM[team(n)][0],pid(n),X.e(last(n)),b(m),m) for m,n in C)
    svg="data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><circle cx='50' cy='50' r='47' fill='%23ee7a23'/><g fill='none' stroke='%231a1310' stroke-width='5'><circle cx='50' cy='50' r='46'/><path d='M50 4V96M4 50H96M18 17C40 38 40 62 18 83M82 17C60 38 60 62 82 83'/></g></svg>"
    css='body{background:#f4f1ea;color:#14110f}.t{position:absolute;left:60px;top:52px;font:900 118px/.86 S;letter-spacing:-.01em}.R{position:absolute;left:60px;right:60px;top:312px;bottom:52px;display:flex;flex-direction:column;justify-content:space-between}.r{zoom:%s;display:flex;align-items:center;gap:26px;height:150px}.h{width:150px;height:150px;border-radius:50%;overflow:hidden;flex:none;position:relative}.h img{position:absolute;height:142px;left:50%;bottom:-2px;transform:translateX(-50%)}.c{flex:1}.n{font:700 34px/1 L;margin-bottom:12px}.b{display:flex}.b i{background:url("'+svg+'") center/contain no-repeat;margin-right:6px;flex:none}.k{font:900 118px/1 S;width:104px;text-align:right}.m{position:absolute;right:60px;top:62px;width:84px;filter:brightness(0)}'
    css=css.replace('zoom:%s;','zoom:%.2f;'%(.88 if k==7 else 1));html=X.page('<style>%s</style><div class="t">40-POINT GAMES<br>THIS SEASON</div><div class="R">%s</div><img class="m" src="fanalo_white.png">'%(css,rows))
    M=[m for m,_ in C];top=next((k for k in(1,2,3) if M[k-1]>=1.8*M[k]),0)   # one, two or three men far above the rest
    if top: text=Z.join('%s %s playing a different game 😭'%(Z_and([n for _,n in C[:top]]),'is' if top==1 else 'are'),'Nobody else in the NBA has scored 40+ more than %s this season.'%({1:'once',2:'twice'}.get(M[top],'%d times'%M[top])))
    else: text='Most 40-point games in the NBA this season 🔥'
    yield dict(key='sira:40:%s'%day(now().isoformat()),players=[n for _,n in C[:max(1,top)]],photos=[],imgs=None,html=html,text=text,faces=[])
KINDS=dict(ogun=ogun,fark=fark,tek=tek,ikili=ikili,sicak=sicak,seri=seri,takim=takim,sira=sira)
def plan(avoid=(),rest=(),used=(),only=None):   # the kind that rested longest comes first; an anniversary never waits
    R=[];[R.append(x.split(':')[0]) for x in avoid if x.split(':')[0] in KINDS and x.split(':')[0] not in R]
    O=[only] if only else [k for k in KINDS if k not in R]+R[::-1]
    for k in O:
        if not only and R and k==R[0]: continue
        try: yield from KINDS[k](list(avoid),set(rest),used)
        except Exception as e: print(k,'failed:',type(e).__name__,e)
