# Two names side by side: two photos, no emblem, the numbers in two columns. Every number is counted from ESPN's own tables.
import itertools,datetime
from veri import *
import kare
from sonuc import out
# widths of the letters in X's own font (measured on 28 Dec 2026, 1000 = the letter size), so that the second column stands straight under its photo
CW=dict(zip(' 0123456789.-ABCDEFGHIJKLMNOPQRSTUVWXYZ:\'',(226,663,448,589,594,641,601,604,524,610,604,270,458,672,655,690,724,572,531,735,738,270,397,663,534,871,733,770,618,770,646,632,599,718,644,933,643,613,575,270,223)))
def table(a,b,rows,head):   # as the big accounts write it: two columns, the left one for the left photo
    one=lambda v,u:('%s %s'%(v,u[:-1] if str(v)=='1' and u.endswith('S') else u)).strip();nm=lambda n:flat(last(n)).upper();w=lambda t:sum(CW.get(c,650) for c in t)
    rows=[r for r in rows if w(one(r[0],r[2]))+1500+w(one(r[1],r[2]))<=19300]   # a phone shows about 20,000 of these in one line: a longer row would break the columns
    L,R=[[nm(n)+':']+[one(r[i],r[2]) for r in rows] for i,n in enumerate((a,b))];c=max(max(map(w,L))+1500,9500)
    while c+max(map(w,R))>20000 and c>max(map(w,L))+700: c-=100
    return head+' 🔥\n\n'+'\n'.join(l+' '*round((c-w(l))/CW[' '])+r for l,r in zip(L,R))
def drivers(a,b):   # two drivers over the whole season: only races both of them started
    R=[r for r in races() if a in r['race'] and b in r['race']];Q=[r for r in R if a in r['qual'] and b in r['qual']]
    if len(R)<5: return None
    f=lambda n:dict(wins=sum(r['race'][0]==n for r in R),pod=sum(n in r['race'][:3] for r in R));A,B=f(a),f(b);S=standings()
    qa=sum(r['qual'].index(a)<r['qual'].index(b) for r in Q);ra=sum(r['race'].index(a)<r['race'].index(b) for r in R);P=lambda n:'%g'%S[n][1]
    rows=[(P(a),P(b),'POINTS'),(A['wins'],B['wins'],'WINS'),(A['pod'],B['pod'],'PODIUMS'),(ra,len(R)-ra,'RACES AHEAD'),(qa,len(Q)-qa,'QUALIS AHEAD')]
    rows=[r for r in rows if not(r[0]==r[1]==0)]
    return rows,'%d F1 SEASON'%season()
def players(a,b):
    A,B=career(a),career(b);W=ranks(tour(a))
    return [('WORLD NO. %d'%W[a][0],'WORLD NO. %d'%W[b][0],''),(A['titles'],B['titles'],'TITLES'),(A['won'],B['won'],'WINS'),(A['lost'],B['lost'],'LOSSES')],'CAREER SO FAR'
F1=[('Lewis Hamilton','Charles Leclerc'),('Kimi Antonelli','George Russell'),('Lando Norris','Oscar Piastri'),('Kimi Antonelli','Max Verstappen'),('Max Verstappen','Lewis Hamilton'),('Max Verstappen','Lando Norris'),('Kimi Antonelli','Lewis Hamilton'),('Lando Norris','Charles Leclerc')]
TENNIS=[('Jannik Sinner','Carlos Alcaraz'),('Aryna Sabalenka','Iga Swiatek'),('Coco Gauff','Iga Swiatek'),('Alexander Zverev','Jannik Sinner'),('Novak Djokovic','Carlos Alcaraz'),('Elena Rybakina','Aryna Sabalenka'),('Naomi Osaka','Coco Gauff'),('Taylor Fritz','Ben Shelton'),('Alexander Zverev','Daniil Medvedev'),('Novak Djokovic','Jannik Sinner')]
def pairs(avoid=(),rest=()):   # what may be shown today, the closest and biggest first; the sport that was not shown last comes first
    prev=next((k for k in avoid if k.startswith('ikili:')),'');o=[]
    for s,L in(('f1',F1),('t',TENNIS)):
        for i,(a,b) in enumerate(L):
            k='ikili:%s-%s-%s'%(s,last(a).lower(),last(b).lower())
            if k in avoid or a in rest or b in rest: continue
            o.append((i+(3.5 if prev.startswith('ikili:'+s) else 0),k,s,a,b))
    return sorted(o)
HAPPY=('celebrat','reacts','podium','poses','smil','trophy','wins')
def pair(avoid=(),rest=(),used=(),only=None):
    for _,k,s,a,b in pairs(avoid,rest)[:6]:
        if only and k!=only: continue
        try: d=drivers(a,b) if s=='f1' else players(a,b)
        except Exception as e: print(k,'numbers:',e);continue
        if not d: continue
        rows,head=d
        p=kare.best(a,used,None,HAPPY,ratio=.8,logo=False,look=3,plain=True);q=p and kare.best(b,list(used)+[p[1]],None,HAPPY,ratio=.8,logo=False,look=3,plain=True)
        if not q: continue
        yield out(k,[a,b],[p,q],table(a,b,rows,head))
