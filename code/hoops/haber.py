# Breaking news: a story ESPN has only just put out. Its age and its words are read again here, right before the drawing.
import re,datetime,unicodedata,html
from veri import g,teams
from ortak import *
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
        r=one(P[0],used,tr['from']);y=true(P[0])
        foot='%.1f points a game this season'%y['ppg'] if y else ''
        if r: return out('news:%s'%n['id'],P[:1],[r[2]],X.card(r[0],r[1],X.TEAM[tr['to']],X.t_trade(P[0].upper(),teams()[tr['from']]['nick'].upper(),teams()[tr['to']]['nick'].upper(),foot,X.TEAM[tr['to']][0]),side=side(*r[:2])),n['caption']+('\n\nHe is averaging %.1f points this season.'%y['ppg'] if y else ''),P[:1])
        return None
    T=lambda:X.t_break(n['h1'].upper(),(n.get('h2') or '').upper(),n.get('foot'))
    if len(P)==2:
        r=pick(P[0],((365,190,228),(372,195,205),(380,200,185)),used);z=r and pick(P[1],(),used,test=X.ring_ok)
        if z: return out('news:%s'%n['id'],P,[r[2],z[1]],X.card(r[0],r[1],X.RED,T(),mid=X.ring(z[0],bg='radial-gradient(circle at 50% 35%,#4a4f5c,#14161c)'),t=.75),n['caption'],P)
    r=one(P[0],used)
    return r and out('news:%s'%n['id'],P,[r[2]],X.card(r[0],r[1],X.RED,T(),t=.75,side=side(*r[:2])),n['caption'],P[:1])
