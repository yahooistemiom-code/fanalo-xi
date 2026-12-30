# The great night of a basketball star and the big football result, told by code from ESPN's own tables. No AI writes here.
# n8n/Look.js finds the game with the same rules; here everything is read and checked once more.
import datetime,zoneinfo
from veri import *
import kare
from sonuc import out
S='https://site.api.espn.com/apis/site/v2/sports/'
FIRST={'LeBron James','Stephen Curry','Kevin Durant','Giannis Antetokounmpo','Luka Doncic','Nikola Jokic','Victor Wembanyama','Shai Gilgeous-Alexander','Anthony Edwards','Jayson Tatum'}
def great(n,s):   # s: points, rebounds, assists, steals, blocks
    p,r,a,st,b=s;td=sum(x>=10 for x in s)>=3;top=n in FIRST
    return p>=(40 if top else 45) or td and (p>=(28 if top else 35) or n=='LeBron James') or p>=30 and (r>=18 or a>=16) or b>=9 or td and sum(x>=10 for x in s)>=4
def box(event):   # -> (header, {player: ([points, rebounds, assists, steals, blocks], team id)})
    J=g(S+'basketball/nba/summary?event=%s'%event);o={}
    for t in J['boxscore']['players']:
        for q in t['statistics'][:1]:
            K=q['names'];I=[K.index(k) for k in('PTS','REB','AST','STL','BLK')]
            for a in q['athletes']:
                if a.get('stats') and len(a['stats'])==len(K): o[a['athlete']['displayName']]=([int(a['stats'][i]) for i in I],str(t['team']['id']))
    return J['header']['competitions'][0],o
def sides_(c): return {str(x['team']['id']):x for x in c['competitors']}
def night_text(n,s,mine,foe,d):   # d: the start of the game in New York
    p,r,a,st,b=s;td=sum(x>=10 for x in s)>=3;tonight=d.hour>=17;when='tonight' if tonight else 'today'
    if n=='LeBron James' and td:
        age=d.year-1984-((d.month,d.day)<(12,30));T='Triple-double for LeBron James at age %d. 🤯'%age
    elif td: T='Triple-double for %s %s. 🔥'%(n,when)
    elif p>=50: T='%s with %d points %s. 🤯'%(n,p,when)
    elif p>=40: T='%s %s: 🔥'%(n,when)
    else: T='What a night for %s. 🔥'%n if tonight else 'What a game for %s. 🔥'%n
    L=['%d points'%p]+['%d %s'%(v,w) for v,w,m in((r,'rebounds',5),(a,'assists',5),(st,'steals',4),(b,'blocks',4)) if v>=m]
    x,y=int(mine['score']),int(foe['score']);A,B=mine['team']['name'],foe['team']['name']
    return T+'\n\n'+'\n'.join(L)+'\n\n'+('The %s beat the %s, %d-%d.'%(A,B,x,y) if x>y else 'The %s win it, %d-%d.'%(B,y,x))
def night(event,name,used=()):
    c,P=box(event)
    if not c['status']['type'].get('completed'): raise Exception('the game is not over')
    if name not in P: raise Exception(name+' is not in the table')
    s,t=P[name]
    if not great(name,s): return None
    T=sides_(c);mine=T[t];foe=next(v for k,v in T.items() if k!=t);won=int(mine['score'])>int(foe['score'])
    d=datetime.datetime.fromisoformat(c['date'].replace('Z','+00:00')).astimezone(zoneinfo.ZoneInfo('America/New_York'));day=d.strftime('%Y%m%d');nx=(d+datetime.timedelta(1)).strftime('%Y%m%d')
    p=kare.best(name,used,(day,nx),(),look=2,good=1.2,plain='win' if won else 'calm') or any_(name,used,won)
    return p and out('sonuc:nba-%s-%s'%(event,flat(name).replace(' ','-')),[name],[p],night_text(name,s,mine,foe,d))
def any_(name,used,won):   # no photo of this game yet: a good one of this season, then the wider ladder of haber.py
    import foto
    p=kare.best(name,used,None,(),look=2,good=1.2,plain='win' if won else 'calm')
    if not p:
        foto.WIDE[0]=True
        try: p=kare.best(name,used,None,(),look=2,good=1.2,plain='win' if won else 'calm')
        finally: foto.WIDE[0]=False
    return p
