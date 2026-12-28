# Hoops, game cards: final score, star of the night, a career milestone, tonight's big game. ESPN free data only, no AI.
import os,json,datetime
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor as T
from veri import g,W,S,career,season,teams
from ortak import *
import soz as Z,duz
NY=ZoneInfo('America/New_York')
def board(day): return g(S+'v2/sports/basketball/nba/scoreboard?dates='+day.strftime('%Y%m%d')).get('events',[])
def game(e):   # finished game -> teams, score, every player's line
    c=e['competitions'][0]['competitors'];d=g(S+'v2/sports/basketball/nba/summary?event='+e['id']);o=[]
    for b in d['boxscore']['players']:
        st=b['statistics'][0];k=st['keys']
        for a in st['athletes']:
            if not a.get('stats'): continue
            v=dict(zip(k,a['stats']));f=lambda x:int(v.get(x) or 0)
            o.append(dict(name=a['athlete']['displayName'],team=b['team']['abbreviation'],pts=f('points'),reb=f('rebounds'),ast=f('assists'),stl=f('steals'),blk=f('blocks'),fg=[int(q or 0) for q in (v.get('fieldGoalsMade-fieldGoalsAttempted') or '0-0').split('-')]))
    for p in o: p['s']=p['pts']+1.1*p['reb']+1.4*p['ast']+2*(p['stl']+p['blk'])
    for t in c:   # the box score must add up to the final score
        a=t['team']['abbreviation'];q=sum(p['pts'] for p in o if p['team']==a)
        if q!=int(t['score']): raise Exception('box score of %s adds up to %d, not %s'%(a,q,t['score']))
    W=next(t for t in c if t.get('winner'));L=next(t for t in c if t is not W)
    return dict(id=e['id'],date=e['date'],w=W,l=L,P=sorted(o,key=lambda p:-p['s']))
def settled(e):   # right after the whistle the box score can lag behind the final score: wait for it
    import time
    for k in range(7):
        try: return game(e)
        except Exception as x:
            if k==6: raise
            print('waiting:',x);time.sleep(30)
def finals(day,only=None):   # only: the id of the game that just ended
    E=[e for e in board(day) if e['status']['type'].get('completed') and (not only or e['id']==only)]
    with T(4) as p: return list(p.map(settled,E))
told=lambda i,avoid:any(a.endswith(':'+i) for a in avoid)   # one card per game
def when(d): return 'Tonight' if datetime.datetime.fromisoformat(d.replace('Z','+00:00')).astimezone(NY).hour>=17 else 'Today'
A_=lambda t:t['team']['abbreviation']
def words(p,G,won,w,l):   # caption of a big night
    n=p['name'];i=pid(n);me,op=(w,l) if won else (l,w)
    return lambda k:Z.night(k,n,p,Z.with_game(played(n),p,G['date'],won),i,won,op['team']['name'],me['team']['name'],Z.after(me['team']['id'],G['id'],won,Z.table().get(p['team'])),when(G['date']).upper())
def night(day,avoid=(),rest=(),used=(),only=None):   # the best line of the night, if there is a sure photo of him
    F=finals(day,only);C=sorted(((p,G) for G in F for p in G['P'] if p['pts']>=25 or p['s']>=50),key=lambda x:-x[0]['s'])
    for p,G in C[:8]:
        n=p['name'];k='night:%s:%s'%(n,G['id'])
        if n in rest or told(G['id'],avoid): continue
        w,l=G['w'],G['l'];won=p['team']==A_(w);r=duz.best(n,used)
        if r: yield dict(key=k,players=[n],photos=[r[1]],imgs=[r[0]],html='',text=words(p,G,won,w,l)(k),faces=[n])
        continue   # since 27 Dec 2026 a clean photo, no card
        q=sorted([(p[a],b) for a,b in(('reb','Rebounds'),('ast','Assists'),('stl','Steals'),('blk','Blocks')) if p[a]],key=lambda x:-x[0]*{'Rebounds':1,'Assists':1.2,'Steals':2,'Blocks':2}[x[1]])[:2]
        q=[(a,b if a>1 else b[:-1]) for a,b in q]
        yield out(k,[n],[r[2]],X.card(r[0],r[1],X.TEAM[p['team']],X.t_night('%s %s'%(n,when(G['date']).lower()),p['pts'],q,'Final: %s %s, %s %s'%(w['team']['name'],w['score'],l['team']['name'],l['score'])),side=side(*r[:2])),words(p,G,won,w,l)(k),[n])
