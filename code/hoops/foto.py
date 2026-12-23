# Free photos of one player, newest first: ESPN press photos from his own news. No AI: the words must name HIM and nobody else.
import re,sys,json,os
D=os.environ.get('HOOPS_DATA') or os.path.dirname(os.path.abspath(__file__))
from veri import g,W
SEASON='20261018'
strip=lambda s:s.replace('č','c').replace('ć','c').replace('ñ','n').replace('é','e')
OLD=re.compile(r'\b(revisiting|history|years (?:of|ago)|career|former|all-time|legacy|compares?|throwback|remember|father|shoes?|signature|Nike)\b',re.I)
BAD=re.compile(r'\b(reacts? to (?:a )?(?:injur|loss)|injur|surger|jersey swap|logo|graphic|illustration|podcast|rankings?|grades?|mugshot|court(?:house|room)|arrest|suit)\b',re.I)
ROST=[(n,t) for _,n,t,_ in json.load(open(D+'/kadro.json'))]
COMMON='will green white black brown young love day king long rose bell fox wells ball best smart hart strong battle'.split()
def others(text,name):   # every other NBA player the words mention
    low=strip(text);me=strip(name).split(' ',1)[-1].replace(' Jr.','');o=set()
    for n,_ in ROST:
        n=strip(n)
        if n==strip(name): continue
        l=n.split(' ',1)[-1].replace(' Jr.','').replace(' III','').replace(' II','')
        if n in low or (l!=me and l.lower() not in COMMON and len(l)>3 and re.search(r'\b'+re.escape(l)+r'\b',low)): o.add(n)
    return o
def photos(name,since=SEASON,L=None):
    """library photos whose words mention him at all, best words first. WHO is in the photo is decided by the face check (yuz.py), never by the words."""
    L=L or json.load(open(D+'/arsiv.json'));full=strip(name);last=full.split(' ',1)[-1].replace(' Jr.','');o=[]
    for k,v in L.items():
        h=' '.join(strip(x) for x in v['heads']);cap=strip(v['cap']);w=cap+' '+h
        if v['day']<max(since,SEASON) or (OLD.search(h) and not re.search(re.escape(full)+r'\b.{0,8} of the ',cap)) or BAD.search(cap) or not re.search(r'\b'+re.escape(last)+r'\b',w): continue
        o.append(dict(key=k,url=v['url'],day=v['day'],score=(2 if full in cap else 0)+(1 if last in h else 0),cap=v['cap'][:110],head=h[:90]))
    return sorted(o,key=lambda x:(-x['score'],-int(x['day'])))
if __name__=='__main__':
    for n in sys.argv[1:]: P=photos(n);print('##',n,len(P));[print('  ',p['score'],p['day'],p['key'],'|',p['cap'][:70],'|',p['head'][:60]) for p in P[:7]]
