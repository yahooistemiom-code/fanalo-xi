# Breaking news: a story ESPN has only just put out. Its age and its words are read again here, right before the drawing.
import re,datetime,unicodedata,html
from veri import g,teams
from ortak import *
import duz
BIG={'Stephen Curry','LeBron James','Kevin Durant','Kawhi Leonard','Damian Lillard','Jimmy Butler III','Ja Morant','Jaylen Brown','Kyrie Irving','Anthony Davis','Joel Embiid','Paul George','James Harden','Russell Westbrook','Klay Thompson','Draymond Green','Zion Williamson','Trae Young','Tyrese Haliburton','Jayson Tatum','Giannis Antetokounmpo','Luka Doncic','Nikola Jokic','Victor Wembanyama','Shai Gilgeous-Alexander','Devin Booker','Donovan Mitchell','Anthony Edwards','Jalen Brunson','Cooper Flagg'}
API='https://content.core.api.espn.com/v1/sports/news/'
flat=lambda t:unicodedata.normalize('NFKD',str(t)).encode('ascii','ignore').decode().lower()
def source(i):   # -> minutes since ESPN FIRST posted it (an edited old story keeps its first time), its words
    h=g(API+str(i))['headlines'][0];t=datetime.datetime.fromisoformat(h['originallyPosted'].replace('Z','+00:00'))
    return (datetime.datetime.now(datetime.timezone.utc)-t).total_seconds()/60,flat(html.unescape(' '.join([h.get('headline') or '',h.get('description') or '',re.sub('<[^>]+>',' ',h.get('story') or '')])).replace('’',"'"))
def news(n,used=(),limit=90,check=True):
    if check:
        m,src=source(n['id'])
        if m>limit: raise Exception('old news: %d minutes'%m)
        words=' '.join([n['h1'],n.get('h2') or '',n.get('foot') or '',n['caption']]);miss=[x for x in re.findall(r'\d[\d.,]*\d|\d',flat(words)) if x not in src]+[p for p in n['players'] if flat(last(p)) not in src]
        if miss: raise Exception('not in the story: %s'%miss)
    P=n['players'][:2];tr=n.get('trade');r=row_(P[0])
    if P[0] not in BIG and not(r and r['ppg']>=(9 if tr else 17)): raise Exception('%s is not known widely enough'%P[0])
    if tr and team(P[0]) not in(tr['from'],tr['to']): raise Exception('the roster does not fit the trade: %s'%team(P[0]))
    if tr:
        y=true(P[0]);r=duz.best(P[0],used,tr['from'],quick=True)
        return r and clean(n,P[:1],[r],n['caption']+('\n\nHe is averaging %.1f points this season.'%y['ppg'] if y else ''))
    if len(P)==2:
        r=duz.best(P[0],used,ratio=.875,logo=False,quick=True);z=r and duz.best(P[1],used,ratio=.875,logo=False,quick=True)
        if z: return clean(n,P,[r,z],n['caption'])
    r=duz.best(P[0],used,quick=True)
    return r and clean(n,P[:1],[r],n['caption'])
def clean(n,P,R,text): return dict(key='news:%s'%n['id'],players=P,photos=[x[1] for x in R],imgs=[x[0] for x in R],html='',text=text,faces=P)
