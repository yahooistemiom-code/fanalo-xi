# The words above the card. Built from 398 posts of 16 hoops accounts: a strong line = the numbers + ONE fact that makes them special.
# Every fact is counted here from ESPN's own game logs and standings. No AI, nothing guessed; a fact that cannot be counted is left out.
import datetime,zlib
from veri import g,W,games
ST='https://site.api.espn.com/apis/v2/sports/basketball/nba/standings'
pickv=lambda seed,L:L[zlib.crc32(str(seed).encode())%len(L)]
nth=lambda k:'%d%s'%(k,'th' if 10<=k%100<=20 else {1:'st',2:'nd',3:'rd'}.get(k%10,'th'))
join=lambda *P:'\n\n'.join(p for p in P if p)[:275]
def table():
    try: return {e['team']['abbreviation']:dict({s['name']:s.get('displayValue') for s in e['stats']},conf=c['name'].split()[0]) for c in g(ST)['children'] for e in c['standings']['entries']}
    except Exception as x: print('standings:',x);return {}
def streak(t):   # 'W5' -> 5, 'L4' -> -4
    s=(t or {}).get('streak') or '';return (1 if s[0]=='W' else -1)*int(s[1:]) if s[1:].isdigit() and s[0] in 'WL' else 0
def with_game(G,p,date,won):   # the log can lag behind the final whistle: put the game on the card at its head
    d=lambda z:datetime.datetime.fromisoformat(z.replace('Z','+00:00'))
    if G and abs((d(G[0]['date'])-d(date)).total_seconds())<6*3600: return G if G[0]['pts']==p['pts'] else [dict(G[0],**{k:p[k] for k in('pts','reb','ast','stl','blk','fg')})]+G[1:]
    return [dict(date=date,team=p['team'],res='W' if won else 'L',th=[0,0],**{k:p[k] for k in('pts','reb','ast','stl','blk','fg')})]+G if G else []
def after(tid,gid,won,t):   # record and streak counted from the schedule with THIS game in it (the Cup final never counts); None when the league table says something else
    try:
        E=sorted(((x['date'],won if str(x['id'])==str(gid) else x['won']) for x in games(tid) if not x['cup']),reverse=True);I={str(x['id']) for x in games(tid)}
        if str(gid) not in I: return None   # the schedule does not show this game as finished yet: say nothing about the record
        w=sum(x[1] for x in E);l=len(E)-w;k=0
        for x in E:
            if x[1]!=E[0][1]: break
            k+=1
        tw,tl=int((t or {}).get('wins') or 0),int((t or {}).get('losses') or 0);same=(tw,tl)==(w,l);behind=(tw,tl)==((w-1,l) if won else (w,l-1))
        if not same and not behind: print('record differs',tid,w,l,tw,tl);return None
        return dict(wins=str(w),losses=str(l),streak=('W' if E[0][1] else 'L')+str(k),conf=t.get('conf',''),playoffSeed=t['playoffSeed'] if same else '99')
    except Exception as x: print('schedule:',x);return None
def run(G,f):
    k=0
    for x in G:
        if not f(x): break
        k+=1
    return k
td=lambda x:sum(x[k]>=10 for k in('pts','reb','ast','stl','blk'))>=3
def facts(G,i=None,team=None,nick=''):   # G: his season, newest first; the newest game is the one on the card. -> [(weight, sentence)] best first
    x,o=G[0],[];n=len(G)
    if n>=10 and x['pts']>=25 and x['pts']>max(y['pts'] for y in G[1:]): o.append((10,'His season high.'))
    for T,w in((50,12),(40,9),(35,7),(30,6)):
        if x['pts']>=T:
            k=sum(y['pts']>=T for y in G);o.append((w,'His first %d-point game of the season.'%T if k==1 else 'His %s %d-point game of the season.'%(nth(k),T)));break
    if td(x): k=sum(map(td,G));o.append((9,'His first triple-double of the season.' if k==1 else 'Triple-double No. %d of the season.'%k))
    for T,m in((30,3),(25,4),(20,7)):
        k=run(G,lambda y:y['pts']>=T)
        if k>=m: o.append((8 if T==30 else 6,'%d straight games with %d+ points.'%(k,T)));break
    if i:
        try:
            a=g(W+'athletes/%s'%i)['athlete'];d,m,y=map(int,a['displayDOB'].split('/'));D=lambda z:(datetime.datetime.fromisoformat(z['date'].replace('Z','+00:00'))-datetime.timedelta(hours=6)).date()
            by=datetime.date(D(x).year,m,min(d,28) if m==2 else d);age=D(x).year-y-(D(x)<by)
            if n>1 and D(G[1])<by<=D(x) and (D(x)-by).days<=7: o.append((11,'His first game as a%s %d-year-old.'%('n' if age==18 else '',age)))
            elif age>=36 and x['pts']>=25: o.append((8,'At %d years old.'%age))
        except Exception as e: print('age:',e)
    if n>=12:
        a5=sum(y['pts'] for y in G[:5])/5;s=sum(y['pts'] for y in G)/n
        if a5>=s+3 and a5>=25: o.append((5,'%.1f points a game over his last 5.'%a5))
    if x['fg'][1]>=12 and x['fg'][0]/x['fg'][1]>=.6: o.append((5,'%d-for-%d from the field.'%tuple(x['fg'])))
    k=streak(team)
    if k>=4: o.append((6,'The %s have won %d straight.'%(nick,k)))
    return sorted(o,key=lambda q:-q[0])
