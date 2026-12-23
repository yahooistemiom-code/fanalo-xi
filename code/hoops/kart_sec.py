# Hoops: which card today. Numbers -> idea -> his photo -> layout. No AI.
import sys,os,re,json,colorsys,datetime
D=os.environ.get('HOOPS_DATA') or os.path.dirname(os.path.abspath(__file__));H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from concurrent.futures import ThreadPoolExecutor as T
from veri import *
from foto import photos
from yerlesim import prepare,pair,fit
import kart as K
from yuz import seen as seen_by
CAT=dict(pointsPerGame='Points per game',assistsPerGame='Assists per game',reboundsPerGame='Rebounds per game',blocksPerGame='Blocks per game',stealsPerGame='Steals per game')
def hexhl(h): r,g_,b=[int(h[i:i+2],16)/255 for i in(0,2,4)];return colorsys.rgb_to_hls(r,g_,b)
def light(c,alt):   # (accent, wash) from the team colours; black teams get steel
    h,l,s=hexhl(c)
    if s<.2 or l<.04: h,l,s=hexhl(alt)
    if s<.2: return '#9FB6D6','#33435E',h
    f=lambda L,S:'#%02X%02X%02X'%tuple(round(255*v) for v in colorsys.hls_to_rgb(h,L,S))
    return f(.62,max(.8,min(1,s))),f(.36,min(.85,s)),h
def load():
    c={x['name']:x['leaders'] for x in g(S+'v3/sports/basketball/nba/leaders?limit=25')['leaders']['categories'] if x['name'] in CAT}
    t={x['team']['abbreviation']:(x['team']['color'],x['team'].get('alternateColor') or 'ffffff') for x in g(S+'v2/sports/basketball/nba/teams')['sports'][0]['leagues'][0]['teams']}
    return c,t
SINCE={}
def pick(name,geo,used=()):   # his best photo that fits this place on the card
    for p in photos(name,SINCE.get(name,'0'))[:10]:
        if p['key'] in used or name not in (seen_by(p['key'],p['url']) or []): continue
        try: q=prepare(p['url'],name)
        except Exception as e: print('   ',p['key'],e,end='');continue   # no original on the site: next photo
        if q['ok']:
            f=fit(q,*geo)
            if f: return q['key'],f,p
            print('   ',p['key'],'does not fit',end='')
        else: print('   ',p['key'],q['why'],end='')
    return None
def ideas(c):
    top=[(x['athlete']['id'],x['athlete']['displayName'],(x.get('team') or {}).get('abbreviation')) for x in c['pointsPerGame'][:25]]
    def safe(x):
        try: return log(x[0])
        except Exception as e: print('no log for',x[1],e);return []
    with T(4) as p: L=list(p.map(safe,top))
    now=datetime.datetime.now(datetime.timezone.utc);o=[];A={}
    for (i,n,t),G in zip(top,L):
        if not G: continue
        A[n]=(t,avg(G),G)
        for x in G:   # first game of his current spell: older photos show another shirt
            if x.get('team') and G[0].get('team') and x['team']!=G[0]['team']: break
            SINCE[n]=x['date'][:10].replace('-','')
        if len({x.get('team') for x in G})<2: SINCE[n]='0'
        if len(G)<10 or (now-datetime.datetime.fromisoformat(G[0]['date'].replace('Z','+00:00'))).days>5: continue
        se=avg(G);m=now.strftime('%Y-%m');M=[x for x in G if (datetime.datetime.fromisoformat(x['date'].replace('Z','+00:00'))-datetime.timedelta(hours=6)).strftime('%Y-%m')==m]
        for lab,X in(('Points per game, last 5 games',G[:5]),('Points per game in '+now.strftime('%B'),M)):
            if len(X)<5: continue
            a=avg(X);o.append((a['pts']-se['pts']+max(0,a['pts']-28)*.6,n,t,lab,a))
    return sorted(o,key=lambda x:-x[0]),A