def final(day,avoid=(),rest=(),used=(),only=None):   # the biggest game of the night: score first
    rec=lambda x:int((x.get('records') or [{'summary':'0-0'}])[0]['summary'].split('-')[0])
    for G in sorted(finals(day,only),key=lambda G:-(rec(G['w'])+rec(G['l'])-abs(int(G['w']['score'])-int(G['l']['score']))*.4)):
        w,l=G['w'],G['l'];k='final:'+G['id'];a,b=A_(w),A_(l);best=lambda t:[p for p in G['P'] if p['team']==t]
        if told(G['id'],avoid): continue
        for p in sorted(best(a)[:5],key=lambda p:-p['pts'])[:3]:
            r=one(p['name'],used)
            if r: break
        else: continue
        top=lambda t:max(best(t),key=lambda p:p['pts']);q=top(b);T0=Z.table();ln=lambda p:'%s %d pts'%(last(p['name']),p['pts'])
        text=Z.final(k,(w['team']['name'],a),(l['team']['name'],b),int(w['score']),int(l['score']),*[(top(t)['name'],top(t)['pts']) for t in(a,b)],{A_(x):Z.after(x['team']['id'],G['id'],x is w,T0.get(A_(x))) for x in(w,l)})
        yield out(k,[p['name']],[r[2]],X.card(r[0],r[1],X.TEAM[a],X.t_final(a,b,w['score'],l['score'],ln(p),ln(q)),side=side(*r[:2])),text,[p['name']])
def mile(day,avoid=(),rest=(),used=(),only=None):   # someone passed a round career number in a game that has just ended
    old={r['name']:r for r in season() if r['debut'] and r['debut']<=2016 and r['ppg']>=9}
    for G in finals(day,only):
        for p in G['P']:
            n=p['name']
            if n not in old or not p['pts']: continue
            H=Z.with_game(played(n),p,G['date'],p['team']==A_(G['w']))
            try: b,cur=career(pid(n))
            except Exception as e: print('career:',n,e);continue
            s=sum(x['pts'] for x in H);now=b+s
            step=1000 if now>=20000 else 5000;m=now//step*step
            if m<10000 or now-p['pts']>=m: continue
            if cur not in(s,s-p['pts']): print('career numbers differ:',n,cur,s);continue   # ESPN's own season total must agree, with or without this game
            k='mile:%s:%d'%(n,m)
            if k in avoid: continue
            r=duz.best(n,used)
            if not r: continue
            won=p['team']==A_(G['w']);op=(G['l'] if won else G['w'])['team']['name']
            yield dict(key=k,players=[n],photos=[r[1]],imgs=[r[0]],html='',faces=[n],text=Z.join('%s just reached {:,} career points 👏'.format(m)%n,'He scored %d against the %s %s.'%(p['pts'],op,when(G['date']).lower())))
def tonight(day,avoid=(),rest=(),used=(),only=None):   # two teams at the top, two stars who are not on the injury list
    E=[e for e in board(day) if e['status']['type']['state']=='pre' and datetime.datetime.fromisoformat(e['date'].replace('Z','+00:00'))-datetime.datetime.now(datetime.timezone.utc)>datetime.timedelta(minutes=40)]
    hurt={i['athlete']['displayName'] for x in g(S+'v2/sports/basketball/nba/injuries')['injuries'] for i in x['injuries']};O=[];R=lambda x:(x.get('records') or [{'summary':'0-0'}])[0]['summary']
    pct=lambda x:int(R(x).split('-')[0])/max(1,sum(map(int,R(x).split('-'))))
    for e in E:
        H=e['competitions'][0]['competitors'][::-1]   # away team first, as in the league's own listings
        M=[[r for r in season() if r['team']==A_(x) and r['ppg']>=21 and r['name'] not in hurt and r['name'] not in rest][:2] for x in H]
        if not all(M): continue
        v=pct(H[0])+pct(H[1])+min(map(pct,H))+(M[0][0]['ppg']+M[1][0]['ppg'])/40
        if min(map(pct,H))>=.5 or M[0][0]['ppg']+M[1][0]['ppg']>=56: O.append((v,e,H,M))
    for v,e,H,M in sorted(O,key=lambda x:-x[0])[:3]:
        k='tonight:'+e['id']
        if k in avoid: continue
        for a,b in [(a['name'],b['name']) for a in M[0] for b in M[1]]:
            P=two(a,b,used)
            if P: break
        else: continue
        p,z=P;d=datetime.datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(NY);tm=d.strftime('%-I:%M %p ET').replace(':00','');t=[A_(x) for x in H];I=[true(a),true(b)]
        if not all(I): continue
        name={(12,25):'Christmas Day'}.get((d.month,d.day),when(e['date']))
        yield out(k,[a,b],[p[2],z[2]],X.duo(p[0],p[1],X.TEAM[t[0]][0],z[0],z[1],X.TEAM[t[1]][0],X.t_game('%s, %s'%(name,tm),H[0]['team']['name'].upper(),R(H[0]),H[1]['team']['name'].upper(),R(H[1]),'%s %.1f vs. %s %.1f points a game'%(last(a),I[0]['ppg'],last(b),I[1]['ppg']))),Z.join('%s vs. %s. %s. 🍿'%(a,b,{'Tonight':'TONIGHT','Today':'TODAY'}.get(name,name)),'%s: %.1f points a game\n%s: %.1f points a game'%(last(a),I[0]['ppg'],last(b),I[1]['ppg']),'%s at %s, %s'%(H[0]['team']['name'],H[1]['team']['name'],tm)),[a,b])
