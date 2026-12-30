# Free ESPN press photos of one person. WHO is in the photo is decided by the face check; WHEN and WHAT by the agency's own note inside the file.
import re,json,os,io,urllib.parse
from concurrent.futures import ThreadPoolExecutor as T
import numpy as np,cv2
from PIL import Image
import datetime
from veri import g,get,once,D,flat,last,sport,now,season,races,shirt,PATH
from yuz import faces,who,known,learn,again,alone,SURE,GAP
C=D+'/cache';os.makedirs(C,exist_ok=True);SEEN=D+'/yuz.json'
BASE=r'mugshot|court(?:house|room)|arrest\w*|police|funeral|memorial|vigil|logo|graphic|illustration|podcast|statue|mural|wax|movie|premiere|gala|red carpet|draft'
OTHER={'f1':'|soccer|football|golf|basketball','tennis':'|soccer|football|golf|basketball','golf':'|soccer|football|basketball','football':'|arriv\\w*|outfit|jersey swap|shirt number|warm-?ups?|world cup|friendly|legends?|charity|awards?','nba':r'|arriv\w*|outfit|tunnel|jersey swap|media day|all-star|olympic\w*|team usa|summer league|street clothes|bench|sidelines?|warm-?ups?|parade'}
_N={}
def NOT(name): k=sport(name) or 'f1';return _N.setdefault(k,re.compile(r'\b(%s)\b'%(BASE+OTHER[k]),re.I))
WEB=[False]   # True: a trade or a move of these days may use ESPN's own picture of the story when the agency's file is not out yet (then it has no note)
WIDE=[False]  # True: nothing good from this season, then up to a year older, still in the shirt of the same team
ANY=[False]   # True: no photo in the shirt of today, a story of that very moment may show him in another one
def search(name,more=()):   # press photos from every ESPN story about this person -> {key: {url, day, cap}}
    o={}
    def walk(x):
        if isinstance(x,dict):
            u=x.get('url') or x.get('href') or '';m=isinstance(u,str) and re.search(r'/photo/(\d{4})/(\d{4})/(r\d+(?:_\d+)?)[_.]',u)
            if m: o.setdefault(m[3],dict(url='https://a.espncdn.com/photo/%s/%s/%s.jpg'%m.groups(),day=m[1]+m[2],cap=str(x.get('caption') or x.get('alt') or x.get('name') or '')))
            for v in x.values(): walk(v)
        elif isinstance(x,list):
            for v in x: walk(v)
    for q in(name,name+{'f1':' Grand Prix','football':' goal','nba':' game','golf':' golf'}.get(sport(name),' Open'),*(name+' '+m for m in more)):
        try: walk(g('https://site.web.api.espn.com/apis/search/v2?type=article&limit=50&query='+urllib.parse.quote(q)))
        except Exception as e: print('search',e)
    return o
def since(name):   # first day of photos that still look like today: a driver in the overall of this season's team, a tennis player of the last 12 months
    y=season();k=sport(name)
    if k in PATH:
        s=shirt(name);y1=(now()-datetime.timedelta(365)).strftime('%Y%m%d');return (min(s[1],y1) if WIDE[0] else s[1]) if s else (now()-datetime.timedelta(365 if WIDE[0] else 200)).strftime('%Y%m%d')
    if k!='f1': return '%d%s'%(now().year-1,now().strftime('%m%d'))
    return '%d0125'%y if races(y) else '%d0125'%(y-1)
SAD=re.compile(r'\b(?:loses?|lost|loss|losing|defeat(?:ed)? (?:by|to|against)|dejected|frustrat\w*|sad|injur\w*|retires|medical|smash\w*|argu\w*)\b',re.I)
def small(kv):   # the small web version of one photo
    for s in('_1296x729_16-9.jpg','.jpg'):
        try: return kv[0],get(kv[1]['url'].replace('.jpg',s),25,2)
        except Exception: pass
    return kv[0],None
def meet(name,S):   # somebody ESPN has no portrait of (Ben Shelton): learn the face once from captioned photos
    if again(name): return print('portrait of',name,'loaded late')
    I=sorted([(k,v) for k,v in S.items() if v['day']>=('%d0101'%(now().year-4) if sport(name) in PATH else since(name)) and flat(name) in flat(v['cap']) and alone(v['cap'],name)],key=lambda x:x[1]['day'])[-30:];V=[]
    with T(6) as p: B=list(p.map(small,I))
    for (k,v),(_,b) in zip(I,B):
        im=cv2.imdecode(np.frombuffer(b,'u1'),1) if b else None;F=faces(im,1300) if im is not None else []
        if F and F[0][0][3]>.07*im.shape[0] and (len(F)==1 or F[1][0][3]<.6*F[0][0][3]): V.append((v['day'],F[0][2]))
    ok=learn(name,V);print('no portrait of %s: %s from %d of %d photos'%(name,'learned' if ok else 'NOT learned',len(V),len(I)))
    if ok and os.path.exists(SEEN): J=json.load(open(SEEN));json.dump({k:v for k,v in J.items() if k not in S},open(SEEN,'w'))
