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