plain=lambda n:n.replace('č','c').replace('ć','c')
def stat(want,avoid,rest):   # -> (key, players, html, post text); avoid = cards already shown, rest = men shown in the last days
    c,t=load();I,A=ideas(c)
    def form():
        done=set()
        for sc,n,tm,lab,a in I:
            k='form:'+n
            if n in done or sc<2 or k in avoid or n in rest: continue
            done.add(n);r=pick(n,(760,525,330,1150))
            if not r: continue
            ac,wash,_=light(*t[tm]);ex=max([('%.1f'%a['stl'],'stl',a['stl']/2),('%.1f'%a['blk'],'blk',a['blk']/2),('%.0f%%'%a['fg'],'fg',a['fg']/52)],key=lambda x:x[2])
            h=K.hero(r[0],r[1],ac,wash,'%.1f'%a['pts'],84,20,650,lab,plain(n).upper(),[('%.1f'%a['reb'],'reb'),('%.1f'%a['ast'],'ast'),ex[:2]],.6,1)
            yield k,[n],h,'%s %s:\n\n%.1f PTS\n%.1f REB\n%.1f AST\n%s %s'%(plain(n),'over the last 5 games' if 'last 5' in lab else 'in '+lab.split(' in ')[1],a['pts'],a['reb'],a['ast'],ex[0],ex[1].upper())
    def lead():
        for q,lab in CAT.items():
            L=c[q][:5];n=L[0]['athlete']['displayName'];k='lead:'+q
            if k in avoid or n in rest or L[0]['displayValue']==L[1]['displayValue']: continue
            r=pick(n,(730,80,215,1350))
            if not r: continue
            ac,wash,_=light(*t[L[0]['team']['abbreviation']])
            yield k,[n],K.leaders(r[0],r[1],ac,wash,lab,[(plain(x['athlete']['displayName']),x['displayValue']) for x in L]),'%s leaders this season:\n\n%s'%(lab,'\n'.join('%d. %s, %s'%(i+1,plain(x['athlete']['displayName']),x['displayValue']) for i,x in enumerate(L)))
    def vs():
        N=[n for n in A if len(A[n][2])>=15];P=sorted((abs(A[a][1]['pts']-A[b][1]['pts']),a,b) for i,a in enumerate(N) for b in N[i+1:i+7] if A[a][0]!=A[b][0]);u=lambda n:plain(n).split(' ',1)[-1].replace(' Jr.','').upper()
        for d,a,b in P:
            k='vs:%s:%s'%(a,b)
            if k in avoid or a in rest or b in rest: continue
            ra=pick(a,(265,140,205,800));rb=ra and pick(b,(815,125,205,800))
            if not rb: continue
            l,m=A[a][1],A[b][1];ca,cb=light(*t[A[a][0]]),light(*t[A[b][0]])
            if abs(ca[2]-cb[2])<.09 or ca[0]==cb[0]: cb=('#E8ECF4','#4A5262',0)
            f=lambda key,lb:(lb,round(l[key],1),round(m[key],1),'%.1f'%l[key],'%.1f'%m[key])
            yield k,[a,b],K.versus((ra[0],ra[1],ca[0],ca[1],220),(rb[0],rb[1],cb[0],cb[1],840),[f('pts','Points'),f('reb','Rebounds'),f('ast','Assists'),f('fg','FG %')],'This season',u(a),u(b)),'%s or %s this season?\n\n%s: %.1f PTS, %.1f REB, %.1f AST\n%s: %.1f PTS, %.1f REB, %.1f AST'%(plain(a),plain(b),plain(a).split(' ',1)[-1],l['pts'],l['reb'],l['ast'],plain(b).split(' ',1)[-1],m['pts'],m['reb'],m['ast'])
    G=dict(form=form,lead=lead,vs=vs)
    for w in list(want)+[x for x in G if x not in want]:
        for r in G[w](): return r
    return None
last=lambda n:re.sub(r' (Jr|Sr|II|III|IV)\.?$','',plain(n)).split(' ',1)[-1]
def story(n):   # n: players, headline, line
    t=load()[1];P=n['players'][:2];tm=next((r[2] for r in json.load(open(D+'/kadro.json')) if r[1]==P[0]),'');ac,tint,_=light(*t.get(tm,('1d428a','ffffff')));h=n['headline'];lab=n.get('label') or 'NEW'
    for x in P:   # a traded man must not appear in his old shirt
        i=[r[0] for r in json.load(open(D+'/kadro.json')) if r[1]==x]
        if i:
            G=log(i[0])
            for q in G:
                if q['team']!=G[0]['team']: break
                SINCE[x]=q['date'][:10].replace('-','')
            if len({q['team'] for q in G})<2: SINCE[x]='0'
            if n.get('moved'): SINCE[x]='0'
    if len(P)==2:
        for p in photos(P[0],max(SINCE.get(x,'0') for x in P)):
            s=seen_by(p['key'],p['url']) or []
            if not all(x in s for x in P): continue
            try: q=pair(p['url'],P)
            except Exception: continue
            if q['ok']:
                hh=min(300,700*q['hh']/max(1,q['gap']));f=hh>120 and fit(q,540,K.room(h)[1],min(hh,K.room(h)[2]),1010)
                if f: return q['key'],K.news(q['key'],f,ac,tint,h,lab,' & '.join(last(x) for x in P),n['line'])
        if n.get('both'): return None
    for x in P:
        r=pick(x,K.room(h)) or pick(x,(540,120,260,900))   # no photo that large: a little smaller
        if r: return r[0],K.news(r[0],r[1],ac,tint,h,lab,plain(x),n['line'])
    return None
