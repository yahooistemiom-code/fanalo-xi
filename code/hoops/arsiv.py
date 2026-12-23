# The photo library: every ESPN press photo from the league, team and top-player feeds, kept with its words. Run daily; it only grows.
import re,json,os,sys
from concurrent.futures import ThreadPoolExecutor as T
from veri import *
D=os.environ.get('HOOPS_DATA') or os.path.dirname(os.path.abspath(__file__));F=D+'/arsiv.json'
N=S+'v2/sports/basketball/nba/news?limit=50'
def harvest():
    L=json.load(open(F)) if os.path.exists(F) else {}
    urls=[N]+[N+'&team=%d'%i for i in range(1,31)]
    ids=set()
    for c in g(S+'v3/sports/basketball/nba/leaders?limit=25')['leaders']['categories']:
        if c['name'] in('pointsPerGame','assistsPerGame','reboundsPerGame','blocksPerGame','stealsPerGame','3PointsMadePerGame'): ids|={x['athlete']['id'] for x in c['leaders'][:25]}
    urls+=[W+'athletes/%s/overview'%i for i in sorted(ids)]
    def one(u):
        try: d=g(u)
        except Exception as e: return []
        A=d.get('articles') or d.get('news') or [];return A.get('articles',[]) if isinstance(A,dict) else A
    with T(4) as p: R=list(p.map(one,urls))
    for A in R:
        for a in A:
            im=[x for x in a.get('images') or [] if '/photo/' in x.get('url','')]
            for x in im:
                m=re.search(r'/photo/(\d{4})/(\d{4})/(r\d+(?:_\d)?)_',x['url'])
                if not m: continue
                q=L.setdefault(m[3],dict(url='https://a.espncdn.com/photo/%s/%s/%s.jpg'%(m[1],m[2],m[3]),day=m[1]+m[2],cap='',heads=[],many=0))
                c=x.get('caption') or x.get('alt') or ''
                if len(c)>len(q['cap']): q['cap']=c
                h=a.get('headline','')
                if h not in q['heads']: q['heads'].append(h)
                q['many']=max(q['many'],len(im))
    json.dump(L,open(F,'w'),indent=0);return L
if __name__=='__main__':
    L=harvest();print(len(L),'photos;',sum(bool(q['cap']) for q in L.values()),'with a caption;',sum(q['day']>='20261018' for q in L.values()),'this season')