def line(p,G=None):   # 29 PTS / 8 REB / 7 AST (+ the shooting when it is good)
    L=['%d PTS'%p['pts']]+['%d %s'%(p[k],u) for k,u,m in(('reb','REB',4),('ast','AST',4),('stl','STL',3),('blk','BLK',3)) if p[k]>=m]
    if G and G[0]['pts']==p['pts'] and G[0]['fg'][1]>=10 and G[0]['fg'][0]/G[0]['fg'][1]>=.52: L.append('%d-%d FG'%tuple(G[0]['fg']))
    return L
def night(key,name,p,G,i,won,opp,nick,team,at='TONIGHT'):
    F=[f for f in facts(G,i,team,nick)] if G and G[0]['pts']==p['pts'] else [];e='🤯' if p['pts']>=40 else '🔥' if p['pts']>=28 else '😤'
    f1=F[0][1] if F else '';f2=F[1][1] if len(F)>1 else '';L=line(p,G);end='The %s %s the %s.'%(nick,'beat' if won else 'lost to',opp)
    V=[join('%s %s %s'%(name.upper(),at,e),'\n'.join(L),f1 or end),
       join('%s against the %s %s'%(name,opp,e),'\n'.join(L),' '.join(x for x in(f1,f2) if x) or end)]
    if p['pts']>=30: V.append(join('%s dropped %d on the %s %s'%(name,p['pts'],opp,e),' | '.join(L[1:]),' '.join(x for x in(f1,f2) if x) or end))
    if F and F[0][0]>=9 and F[0][1].startswith('His first'): V=[join('%s just had %s %s'%(name,f1[0].lower()+f1[1:-1],e) if 'game as' not in f1 else '%s in his first game as a %s %s'%(name,f1.split(' as a ')[-1].split(' as an ')[-1][:-1],e),'\n'.join(L),f2 or end)]
    elif F and f1=='His season high.': V=[join('SEASON HIGH for %s: %d POINTS %s'%(name,p['pts'],e),' | '.join(L[1:]),f2 or end)]
    return pickv(key,V)
def final(key,w,l,sw,sl,pw,pl,T):   # w,l: team nicknames and abbreviations; pw,pl: (name, points) of each side's top scorer
    (wn,wa),(ln,la)=w,l;m=sw-sl;tw,tl=T.get(wa),T.get(la);win=lambda t:int(t.get('wins') or 0)/max(1,int(t.get('wins') or 0)+int(t.get('losses') or 0))
    if pl[1]>=38: h='%s dropped %d. The %s still got the win 😳'%(pl[0],pl[1],wn)
    elif m<=3: h='The %s SURVIVE the %s 😮‍💨'%(wn,ln)
    elif tw and tl and win(tl)-win(tw)>=.2: h='The %s just STUNNED the %s 😳'%(wn,ln)
    elif m>=20: h='The %s beat the %s by %d 🤯'%(wn,ln,m)
    elif streak(tw)>=4: h='That is %d STRAIGHT wins for the %s 🔥'%(streak(tw),wn)
    else: h='%s put up %d and the %s beat the %s 🔥'%(pw[0],pw[1],wn,ln) if pw[1]>=25 else 'The %s take down the %s 💪'%(wn,ln)
    f=''
    if tw: s=int(tw.get('playoffSeed') or 99);f='The %s are %s-%s%s.'%(wn,tw['wins'],tw['losses'],', %s in the %s'%(nth(s),tw['conf'][:-3]) if s<=8 else '')
    if tw and streak(tw)>=3 and 'STRAIGHT' not in h: f='%d straight wins. '%streak(tw)+f
    if tl and streak(tl)<=-4: f+=' The %s have lost %d in a row.'%(ln,-streak(tl))
    s='%s %d, %s %d'%(wn,sw,ln,sl);P='\n'.join('%s: %d PTS'%q for q in(pw,pl) if not h.startswith(q[0]))   # never the same number twice
    return pickv(key+'v',[join('FINAL: '+s,h,P,f),join(h,s,P,f)])
