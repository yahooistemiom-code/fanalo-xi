# A story from a safe source. n8n has checked the words; here the right photo is found. Without a fitting photo there is no post.
import datetime
from veri import *
import kare
from sonuc import out
def news(n,used=()):
    P=[p for p in n['players'] if sport(p)][:3]
    if not P: raise Exception('nobody we can recognise: %s'%n['players'])
    kind=n['kind'];t=datetime.datetime.fromtimestamp(n['first']/1000,datetime.timezone.utc);day=lambda k:(t+datetime.timedelta(k)).strftime('%Y%m%d');words=[flat(w) for w in n.get('words') or []];key='haber:%s:%s'%(kind,n['id'])
    if kind=='moment' and len(P)>=2:   # everybody in one picture, taken at that moment
        p=kare.moment(P,used,(day(-2),day(0)),words);return p and dict(out(key,P,[p],n['caption']),faces=[],group=P)
    near=(day(-2),day(0)) if kind in('moment','look','result') else None   # these three live from the picture of that very day
    p=kare.best(P[0],used,near,words,look=2,good=1.2);return p and dict(out(key,P,[p],n['caption']),faces=P[:1])
