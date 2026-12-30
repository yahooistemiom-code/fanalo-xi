# Free ESPN data for Fanalo Sports: who is who, Formula 1 results, tennis results. No AI, no key.
import urllib.request,urllib.error,urllib.parse,json,time,re,unicodedata,datetime,os
S='https://site.api.espn.com/apis/site/v2/sports/';UA={'User-Agent':'FanaloMatchDesk/1.0'}
D=os.environ.get('SPORTS_DATA') or os.path.dirname(os.path.abspath(__file__))+'/hd'
def get(u,timeout=20,tries=3):   # a short outage must not cost the post; a 404 is final
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=timeout).read()
        except Exception as e:
            if (isinstance(e,urllib.error.HTTPError) and e.code<500 and e.code!=429) or k==tries-1: raise Exception('%s from %s'%(e,u.split('/')[2]+'/…/'+u.split('?')[0].split('/')[-1]))
            time.sleep(2+4*k)
def g(u): return json.loads(get(u))
_M={}
def once(k,f):
    if k not in _M: _M[k]=f()
    return _M[k]
flat=lambda t:unicodedata.normalize('NFKD',str(t or '')).encode('ascii','ignore').decode().lower()
last=lambda n:re.sub(r' (Jr|Sr|II|III)\.?$','',n).split(' ',1)[-1]
NOW=[None]   # tests may set another day
def now(): return NOW[0] or datetime.datetime.now(datetime.timezone.utc)
def season(): return now().year
# --- Formula 1
def races(y=None):   # every Grand Prix of the year that is over: [{name, day, qual:[names], race:[names]}], first race first
    y=y or season()
    def f():
        o=[]
        for e in g(S+'racing/f1/scoreboard?dates=%d0101-%d1231&limit=100'%(y,y)).get('events',[]):
            c={x['type']['abbreviation']:x for x in e['competitions']};r=c.get('Race')
            if not r or not r['status']['type'].get('completed') or r['date']>now().isoformat(): continue
            order=lambda x:[k['athlete']['displayName'] for k in sorted(x['competitors'],key=lambda k:k.get('order') or 99)] if x and x['status']['type'].get('completed') else []
            R=order(r)
            if len(R)<15 or [k['athlete']['displayName'] for k in r['competitors'] if k.get('winner')]!=R[:1]: continue   # called off or not official yet
            o.append(dict(id=str(e['id']),name=gp(e['name']),day=r['date'][:10].replace('-',''),end=r['date'],qual=order(c.get('Qual')),race=R))
        return sorted(o,key=lambda x:x['end'])
    return once('races%d'%y,f)
SPONSOR=re.compile(r'^(?:Qatar Airways|Heineken(?: Silver)?|Aramco|Etihad Airways|Gulf Air|STC|Crypto\.com|MSC Cruises|TAG Heuer|Pirelli|Lenovo|Singapore Airlines|Moët & Chandon|AWS|Louis Vuitton|LVMH)\s+',re.I)
def gp(n):   # 'Etihad Airways Abu Dhabi Grand Prix' -> 'Abu Dhabi Grand Prix'
    n=re.sub(r'\s+20\d\d$','',n.strip())
    while SPONSOR.match(n): n=SPONSOR.sub('',n)
    return re.sub(r'\b(?:de|do|du|d\')\s+','',n) if n.startswith('Gran') else n
def standings(y=None):   # {driver: (place, points)}
    y=y or season();E=once('table%d'%y,lambda:g('https://site.api.espn.com/apis/v2/sports/racing/f1/standings?season=%d'%y)['children'][0]['standings']['entries'])
    v=lambda e,n:next((s.get('value') for s in e['stats'] if s['name']==n),None);return {e['athlete']['displayName']:(int(v(e,'rank') or 99),float(v(e,'championshipPts') or 0),e['athlete']['id']) for e in E}
