# Number cards. Every number is counted from ESPN's tables and checked against the player's own game log. No AI, nothing guessed.
import datetime
from zoneinfo import ZoneInfo
from veri import season,team_totals,teams,games,birth,avg
from ortak import *
import soz as Z
NY=ZoneInfo('America/New_York')
now=lambda:datetime.datetime.now(datetime.timezone.utc)
day=lambda z:datetime.datetime.fromisoformat(z.replace('Z','+00:00')).astimezone(NY).date()
date=lambda d:d.strftime('%B ')+str(d.day)
def fresh(r,d=6): return (now().astimezone(NY).date()-day(r['G'][0]['date'])).days<=d   # he is playing these days
def team_man(a,rest,used,plain=None):   # one man against a whole team
    T=team_totals();C=[]
    for s,lab,w in(('blk','blocks',3),('stl','steals',3),('th','threes',2)):
        for r in sorted(season(),key=lambda r:-r[s])[:4]:
            L=sorted([(T[t][s],t) for t in T if t!=r['team'] and T[t][s]<=r[s]+2 and T[t]['gp']>=r['gp']-3],reverse=True)
            if L: C.append((w*10+len(L)*4+r[s]/20,s,lab,r['name'],L))
    for _,s,lab,n,L in sorted(C,key=lambda x:-x[0]):
        k='team:%s:%s'%(s,n)
        if k in a or k.replace('team:','takim:') in a or n in rest: continue
        r=true(n);v,t=L[0]
        if not r or r[s]!=int(row_(n)[s]) or not fresh(r): continue
        p=not plain and one(n,used)
        if not p and not plain: continue
        I=teams()[t];w={'blk':'blocks','stl':'steals','th':'made threes'}[s];m=int(r[s])
        h=p and X.card(p[0],p[1],X.TEAM[r['team']],X.t_vs(lab.capitalize()+' this season',(m,last(n),X.W),(v,'Entire %s team'%I['nick'],'#b794ff'),''),side=side(*p[:2]))
        first='%s has %s %s than the ENTIRE %s roster this season 🤯'%(n,'more',w,I['full']) if m>v else '%s is only %d behind the ENTIRE %s roster in %s this season 🤯'%(n,v-m,I['full'],w) if m<v else '%s has as many %s as the ENTIRE %s roster this season 🤯'%(n,w,I['full'])
        more=[teams()[x]['nick'] for q,x in L[1:] if q<m]
        tx=Z.join(first,'%d for him. %d for all of them.'%(m,v),'He also has more than the %s.'%(' and the '.join(more[:2])) if more else '')
        o=plain(k.replace('team:','takim:'),n,used,tx) if plain else out(k,[n],[p[2]],h,tx,[n])
        if o: yield o
def age(a,rest,used):   # an old star still above a younger one
    S=[r for r in season()[:45] if r['gp']>=12];C=[(r['age']-q['age']+(8 if q['ppg']>=25 else 0)-abs(r['ppg']-q['ppg'])*2,r['name'],q['name']) for r in S for q in S if r['age'] and q['age'] and r['age']>=35 and r['age']-q['age']>=6 and q['ppg']>=22 and .3<=r['ppg']-q['ppg']<=3 and r['team']!=q['team']]
    for _,n,m in sorted(C,reverse=True)[:8]:
        k='age:%s:%s'%(n,m)
        if any(x.startswith('age:%s:'%n) for x in a) or n in rest or m in rest: continue
        r,q=true(n),true(m)
        if not(r and q and fresh(r) and fresh(q) and round(r['ppg'],1)>round(q['ppg'],1)): continue
        P=two(n,m,used)
        if not P: continue
        p,z=P;up=sum(x['pts']/x['gp']>r['ppg']+1e-6 for x in season() if x['gp']>=8 and x['name']!=n);by=(now().astimezone(NY).date()-birth(pid(n))).days//365.2425;ay=(now().astimezone(NY).date()-birth(pid(m))).days//365.2425
        h=X.duo(p[0],p[1],X.TEAM[r['team']][0],z[0],z[1],X.TEAM[q['team']][0],X.t_vs('Points per game',('%.1f'%r['ppg'],'%s, age %d'%(last(n),by),X.GOLD),('%.1f'%q['ppg'],'%s, age %d'%(last(m),ay),X.W),''))
        yield out(k,[n,m],[p[2],z[2]],h,Z.join('%s is %d years old and still outscoring %s 🤯'%(n,by,m),'Only %d players in the NBA are averaging more than him.'%up if 1<up<=15 else 'Nobody in the NBA is averaging more.' if not up else ''),[n,m])
