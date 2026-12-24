# Free ESPN press photos of one player. WHO is in the photo is decided by the face check, never by the words around it.
import re,json,os,urllib.parse,unicodedata
from concurrent.futures import ThreadPoolExecutor as T
import numpy as np,cv2
from veri import g,get,log,once,W,teams,games
from yuz import faces,who,SURE,GAP
D=os.environ['HOOPS_DATA'];F=D+'/arsiv.json';SEEN=D+'/yuz2.json'
BAD=re.compile(r'\b(jersey swap|logo|graphic|illustration|podcast|mugshot|court(?:house|room)|arrest|suit|draft|media day|all-star|team usa|olympic|world cup|courtside|bench|street clothes|press conference|shoes?|sneaker|commercial|camp|school|college|duke|summer league|workout|getting to know|father|son|history|former|trophy|champions?|champagne|parade|medal|mvp award|ring ceremony|warm-?ups?)\b',re.I)
def roster(): return once('roster',lambda:json.load(open(D+'/kadro.json')))
def pid(name): return next((str(r[0]) for r in roster() if r[1]==name),None)
def team(name): return next((r[2] for r in roster() if r[1]==name),None)
def played(name):   # this season's games, newest first
    return once('log'+name,lambda:log(pid(name)))
def since(name,old=None):   # first and last day his photos show the shirt he wears now; None = he has not played in it yet. old: the team he leaves (a trade card)
    G=played(name);t=old or team(name);end='99999999'
    while old and G and G[0]['team']!=t: end=G[0]['date'][:10].replace('-','');G=G[1:]
    if not G or G[0]['team']!=t: return None
    for x in G:
        if x['team']!=t: break
        d=x['date'][:10].replace('-','')
    if len({x['team'] for x in G})>1: return d,end
    L=once('old'+name,lambda:{(e.get('team')or{}).get('abbreviation') for e in g(W+'athletes/%s/gamelog?season=2026'%pid(name)).get('events',{}).values()}-{'WORLD','STARS','STRIPES','USA','EAST','WEST',None})
    return ('20251015' if L=={t} else d),end
def party(name):   # the night of the Cup final: caps, medals and trophies
    t=teams().get(team(name));return {x['date'][:10].replace('-','') for x in games(t['id']) if x['cup']} if t else set()
def off(day): return '20260213'<=day<='20260217' or '20260620'<=day<='20261002'   # All-Star days and the summer: other shirts, suits
def search(name):   # ESPN's own search: press photos from every story about him
    o={}
    def walk(x):
        if isinstance(x,dict):
            u=x.get('url') or x.get('href') or '';m=isinstance(u,str) and re.search(r'/photo/(\d{4})/(\d{4})/(r\d+(?:_\d+)?)[_.]',u)
            if m: o.setdefault(m[3],dict(url='https://a.espncdn.com/photo/%s/%s/%s.jpg'%m.groups(),day=m[1]+m[2],cap=str(x.get('caption') or x.get('alt') or x.get('name') or ''),heads=[],many=0))
            for v in x.values(): walk(v)
        elif isinstance(x,list):
            for v in x: walk(v)
    for q in(name,name+' game'):
        try: walk(g('https://site.web.api.espn.com/apis/search/v2?type=article&limit=50&query='+urllib.parse.quote(q)))
        except Exception as e: print('search',e)
    return o
def look(items):   # {key:{name:[share of the photo his face takes, other big faces]}} from the small web version; remembered
    J=json.load(open(SEEN)) if os.path.exists(SEEN) else {};N=[(k,v) for k,v in items if k not in J]
    def dl(kv):
        for s in('_1296x729_16-9.jpg','.jpg'):
            try: return kv[0],get(kv[1]['url'].replace('.jpg',s),25,2)
            except Exception: pass
        return kv[0],None
    with T(8) as p: B=list(p.map(dl,N))
    for k,b in B:
        if b is None: continue
        im=cv2.imdecode(np.frombuffer(b,'u1'),1)
        if im is None: continue
        X=faces(im,1300);h=im.shape[0];J[k]={}
        for f in X[:8]:
            w=who(f[2],2)
            if w[0][1]>=SURE-.05 and w[0][1]-w[1][1]>=GAP-.03: J[k][w[0][0]]=[round(f[0][3]/h,3),sum(1 for q in X if q is not f and q[0][3]>.6*f[0][3])]
    if N: json.dump(J,open(SEEN,'w'))
    return J
NOT=re.compile(r"\b(arriv\w+|before (the|a|his|their|an) |prior to|pre-?game|warm(s|ing|-)? ?-?ups?|warms|bench|scorer'?s'? table|poses?|posing|portrait|media day|press conference|interview\w*|practice|shootaround|attends?|sits|seated|sidelines?|street clothes|injured|introduc\w+|ceremon\w+|troph\w+|medal|parade|celebrates? (the|a|their|his) (win|victory|championship|title)|all-star|olympic\w*|team usa|summer league|draft|statue|mural|logo|jersey)\b",re.I)
def game_photo(p,name,old=None):   # '' = a photo from a game, in the shirt he wears now; the photo agency's own note inside the file must say so
    from yerlesim import note
    d,w=note(p['url']);s=since(name,old);t=teams().get(old or team(name)) or {};f=lambda x:unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower();me=f(re.sub(r' (Jr|Sr|II|III|IV)\.?$','',name).split(' ',1)[-1]);W=f(w)
    if not w or not d: return 'no agency note'
    if not s or not s[0]<=d<s[1]: return 'taken on '+d
    if d in party(name) or off(d): return 'not a normal game day '+d
    if me not in W: return 'the note does not name him'
    if f(t.get('nick','?')) not in W: return 'the note does not name his team'
    m=NOT.search(re.split(r'NOTE TO USER|Mandatory',w)[0]);return 'not in a game: '+m[0] if m else ''
def photos(name,old_shirt=None,used=(),enough=14):
    """his photos, best first"""
    d=since(name,old_shirt)
    if not d: return []
    d,end=d;no=party(name)
    def f():
        L=json.load(open(F)) if os.path.exists(F) else {};S=search(name)
        for k,v in S.items(): L.setdefault(k,v)
        last=name.split(' ',1)[-1].replace(' Jr.','');I=[(k,v) for k,v in L.items() if v['day']>='20251015' and (k in S or last in v['cap']+' '.join(v['heads']))];json.dump(L,open(F,'w'),indent=0);return sorted(I,key=lambda x:-int(x[1]['day']))[:90],None
    I=[(k,v) for k,v in once('photos'+name,f)[0] if d<=v['day']<end and v['day'] not in no and not off(v['day']) and not BAD.search(v['cap'])];J=look(I);o=[]
    for k,v in I:
        r=J.get(k,{}).get(name)
        if not r or r[0]<.07 or k in used: continue
        o.append((min(r[0],.26)-.05*r[1]+(.07 if v['day']>='20261015' else 0)+(.03 if v['day']>='20261201' else 0),k,v))
    return [dict(v,key=k) for s,k,v in sorted(o,key=lambda x:-x[0])[:enough]]
