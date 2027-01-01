# A story from a safe source. n8n has checked the words; here the right photo is found. Without a fitting photo there is no post.
import datetime,re
from veri import *
import kare
from sonuc import out
def news(n,used=()):
    P=[p for p in n['players'] if sport(p)][:3]
    if not P: raise Exception('nobody we can recognise: %s'%n['players'])
    kind=n['kind'];t=datetime.datetime.fromtimestamp(n['first']/1000,datetime.timezone.utc);day=lambda k:(t+datetime.timedelta(k)).strftime('%Y%m%d');words=[flat(w) for w in n.get('words') or []];key='haber:%s:%s'%(kind,n['id'])
    if kind=='moment' and len(P)>=2:   # everybody in one picture, taken at that moment
        p=kare.moment(P,used,(day(-2),day(0)),words);return p and dict(out(key,P,[p],n['caption']),faces=[],group=P)
    if kind=='cross' and n.get('person',True):   # both of them in one picture of these days; one of them alone would not tell the story
        G=[P[0],n['other']];p=kare.moment(G,used,(day(-3),day(0)),[flat(last(n['other']))],free=True);return p and dict(out(key,P,[p],n['caption']),faces=[],group=G)
    near=(day(-2),day(0));p=None
    if n.get('yan') and kind!='look':   # the football desk's own box draws (Derin, 1 Jan 2027)
        import fck;b=None
        for when in ((near,None) if kind in('moment','record') and not n.get('pics') else (None,)):
            try: b=fck.card(n,P[:1],used,web_pics(n,P[0],used) if n.get('pics') else None,when,words)
            except Exception as e: print('   box:',type(e).__name__,str(e)[:160]);b=None
            if b: break
        if b: return dict(out(key,P[:1]+([n['ring']] if b['second'] else []),[(i,'') for i in b['imgs']],n['caption']),photos=b['photos'],faces=P[:1],box=b['t'])
    if n.get('pics'):   # ESPN had nothing a moment ago: the photos Google found
        import web,arka;p=web.best(P[0],n['pics'],used,(arka.club(n['caption'],sport(P[0])) or ('',''))[1]);return p and behind(n,P,p,used)
    import foto;foto.WEB[0]=kind=='news' and sport(P[0])=='nba'
    if kind in('moment','look','result','record'): p=kare.best(P[0],used,near,words,look=2,good=1.2)   # these live from the picture of that very day
    if not p and kind!='look': p=kare.best(P[0],used,None,words,look=2,good=1.2,plain='calm' if kind=='news' or kind=='result' and re.search(r'\b(out|lost|loses|beaten|knocked)\b',n['caption'].split('\n')[0]) else 'win' if kind in('result','record','moment') else False)   # otherwise a chosen photo, without the trophy of another event
    if not p and sport(P[0]) in PATH and kind!='look':   # first a photo of last season in the shirt of the same team, then his country's shirt or a suit
        for flag in(foto.WIDE,foto.ANY):
            flag[0]=True
            try: p=kare.best(P[0],used,None,words,look=2,good=1.2,plain='calm' if kind=='news' else True)
            finally: flag[0]=False
            if p: break
    return p and behind(n,P,p,used)

def behind(n,P,p,used):   # the finished post; a club's emblem on a move, the second star of a two-person story in a ring (as on FC and Hoops), else the plain photo
    import arka
    r=dict(out('haber:%s:%s'%(n['kind'],n['id']),P,[p],n['caption']),faces=P[:1])
    if not n.get('yan'): return r   # only the new desk asks for it
    o=n.get('ring');c=None if o else n['kind']=='news' and arka.club(n['caption'],sport(P[0]))
    return arka.add(r,{'ring':o} if o else {'logo':c[0]},used) if o or c else r
def web_pics(n,name,used):   # Google's photos for the box: loaded and with the right shirt; who it is the box sees itself
    import web,arka
    from foto import C
    ok=web.right(name,(arka.club(n['caption'],sport(name)) or ('',''))[1]);o=[]
    if not ok: return []
    L=[p for p in n['pics'][:30] if str(p.get('u') or '').startswith('https://') and web.key(p['u']) not in used and ok(str(p.get('shirt') or ''))]
    from concurrent.futures import ThreadPoolExecutor as T
    with T(8) as x: G=list(x.map(web.load,L))
    for k,z,no in G: print('  ',k,z or no);z and o.append(dict(u='file://'+C+'/'+k+'.jpg',b='',s=''))
    return o