def three(a,rest,used):   # a line nobody else in the league has
    S=[r for r in season() if r['gp']>=15];f=int;C=[]
    for r in S[:60]:
        F=[f(r[x]) for x in('ppg','rpg','apg')]
        if F[0]<20 or F[1]<4 or F[2]<4: continue
        n=sum(all(q[x]>=v for x,v in zip(('ppg','rpg','apg'),F)) for q in season() if q['gp']>=8)
        if n==1: C.append((r['ppg']+(8 if r['age']<=21 or r['age']>=36 else 0),r['name'],F))
    for _,n,F in sorted(C,key=lambda x:-x[0]):
        k='three:'+n
        if k in a or n in rest: continue
        r=true(n)
        if not r or not fresh(r) or [int(r[x]) for x in('ppg','rpg','apg')]!=F: continue
        p=one(n,used)
        if not p: continue
        y=int((now().astimezone(NY).date()-birth(pid(n))).days//365.2425)
        h=X.card(p[0],p[1],X.TEAM[r['team']],X.t_three('%s, %d years old'%(n,y) if y<=22 or y>=35 else n,[('%.1f'%r['ppg'],'Points',X.W),('%.1f'%r['rpg'],'Rebounds',X.W),('%.1f'%r['apg'],'Assists',X.W)],'Per game this season'),side=side(*p[:2]))
        w=Z.table().get(r['team']) or {}
        yield out(k,[n],[p[2]],h,Z.join('%s is the ONLY player in the NBA averaging %d+ points, %d+ rebounds and %d+ assists 🤯'%(n,*F),'He is %d years old.'%y if y<=22 or y>=35 else 'The %s are %s-%s.'%(teams()[r['team']]['nick'],w['wins'],w['losses']) if w and int(w['wins'])>int(w['losses']) else ''),[n])
def hot(a,rest,used):   # five games on fire
    C=[]
    for r in season()[:40]:
        if r['name'] in rest or 'hot:'+r['name'] in a or r['gp']<12: continue
        G=played(r['name']);v=sum(x['pts'] for x in G[:5])/5
        if v>=29 and v-r['ppg']>=3.5: C.append((v+2*(v-r['ppg']),r['name']))
    for _,n in sorted(C,reverse=True):
        r=true(n)
        if not r or not fresh(r,3): continue
        p=one(n,used)
        if not p: continue
        G=r['G'];v=avg(G[:5]);t=teams()[r['team']];w=v['w'];top=max(x['pts'] for x in G[:5])
        h=X.card(p[0],p[1],X.TEAM[r['team']],X.t_three(n+', last 5 games',[('%.1f'%v['pts'],'Points',X.W),('%.1f'%v['reb'],'Rebounds',X.W),('%.1f'%v['ast'],'Assists',X.W)],'Season average: %.1f points'%r['ppg']),side=side(*p[:2]))
        yield out('hot:'+n,[n],[p[2]],h,Z.join('%s is averaging %.1f POINTS over his last 5 games 🔥'%(n,v['pts']),'His best night in that run: %d.'%top,'The %s went %d-%d.'%(t['nick'],w,5-w) if w>=3 else ''),[n])
def born(a,rest,used):   # the ring: how long the old star had been here when the young one was born
    S=[r for r in season() if r['gp']>=8];O=[r for r in S if r['age'] and r['age']>=36 and r['debut'] and r['debut']<=2009 and r['ppg']>=12];C=[]
    for q in [q for q in S if q['age'] and q['age']<=21 and q['ppg']>=15]:
        b=birth(pid(q['name']));s=b.year if (b.month,b.day)>=(11,3) else b.year-1 if (b.month,b.day)<=(4,10) else None   # only births inside a season
        for r in O:
            if s and r['debut']<=s and r['team']!=q['team']: C.append((s-r['debut']+q['ppg']/4+r['ppg']/6,r['name'],q['name'],s-r['debut']+1,b))
    for _,n,m,y,b in sorted(C,reverse=True):
        k='born:%s:%s'%(n,m)
        if any(x.startswith('born:') and x.endswith(':'+m) for x in a) or n in rest or m in rest: continue
        p=pick(n,((395,190,232),(395,196,208),(395,202,186)),used);z=p and pick(m,(),used,test=X.ring_ok)
        if not z: continue
        c=X.TEAM[team(n)];d=X.TEAM[team(m)]
        h=X.card(p[0],p[1],c,X.t_ring('%s WAS IN %s'%(last(n).upper(),'YEAR %d'%y if y>1 else 'HIS ROOKIE YEAR'),'WHEN %s WAS BORN'%last(m).upper(),'%s was born on %s, %d'%(last(m),date(b),b.year)),mid=X.ring(z[0],bg='radial-gradient(circle at 50%% 35%%,%s,%s)'%d if d!=c else 'radial-gradient(circle at 50% 35%,#4a4f5c,#14161c)'))
        t=(now().astimezone(NY).date()-birth(pid(n))).days//365.2425;u=(now().astimezone(NY).date()-b).days//365.2425
        yield out(k,[n,m],[p[2],z[1]],h,Z.join('%s and %s are playing in the same NBA 🤯'%(n,m),'%s is %d. %s is %d.'%(last(n),t,last(m),u)),[n,m])
def streak(a,rest,used,plain=None):   # a team that does not lose
    T=Z.table();C=sorted(((Z.streak(T[t]),t) for t in T),reverse=True)
    for k,t in C:
        if k<7: break
        if any(x.startswith(('streak:%s:'%t,'seri:%s:'%t)) for x in a): continue
        I=teams()[t];G=[x for x in games(I['id']) if not x['cup']];R=[]
        for x in G[::-1]:
            if not x['won']: lost=x;break
            R.append(x)
        else: lost=None
        w=sum(x['won'] for x in G)
        if len(R)!=k or str(w)!=T[t]['wins'] or str(len(G)-w)!=T[t]['losses']: print('streak differs',t,k,len(R));continue
        if (now().astimezone(NY).date()-day(R[0]['date'])).days>3: continue
        d=lost and day(lost['date']);tx=Z.join('The %s have won %d STRAIGHT 🔥'%(I['nick'],k),'Their last loss was on %s.'%date(d) if d else 'They have not lost yet.','They are %s-%s now.'%(T[t]['wins'],T[t]['losses']))
        M=[r for r in season() if r['team']==t and r['name'] not in rest][:4]
        if plain:
            o=next((o for o in(plain('seri:%s:%d'%(t,k),r['name'],used,tx) for r in M) if o),None)
            if o: yield o
            continue
        for r in M:
            p=one(r['name'],used)
            if p: break
        else: continue
        O=[x['opp'] for x in R[::-1]][-10:]
        h=X.card(p[0],p[1],X.TEAM[t],X.t_streak(I['full'],k,O).replace('Beaten in this run','Beaten in this run' if k<=10 else 'The last 10 they beat'),side=side(*p[:2]))
        yield out('streak:%s:%d'%(t,k),[r['name']],[p[2]],h,tx,[r['name']])
KINDS=dict(streak=streak,team=team_man,age=age,three=three,hot=hot,born=born)
def number(avoid=(),rest=(),used=(),only=None):   # avoid: keys already shown, newest first. The kind that rested longest comes first.
    R=[];[R.append(x.split(':')[0]) for x in avoid if x.split(':')[0] in KINDS and x.split(':')[0] not in R]
    O=[only] if only else [k for k in KINDS if k not in R]+R[::-1]
    for k in O:
        if not only and R and k==R[0]: continue
        try: yield from KINDS[k](set(avoid),set(rest),used)
        except Exception as e: print(k,'failed:',type(e).__name__,e)
