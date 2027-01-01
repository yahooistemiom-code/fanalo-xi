# Breaking news: a story ESPN or another safe source has only just put out. Its age and its words are read again here, right before the drawing.
import re,datetime,unicodedata,html
from veri import g,get,teams
from ortak import *
import duz,arka
BIG={'Stephen Curry','LeBron James','Kevin Durant','Kawhi Leonard','Damian Lillard','Jimmy Butler III','Ja Morant','Jaylen Brown','Kyrie Irving','Anthony Davis','Joel Embiid','Paul George','James Harden','Russell Westbrook','Klay Thompson','Draymond Green','Zion Williamson','Trae Young','Tyrese Haliburton','Jayson Tatum','Giannis Antetokounmpo','Luka Doncic','Nikola Jokic','Victor Wembanyama','Shai Gilgeous-Alexander','Devin Booker','Donovan Mitchell','Anthony Edwards','Jalen Brunson','Cooper Flagg'}
API='https://content.core.api.espn.com/v1/sports/news/'
flat=lambda t:unicodedata.normalize('NFKD',str(t)).encode('ascii','ignore').decode().lower()
FEEDS=dict(realgm='https://basketball.realgm.com/rss/wiretap/0/0.xml',athletic='https://www.nytimes.com/athletic/rss/nba/',cbs='https://www.cbssports.com/rss/headlines/nba/',rumors='https://www.hoopsrumors.com/feed')   # the safe ones; an address never comes in with a job
def feed(src,link):   # the same for a story from one of the other safe sources
    from email.utils import parsedate_to_datetime as D
    for x in re.split(r'<item[\s>]',get(FEEDS[src]).decode('utf-8','replace'))[1:]:
        if link not in x: continue
        tag=lambda n:(re.findall(r'<%s[^>]*>(.*?)</%s>'%(n,n),x,re.S) or [''])[0]
        plain=lambda t:re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',html.unescape(re.sub(r'<!\[CDATA\[|\]\]>','',t)))))
        return (datetime.datetime.now(datetime.timezone.utc)-D(tag('pubDate').strip())).total_seconds()/60,flat(' '.join(plain(tag(n)) for n in('title','description','content:encoded')).replace('’',"'"))
    raise Exception('the story is not in the feed of %s any more'%src)
def source(i):   # -> minutes since ESPN FIRST posted it (an edited old story keeps its first time), its words
    h=g(API+str(i))['headlines'][0];t=datetime.datetime.fromisoformat(h['originallyPosted'].replace('Z','+00:00'))
    return (datetime.datetime.now(datetime.timezone.utc)-t).total_seconds()/60,flat(html.unescape(' '.join([h.get('headline') or '',h.get('description') or '',re.sub('<[^>]+>',' ',h.get('story') or '')])).replace('’',"'"))
def news(n,used=(),limit=90,check=True):
    if check and n.get('src')!='yahoo':   # Yahoo lets this machine wait for ever; n8n checked the words and reads the story again right before posting
        m,src=feed(n['src'],n['link']) if n.get('src') else source(n['id'])
        if m>limit: raise Exception('old news: %d minutes'%m)
        words=' '.join([n['h1'],n.get('h2') or '',n.get('foot') or '',n['caption']]);miss=[x for x in re.findall(r'\d[\d.,]*\d|\d',flat(words)) if x not in src]+[p for p in n['players'] if flat(last(p)) not in src]
        if miss: raise Exception('not in the story: %s'%miss)
    P=n['players'][:2];tr=n.get('trade');r=row_(P[0])
    if P[0] not in BIG and not(r and r['ppg']>=(9 if tr else 17)): raise Exception('%s is not known widely enough'%P[0])
    if tr and team(P[0]) not in(tr['from'],tr['to']): raise Exception('the roster does not fit the trade: %s'%team(P[0]))
    if tr:
        y=true(P[0]);r=duz.best(P[0],used,tr['from'],quick=True)
        return r and clean(n,P[:1],[arka.logo(r,P[0],tr['to'])],n['caption']+('\n\nHe is averaging %.1f points this season.'%y['ppg'] if y else ''))
    if len(P)==2:
        r=duz.best(P[0],used,quick=True);z=r and duz.best(P[1],used,logo=False,quick=True);o=z and arka.ring(r,P[0],z,P[1])   # the second man in the ring behind him, as on FC (Derin, 1 Jan 2027)
        if o: return dict(clean(n,P[:1],[(o,r[1])],n['caption']),players=P,photos=[r[1],z[1]])
        return r and clean(n,P[:1],[r],n['caption'])
    r=duz.best(P[0],used,quick=True);c=r and not n.get('quote') and arka.club(n['caption'],teams())
    if c: r=arka.logo(r,P[0],c)
    return r and clean(n,P[:1],[r],n['caption'])
def clean(n,P,R,text): return dict(key='%s:%s'%('soz' if n.get('quote') else 'news',n['id']),players=P,photos=[x[1] for x in R],imgs=[x[0] for x in R],html='',text=text,faces=P)