def form_of(G):   # what he is doing lately, in a few words
    s=sum(x['pts'] for x in G)/len(G);a=sum(x['pts'] for x in G[:5])/min(5,len(G));k=sum(map(td,G));r=run(G,lambda y:y['pts']>=30)
    return '%d straight 30-point games'%r if r>=3 else '%.1f PPG over his last 5'%a if a>=s+2 else '%d triple-doubles this season'%k if k>=3 else '%.1f PPG this season'%s
def tonight(key,a,b,GA,GB,la,lb,ta,tb,tm):
    ppg=lambda G:'%.1f PPG'%(sum(x['pts'] for x in G)/len(G));s=lambda n,G:'%s: %s'%(n,ppg(G)+('' if 'season' in form_of(G) and 'PPG' in form_of(G) else ', '+form_of(G)));body=s(a,GA)+'\n'+s(b,GB);w='%s vs %s, %s'%(ta,tb,tm)
    return pickv(key,[join('%s vs %s. TONIGHT. 🍿'%(la.upper(),lb.upper()),body,w),join('%s and %s share a court TONIGHT 👀'%(a,b),body,w),join('TONIGHT: %s vs %s 🍿'%(a,b),body,w),join('%s vs %s tonight 👀'%(a,b),body,w)])
def form(key,name,a,n5,G,nick,extra):
    X=G[:a['n']];w=sum(x['res']=='W' for x in X);s=sum(x['pts'] for x in G)/len(G);span='over his last %d games'%a['n'] if n5 else 'in '+datetime.datetime.now(datetime.timezone.utc).strftime('%B')
    L='%.1f PTS\n%.1f REB\n%.1f AST\n%s'%(a['pts'],a['reb'],a['ast'],extra);e='🤯' if a['pts']>=35 else '🔥'
    f='The %s are %d-%d in that stretch.'%(nick,w,a['n']-w) if w*2>a['n'] else 'His season average is %.1f points.'%s
    return pickv(key,[join('%s %s %s'%(name,span,e),L,f),join('%s %s %s'%(name.upper(),span.upper(),e),L,f),join('%s is averaging %.1f POINTS %s %s'%(name,a['pts'],span,e),'%.1f REB | %.1f AST | %s'%(a['reb'],a['ast'],extra),f)])
def lead(key,lab,L):
    n0,v0=L[0];gap=float(v0)-float(L[1][1]);w=lab.lower().replace(' per game','');b='\n'.join('%s %s, %s'%(m,n,v) for m,(n,v) in zip('🥇🥈🥉',L))
    return pickv(key,[join('Nobody in the NBA averages more %s than %s 🔥'%(w,n0),b,'He leads by %.1f a game.'%gap if gap>=1 else ''),join('Most %s this season 👀'%lab.lower(),b,'%s is %.1f clear.'%(n0,gap) if gap>=1 else 'Only %.1f between first and second.'%gap)])
def vs(key,a,b,l,m,la,lb):
    f=lambda x:'%.1f PTS | %.1f REB | %.1f AST'%(x['pts'],x['reb'],x['ast']);B='%s\n%s\n\n%s\n%s'%(a,f(l),b,f(m))
    return pickv(key,[join('%s vs %s this season 👀'%(la.upper(),lb.upper()),B),join('%s and %s are %s 😳'%(a,b,'only %.1f points a game apart'%abs(l['pts']-m['pts']) if abs(l['pts']-m['pts'])>=.05 else 'dead level on points'),B)])