# --- tennis
def ranks(t):   # 'atp' or 'wta' -> {player: (place, points, id)}
    def f():
        R=g(S+'tennis/%s/rankings'%t)['rankings'][0]['ranks'];return {r['athlete']['displayName']:(int(r['current']),int(r['points']),str(r['athlete']['id'])) for r in R}
    return once('ranks'+t,f)
def tour(name): return 'atp' if name in ranks('atp') else 'wta' if name in ranks('wta') else None
def career(name):   # career numbers of a tennis player
    t=tour(name);i=ranks(t)[name][2]
    def f():
        s={x['name']:x['value'] for x in g('https://sports.core.api.espn.com/v2/sports/tennis/leagues/%s/athletes/%s/statistics'%(t,i))['splits']['categories'][0]['stats']};return dict(won=int(s['singlesWon']),lost=int(s['singlesLost']),titles=int(s['singlesTitles']))
    return once('car'+i,f)
def matches(t,day):   # singles matches of the tournaments played on this day
    o=[]
    for e in g(S+'tennis/%s/scoreboard?dates=%s'%(t,day)).get('events',[]):
        for G in e.get('groupings',[]):
            if G['grouping']['slug']!=('mens-singles' if t=='atp' else 'womens-singles'): continue
            for c in G['competitions']:
                if not c['status']['type'].get('completed') or len(c.get('competitors',[]))!=2: continue
                w=[k for k in c['competitors'] if k.get('winner')];l=[k for k in c['competitors'] if not k.get('winner')]
                if len(w)!=1 or 'athlete' not in w[0] or 'athlete' not in l[0]: continue
                a,b=w[0].get('linescores') or [],l[0].get('linescores') or [];n=lambda q:('%d'%q['value'])
                o.append(dict(id=str(c['id']),tour=t,event=e['name'],major=bool(e.get('major')),round=(c.get('round') or {}).get('displayName',''),day=c['date'][:10].replace('-',''),start=c['date'],status=c['status']['type']['name'],win=w[0]['athlete']['displayName'],lose=l[0]['athlete']['displayName'],score=', '.join(n(x)+'-'+n(y) for x,y in zip(a,b))))
    return o
# --- people we can recognise
LEGENDS=['Roger Federer','Rafael Nadal','Serena Williams','Venus Williams','Andy Murray','Nick Kyrgios','Maria Sharapova','Stan Wawrinka','Daniel Ricciardo','Sebastian Vettel']
def find(name):   # ESPN's own search -> (sport, id)
    for r in g('https://site.web.api.espn.com/apis/search/v2?type=player&limit=5&query='+urllib.parse.quote(name)).get('results',[]):
        for c in r.get('contents',[]):
            m=re.search(r'~a:(\d+)$',c.get('uid') or '')
            if m and flat(c.get('displayName'))==flat(name): return ('tennis' if 's:850' in c['uid'] else 'rpm' if 's:2000' in c['uid'] else None),m[1]
def roster():   # [[name, folder of the portrait, id]]: this year's drivers, the 60 best of both tours, a few legends; kept for the next run
    F=D+'/kadro.json'
    if os.path.exists(F) and time.time()-os.path.getmtime(F)<6*86400: return json.load(open(F))
    R=[[n,'rpm',v[2]] for y in(season(),season()-1) for n,v in standings(y).items()]+[[n,'tennis',v[2]] for t in('atp','wta') for n,v in ranks(t).items() if v[0]<=60]
    for n in LEGENDS:
        try:
            f=find(n)
            if f and f[0]: R.append([n,f[0],f[1]])
        except Exception as e: print('legend',n,e)
    o={}
    for r in R: o.setdefault(r[0],r)
    R=list(o.values())
    if len(R)<100: raise Exception('roster looks broken: %d people'%len(R))
    old=json.load(open(F)) if os.path.exists(F) else []
    if {x[0] for x in R}-{x[0] for x in old} and os.path.exists(D+'/portre.npz'): os.remove(D+'/portre.npz')
    json.dump(R,open(F,'w'));return R
def sport(name): return next(('f1' if r[1]=='rpm' else 'tennis' for r in roster() if r[0]==name),None)