# --- football
GIANT={'Real Madrid','Barcelona','Atlético Madrid','Manchester United','Manchester City','Liverpool','Arsenal','Chelsea','Bayern Munich','Borussia Dortmund','Juventus','AC Milan','Internazionale','Napoli','Paris Saint-Germain'}
CLUB={'Internazionale':'Inter Milan','Paris Saint-Germain':'PSG','Inter Miami CF':'Inter Miami'}
def goals(c):   # [(team id that gets the goal, scorer or '' for an own goal)], in order; no shoot-out
    o=[]
    for d in c.get('details') or []:
        if not d.get('scoringPlay') or d.get('shootout'): continue
        a=(d.get('athletesInvolved') or [{}])[0];o.append((str(d['team']['id']),'' if d.get('ownGoal') else a.get('displayName','')))
    return o
def football(day,event):   # the match in the table of that day
    for q in(day,(datetime.datetime.strptime(day,'%Y%m%d')+datetime.timedelta(1)).strftime('%Y%m%d')):
        for e in g(S+'soccer/all/scoreboard?limit=300&dates='+q).get('events',[]):
            if str(e['id'])==str(event): return e['competitions'][0]
    raise Exception('the match is not in the table')
def star_(n): return next((q for q in NAMES['football'] if flat(q)==flat(n)),None)
def score_text(c,hero,k):   # k: goals of the hero
    H,A=[next(x for x in c['competitors'] if x['homeAway']==q) for q in('home','away')];nm=lambda x:CLUB.get(x['team']['displayName'],x['team']['displayName']);h,a=int(H['score']),int(A['score']);line='%s %d-%d %s'%(nm(H),h,a,nm(A))
    if k>=2:
        T='%s scores a hat-trick. ⚽⚽⚽'%hero if k==3 else '%d goals for %s. 🤯'%(k,hero) if k>3 else 'Two goals for %s today. ⚽⚽'%hero
        return T+'\n\nFull time: %s.'%line
    G=goals(c);w=H if h>a else A if a>h else None;more=''
    if w:
        me=str(w['team']['id']);x=y=low=0;at=None
        for t,_ in G:
            if t==me: x+=1
            else: y+=1
            if y-x>low: low=y-x;at='%d-%d'%(y,x)
        if len(G)==h+a and low>=2: more='%s were %s down. What a comeback.'%(nm(w),at)
    if not more and len(G)==h+a and all(s for _,s in G) and h+a<=6:
        N=[];[N.append(s) for _,s in G if s not in N];more='Goals: '+', '.join(last(s)+(' (%d)'%sum(q==s for _,q in G) if sum(q==s for _,q in G)>1 else '') for s in N)
    return 'Full time: %s. %s'%(line,'🔥' if w else '🤝')+('\n\n'+more if more else '')
def score(event,day,used=()):
    c=football(day,event);st=c['status']['type']
    if not st.get('completed') or st['name'] not in('STATUS_FULL_TIME','STATUS_FINAL'): raise Exception('extra time, a shoot-out or a match that is not over: '+st['name'])
    T=sides_(c);G=goals(c);N={}
    for t,s in G:
        q=s and star_(s)
        if q: N[(q,t)]=N.get((q,t),0)+1
    if sum(int(x['score']) for x in T.values())!=len(G): raise Exception('the goals in the table do not add up to the score')
    A,B=T.values();a,b=int(A['score']),int(B['score']);win=str((A if a>b else B)['team']['id']) if a!=b else None
    two=sorted((q for q in N.items() if q[1]>=2),key=lambda q:-q[1]);big=[x['team']['displayName'] in GIANT for x in(A,B)]
    if two: C=[(two[0][0][0],two[0][1],two[0][0][1])]
    elif all(big) or win and T[win]['team']['displayName'] in GIANT and int(T[win]['score'])>=5:
        C=[(q,1,t) for (q,t) in N if win in(None,t)]
        for r in g(S+'soccer/all/summary?event=%s'%event).get('rosters',[]):   # nobody famous scored: somebody famous who started for the winner
            if win in(None,str(r['team']['id'])):
                for m in r.get('roster') or []:
                    q=star_(m['athlete']['displayName'])
                    if q and m.get('starter') and q not in [x[0] for x in C]: C.append((q,0,str(r['team']['id'])))
    else: return None
    nx=(datetime.datetime.strptime(day,'%Y%m%d')+datetime.timedelta(1)).strftime('%Y%m%d')
    for n,k,t in C[:3]:
        p=kare.best(n,used,(day,nx),(),look=2,good=1.2,plain='win' if win else 'calm') or any_(n,used,win==t)
        if p: return out('sonuc:fb-%s'%event,[n],[p],score_text(c,n,k))
    raise Exception('no photo of '+(', '.join(x[0] for x in C[:3]) or 'anybody famous'))
