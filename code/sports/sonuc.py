# Big results, told by code from ESPN's own tables: the winner of a Grand Prix, a tennis final, a favourite who falls at a Grand Slam. No AI writes here.
import datetime
from veri import *
import kare
FLAG='Australian Open|French Open|Roland Garros|Wimbledon|US Open';BIG='ATP Finals|WTA Finals|Indian Wells|BNP Paribas|Miami|Monte|Madrid|Rome|Internazionali|Canad|Toronto|Montreal|Cincinnati|Shanghai|Paris|Six Kings|United Cup|Beijing|China Open|Wuhan|Doha|Qatar|Dubai|Barcelona|Queen|Halle|Stuttgart|Tokyo|Vienna|Basel'
nth=lambda n:'%d%s'%(n,'th' if 10<=n%100<=20 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th'))
def out(key,names,pics,text): return dict(key=key,players=names,photos=[p[1] for p in pics],imgs=[p[0] for p in pics],faces=names,text=text)
def race_text(R,i):   # R: all races of the year so far, i: this one
    r=R[i];w=r['race'][0];S=R[:i+1];wins=sum(x['race'][0]==w for x in S);row=0
    for x in reversed(S):
        if x['race'][0]!=w: break
        row+=1
    up=r['qual'].index(w)+1 if w in r['qual'] else None;T='%s wins the %s. 🏆'%(w,r['name'])
    if up and up>=6: T='%s qualified %s at the %s.\n\nThen came the race: 1st. 🏆'%(w,nth(up),r['name'])   # ESPN gives qualifying, not the grid after penalties: only "qualified" is safe
    before=sum(x['race'][0]==w for x in S[:-1])
    if row>=3: more='That is %d wins in a row. 🤯'%row
    elif wins==1 and i>=3: more='It is the first win of the season for %s.'%last(w)
    elif wins>=2: more='Win number %d in %d races this year.'%(wins,len(S))
    else: more='%s\n%s\n%s'%tuple('%d. %s'%(k+1,n) for k,n in enumerate(r['race'][:3]))
    return T+'\n\n'+more
def race(day,used=(),near=True):   # the Grand Prix that ended on this day (UTC)
    R=races();i=next((k for k,x in enumerate(R) if x['day']==day),None)
    if i is None: raise Exception('no finished race on '+day)
    w=R[i]['race'][0];p=kare.best(w,used,(day,day) if near else None,('win','podium','celebrat','first'),plain='win') or near and kare.best(w,used,None,('win','podium'),plain='win');return p and out('sonuc:f1-'+R[i]['id'],[w],[p],race_text(R,i))
def level(m):   # how big is this match? 3 = final of a big one, 2 = shock at a Grand Slam, 0 = leave it
    import re
    W=ranks(m['tour']);a,b=W.get(m['win'],(999,))[0],W.get(m['lose'],(999,))[0];slam=m['major'] or re.search(FLAG,m['event'])
    if m['status']!='STATUS_FINAL': return 0   # a walkover or a retirement needs other words
    if m['round']=='Final': return 3 if slam or (re.search(BIG,m['event']) and min(a,b)<=15) else 0
    if slam and b<=4 and a>=20: return 2
    if slam and m['round'] in('Semifinal','Semifinals') and max(a,b)<=6: return 1
    return 0
def title(n):   # short names people use
    for k,v in(('Roland Garros','the French Open'),('French Open','the French Open'),('Australian Open','the Australian Open'),('US Open','the US Open'),('Wimbledon','Wimbledon'),('ATP Finals','the ATP Finals'),('WTA Finals','the WTA Finals'),('Indian Wells','Indian Wells'),('BNP Paribas Open','Indian Wells'),('Miami','the Miami Open'),('Monte','the Monte-Carlo Masters'),('Madrid','the Madrid Open'),('Internazionali','the Italian Open'),('Italian','the Italian Open'),('Cincinnati','the Cincinnati Open'),('Shanghai','the Shanghai Masters'),('Paris Masters','the Paris Masters'),('Canad','the Canadian Open'),('Six Kings','the Six Kings Slam')):
        if k in n: return v
    return ('the ' if re.search(r'(Open|Championships?|Cup|Masters|Finals)$',n) else '')+n
def match_text(m):
    W=ranks(m['tour']);b=W.get(m['lose'],(999,))[0];t=title(m['event']);foe=('world No. %d '%b if b<=10 else '')+m['lose'];sets=len(m['score'].split(', '))
    if m['round']=='Final': return '%s wins %s. 🏆\n\n%s against %s.'%(m['win'],t,m['score'],foe)
    if level(m)==2: return 'World No. %d %s is out of %s. 😳\n\n%s wins %s.'%(b,m['lose'],t,m['win'],m['score'])
    return '%s is in the final of %s. 🔥\n\n%s against %s.'%(m['win'],t,m['score'],foe)
def match(t,i,day,used=(),near=True):
    m=next((x for x in matches(t,day) if x['id']==str(i)),None)
    if not m: raise Exception('the match is not in the table')
    if not level(m): return None
    hero=m['lose'] if level(m)==2 and not known_(m['win']) else m['win'];d=(day,str(int((datetime.datetime.strptime(day,'%Y%m%d')+datetime.timedelta(1)).strftime('%Y%m%d'))))
    p=kare.best(hero,used,d if near else None,('win','trophy','celebrat','final','champion') if hero==m['win'] else ('loss','los','react'),plain='win' if hero==m['win'] else 'calm') or near and kare.best(hero,used,None,('win',),plain='win' if hero==m['win'] else 'calm');return p and out('sonuc:t-'+m['id'],[hero]+[n for n in(m['win'],m['lose']) if n!=hero],[p],match_text(m),)|dict(faces=[hero])
def known_(n):
    from yuz import known
    return known(n)
