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
        o=solo(key,n,used,Z.join('%s has %d games with %s+ points this season.'%(n,m,w),'The next %d players have %d COMBINED 🤯'%(k,s)))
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
# widths of the letters in X's own font (measured 28 Dec 2026, 1000 = the letter size), so that the second column stands straight under its photo
CW=dict(zip(' 0123456789.-ABCDEFGHIJKLMNOPQRSTUVWXYZ:\'',(226,663,448,589,594,641,601,604,524,610,604,270,458,672,655,690,724,572,531,735,738,270,397,663,534,871,733,770,618,770,646,632,599,718,644,933,643,613,575,270,223)))
SHORT={'Shai Gilgeous-Alexander':'SHAI','Giannis Antetokounmpo':'GIANNIS','Karl-Anthony Towns':'TOWNS','Cade Cunningham':'CADE'}
def two(head,n,m,A,B):   # as the big accounts write it: two columns, the left one for the left photo
    import unicodedata as U
    nm=lambda q:SHORT.get(q) or U.normalize('NFD',last(q)).encode('ascii','ignore').decode().upper();w=lambda t:sum(CW.get(c,650) for c in t)
    L,R=[[nm(q)+':']+['%.1f %s'%(x[f],u) for f,u in(('pts','PPG'),('reb','RPG'),('ast','APG'))] for q,x in((n,A),(m,B))]
    c=max(max(map(w,L))+1500,9500)   # where the second column starts
    return Z.join(head+' 🔥','\n'.join(l+' '*round((c-w(l))/CW[' '])+r for l,r in zip(L,R)))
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
        yield post(key,[n,m],[p,z],two('LAST 10 GAMES' if k else 'THIS SEASON',n,m,A,B))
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
    import arka
    for o in F.streak(a,rest,used,plain=solo):   # the story is the club: its emblem stands behind him
        o['imgs']=[arka.logo((o['imgs'][0],(o.get('photos') or [''])[0]),o['players'][0],o['key'].split(':')[1])[0]];yield o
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
def sira(a,rest,used):   # the ranking picture: the first man's real photo, his number behind his head, the others in one row
    import liste
    G=logs();td=lambda x:sum(x[k]>=10 for k in('pts','reb','ast'))>=3
    B=[('40',lambda x:x['pts']>=40,'40-POINT GAMES'),('td',td,'TRIPLE-DOUBLES')]
    if any(x.startswith('sira:') for x in a[:12]): return   # about once a week
    old=next((x.split(':')[1] for x in a if x.startswith('sira:')),'')
    for w,f,title in sorted(B,key=lambda b:b[0]==old):
        C=sorted(((sum(map(f,v)),-fame(n),n) for n,v in G.items()),reverse=True);C=[(m,n) for m,_,n in C if m]
        if len(C)<6 or C[0][0]<5 or C[0][1] in rest: continue
        k=next((k for k in(7,6,5) if len(C)>k and C[k][0]<C[k-1][0]),0)   # men with the same number are never cut off
        if not k: continue
        C=C[:k];M=[m for m,_ in C];n=C[0][1];l=p=None
        for p in duz.best(n,used,ratio=.8001,look=4,logo=False,every=True) or []:   # a photo that cannot be cut out cleanly must not cost the whole post
            l=liste.layers(p[0],n)
            if l and (M[0]<10 or liste.place(M[0],l[3],l[2])): break
            print('   no clean cut-out or no room for the number:',p[1]);l=None
        if not l: continue
        alone=M[0]>M[1];one_='%s has scored 40+ in %d games this season.'%(n,M[0]) if w=='40' else '%s has %d triple-doubles this season.'%(n,M[0])
        if alone and M[0]>=1.8*M[1]: text=Z.join(one_,'Nobody else in the NBA has more than %d 🤯'%M[1])
        elif alone and M[1]>=1.8*M[2]: text=Z.join(one_,'%s is right behind with %d. Nobody else has more than %d 🤯'%(C[1][1],M[1],M[2]))
        else: text='Most %s in the NBA this season 🔥'%title.lower()
        P=[(m,q,last(q),team(q),'https://a.espncdn.com/i/headshots/nba/players/full/%s.png'%pid(q)) for m,q in C]
        yield dict(key='sira:%s:%s'%(w,day(now().isoformat())),players=[n],photos=[p[1]],imgs=None,html=liste.page(P,*l,title,alone),text=text,faces=[],heroes=[n])
HOLD=set()   # kinds that wait for the owner's yes (the ranking picture got it on 27 Dec 2026)
KINDS=dict(ogun=ogun,fark=fark,tek=tek,ikili=ikili,sicak=sicak,seri=seri,takim=takim,sira=sira)
STAT='🚨 %s: '%''.join(chr(0x1D5D4+ord(c)-65) for c in 'STAT')   # the label Derin asked for on 28 Dec 2026, bold as on FC; only where one counted number is the story
def plan(avoid=(),rest=(),used=(),only=None):   # the kind that rested longest comes first; an anniversary never waits
    R=[];[R.append(x.split(':')[0]) for x in avoid if x.split(':')[0] in KINDS and x.split(':')[0] not in R]
    O=[only] if only else [k for k in KINDS if k not in R]+R[::-1]
    for k in O:
        if not only and (k in HOLD or (R and k==R[0])): continue
        try:
            for o in KINDS[k](list(avoid),set(rest),used): yield {**o,'text':STAT+o['text']} if k in('fark','tek','takim','seri') else o
        except Exception as e: print(k,'failed:',type(e).__name__,e)