def look(items):   # {key: {name: [share of the height his face takes, other big faces]}} from the small web version; remembered
    J=json.load(open(SEEN)) if os.path.exists(SEEN) else {};N=[(k,v) for k,v in items if k not in J]
    with T(6) as p: B=list(p.map(small,N))
    for k,b in B:
        im=cv2.imdecode(np.frombuffer(b,'u1'),1) if b else None
        if im is None: continue
        X=faces(im,1300);J[k]={}
        for f in X[:8]:
            w=who(f[2],2)
            if w[0][1]>=.36 and w[0][1]-w[1][1]>=.06: J[k][w[0][0]]=[round(f[0][3]/im.shape[0],3),sum(1 for q in X if q is not f and q[0][3]>.6*f[0][3]),w[0][1]]
    if N: json.dump(J,open(SEEN,'w'))
    return J
def note(url):   # -> [day it was taken, the agency's words]; the photo itself stays in the cache
    k=url.split('/')[-1][:-4];jp=C+'/'+k+'.jpg';t=C+'/'+k+'.note.json'
    if os.path.exists(t) and os.path.exists(jp): return json.load(open(t))
    web=False
    try: raw=open(jp+'.raw','rb').read() if os.path.exists(jp+'.raw') else get(url,60)
    except Exception as x:
        if not WEB[0] or '404' not in str(x): raise
        raw=get(url.replace('.jpg','_1296x1296_1-1.jpg'),60);web=True
    im=Image.open(io.BytesIO(raw));e=im.getexif();w=re.sub(r'\s+',' ',str(e.get(270) or '')).strip();d=str(e.get_ifd(0x8769).get(36867) or '')[:10].replace(':','')
    if not re.fullmatch(r'20\d{6}',d):
        m=re.search(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2}),? (20\d\d)',w);d='%s%02d%02d'%(m[3],'JanFebMarAprMayJunJulAugSepOctNovDec'.index(m[1])//3+1,int(m[2])) if m else ''
    if web: d,w='','WEB'
    im=im.convert('RGB')
    if min(im.size)>=1000: im.thumbnail((5400,5400),Image.LANCZOS)   # the agency's files are about 6000 px wide: a small person in a big photo stays sharp
    im.save(jp,quality=94);json.dump([d,w],open(t,'w'));return [d,w]
def fits(p,name,day=None,free=False):   # '' = this photo may stand for this person now
    d,w=note(p['url'])
    if w=='WEB': return '' if WEB[0] and p['day']>=(now()-datetime.timedelta(4)).strftime('%Y%m%d') and flat(last(name)) in flat(p.get('cap')) and not NOT(name).search(p.get('cap') or '') else 'no note in the file'
    if not d and sport(name)=='tennis' and flat(name) in flat(w or p.get('cap')): d=p['day']   # tennis: the day ESPN put it up is enough; a driver or a footballer could wear the shirt of his old team, a coach could be 15 years younger (Mourinho, 30 Dec 2026)
    if not d: return 'no date in the file'
    w=w or p.get('cap') or ''   # some files carry only a date: then ESPN's own caption must name the person
    if not since(name)<=d: return 'taken on '+d
    if day and not day[0]<=d<=day[1]: return 'not from that day: '+d
    if flat(last(name)) not in flat(w): return 'the note does not name this person'
    s=shirt(name) if sport(name) in PATH else None
    if s and not free and not ANY[0] and not any(re.search(r'\b%s\b'%re.escape(q),flat(w+' '+(p.get('cap') or ''))) for q in s[0]): return 'the note does not name his team'   # the shirt he wears today
    if free: return ''   # a meeting with another sport: football or basketball in the note is right
    m=NOT(name).search(re.split(r'NOTE TO USER|Mandatory',w)[0]);return 'not from the sport: '+m[0] if m else ''
def photos(name,used=(),day=None,words=(),enough=40,free=False,most=110,more=()):   # best first; day: (first, last) for a photo of the event itself; words: of the story, a caption that shares them comes first
    S=once('search'+name,lambda:search(name,more));a=since(name)
    if not known(name): once('meet'+name,lambda:meet(name,S))
    near=lambda v:day is None or day[0]<=v['day']<=str(int(day[1])+1)   # ESPN's folder day can be one day later
    I=sorted([(k,v) for k,v in S.items() if v['day']>=a and near(v) and k not in used and (free or not NOT(name).search(v['cap']))],key=lambda x:(flat(last(name)) not in flat(x[1]['cap']),-int(x[1]['day'])))[:most];J=look(I);o=[]   # captions that name him first: the newest F1 photos are mostly cars and helmets
    for k,v in I:
        r=J.get(k,{}).get(name)
        if not r or r[0]<.06: continue
        o.append((min(r[0],.3)-.05*r[1]+(.05 if r[2]>=SURE else 0)+.03*sum(w in flat(v['cap']) for w in words)+(.05 if v['day']>=now().strftime('%Y')+'0901' else 0)-(.08 if SAD.search(v['cap']) and not set(words)&{'loss','los'} else 0),k,v))
    print('%s: %d photos found, %d in time, face in %d'%(name,len(S),len(I),len(o)))
    return [dict(v,key=k) for _,k,v in sorted(o,key=lambda x:-x[0])[:enough]]
