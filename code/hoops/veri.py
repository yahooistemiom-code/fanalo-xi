# Free ESPN numbers for the hoops cards. No AI.
import urllib.request,json
S='https://site.api.espn.com/apis/site/';W='https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/'
def get(u,timeout=20,tries=3):   # a short outage at the source must not cost the card; a 404 is final
    import time,urllib.error
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'FanaloMatchDesk/1.0'}),timeout=timeout).read()
        except Exception as e:
            if (isinstance(e,urllib.error.HTTPError) and e.code<500 and e.code!=429) or k==tries-1: raise Exception('%s from %s'%(e,u.split('/')[2]+'/…/'+u.split('?')[0].split('/')[-1]))
            time.sleep(2+4*k)
def g(u): return json.loads(get(u))
def log(i):   # regular season games, newest first
    d=g(W+'athletes/%s/gamelog'%i);n=d['names'];o=[]
    for s in d['seasonTypes']:
        if 'Regular' not in s['displayName']: continue
        for c in s['categories']:
            for e in c.get('events',[]):
                m=d['events'].get(e['eventId'])
                if not m or m.get('eventNote')=='NBA Cup Championship': continue   # does not count in season stats
                v=dict(zip(n,e['stats']));t=lambda k:[int(x) for x in v[k].split('-')]
                o.append(dict(date=m['gameDate'],opp=(m.get('opponent')or{}).get('abbreviation'),team=(m.get('team')or{}).get('abbreviation'),res=m.get('gameResult'),note=m.get('eventNote'),pts=int(v['points']),reb=int(v['totalRebounds']),ast=int(v['assists']),stl=int(v['steals']),blk=int(v['blocks']),fg=t('fieldGoalsMade-fieldGoalsAttempted'),th=t('threePointFieldGoalsMade-threePointFieldGoalsAttempted')))
    return sorted(o,key=lambda x:x['date'],reverse=True)
def player(i):
    a=g(W+'athletes/%s'%i)['athlete'];t=a['team'];return dict(id=i,name=a['displayName'],last=a['lastName'],first=a['firstName'],team=t['displayName'],color=t.get('color'),alt=t.get('alternateColor'),head='https://a.espncdn.com/i/headshots/nba/players/full/%s.png'%i,logo=t['logos'][0]['href'] if t.get('logos') else None)
def avg(G):
    n=len(G);f=lambda k:sum(x[k] for x in G)/n;r=lambda k:100*sum(x[k][0] for x in G)/max(1,sum(x[k][1] for x in G))
    return dict(n=n,pts=f('pts'),reb=f('reb'),ast=f('ast'),stl=f('stl'),blk=f('blk'),fg=r('fg'),th=r('th'),w=sum(x['res']=='W' for x in G))
_M={}
def once(k,f):   # one request per run for the big tables
    if k not in _M: _M[k]=f()
    return _M[k]
def season():   # every player's season, one row each
    def f():
        o=[]
        for p in(1,2,3):
            d=g(W+'statistics/byathlete?isqualified=false&limit=300&page=%d&sort=offensive.avgPoints:desc'%p);N={c['name']:c['names'] for c in d['categories']}
            for a in d['athletes']:
                r={}
                for c in a['categories']: r.update(zip(N[c['name']],c['totals']))
                v=lambda k:float(str(r.get(k) or 0).replace(',','').replace('-','0') or 0);x=a['athlete']
                o.append(dict(id=str(x['id']),name=x['displayName'],team=x.get('teamShortName'),age=x.get('age'),debut=x.get('debutYear'),gp=int(v('gamesPlayed')),pts=v('points'),reb=v('rebounds'),ast=v('assists'),stl=v('steals'),blk=v('blocks'),th=v('threePointFieldGoalsMade'),dd=v('doubleDouble'),td=v('tripleDouble'),ppg=v('avgPoints'),rpg=v('avgRebounds'),apg=v('avgAssists')))
            if p>=d['pagination']['pages']: break
        if len(o)<200 or not all(x['team'] for x in o[:50]): raise Exception('season table looks broken: %d rows'%len(o))
        return sorted(o,key=lambda r:(r['gp']<8,-r['ppg']))   # men with a handful of games at the end
    return once('season',f)
def teams():   # abbreviation -> id, nickname, full name
    return once('teams',lambda:{x['team']['abbreviation']:dict(id=x['team']['id'],nick=x['team']['name'],full=x['team']['displayName'],city=x['team']['location']) for x in g(S+'v2/sports/basketball/nba/teams')['sports'][0]['leagues'][0]['teams']})
def games(tid):   # a team's finished regular-season games, oldest first; the Cup final does not count
    def f():
        o=[]
        for e in g(S+'v2/sports/basketball/nba/teams/%s/schedule?seasontype=2'%tid)['events']:
            c=e['competitions'][0]
            if not c['status']['type'].get('completed'): continue
            me=next(x for x in c['competitors'] if str(x['team']['id'])==str(tid));op=next(x for x in c['competitors'] if x is not me);sc=lambda x:int(float((x.get('score') or {}).get('value') or 0))
            note=' '.join(n.get('headline','') for n in c.get('notes') or [])
            o.append(dict(id=e['id'],date=e['date'],opp=op['team']['abbreviation'],won=bool(me.get('winner')),me=sc(me),them=sc(op),cup='championship' in note.lower()))
        return sorted(o,key=lambda x:x['date'])
    return once('games%s'%tid,f)
def team_totals():   # abbreviation -> its own season totals
    def f():
        d=g(W+'statistics/byteam?limit=30');N={c['name']:c['names'] for c in d['categories'] if c.get('names')};o={}
        for t in d['teams']:
            r={}
            for c in t['categories']:
                if c['displayName'].startswith('Own') and c['name']!='differential': r.update(zip(N[c['name']],c['totals']))
            o[t['team']['abbreviation']]={k:int(float(r[q].replace(',',''))) for k,q in(('gp','gamesPlayed'),('blk','blocks'),('stl','steals'),('th','threePointFieldGoalsMade'))}
        if len(o)!=30: raise Exception('team table looks broken')
        return o
    return once('team_totals',f)
def birth(i): d,m,y=map(int,once('ath%s'%i,lambda:g(W+'athletes/%s'%i)['athlete'])['displayDOB'].split('/'));import datetime;return datetime.date(y,m,d)
def career(i):   # (career points before this season, debut season's first year)
    d=g(W+'athletes/%s/stats'%i);c=next(x for x in d['categories'] if x['name']=='totals');k=c['names'].index('points');n=lambda s:int(float(str(s).replace(',','')))
    y=max(x['season']['year'] for x in c['statistics']);rows=[x for x in c['statistics'] if x['season']['year']==y];cur=max(n(x['stats'][k]) for x in rows)   # a traded man has one row per team and a total
    if len({x.get('teamId') for x in rows})>1: raise Exception('played for two teams this season')
    return n(c['totals'][k])-cur,cur
