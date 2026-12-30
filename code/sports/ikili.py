# Two names side by side: two photos, no emblem, the numbers in two columns. Every number is counted from ESPN's own tables.
import itertools,datetime
from veri import *
import kare
from sonuc import out
# widths of the letters in X's own font (measured on 28 Dec 2026, 1000 = the letter size), so that the second column stands straight under its photo
CW=dict(zip(' 0123456789.-ABCDEFGHIJKLMNOPQRSTUVWXYZ:\'',(226,663,448,589,594,641,601,604,524,610,604,270,458,672,655,690,724,572,531,735,738,270,397,663,534,871,733,770,618,770,646,632,599,718,644,933,643,613,575,270,223)))
KERN={p[:2]:int(p[2:]) for p in '11-40 12-20 13-20 14-30 15-20 17-25 24-25 41-48 47-30 51-32 74-85 AA33 AT-72 AV-54 AW-35 AY-79 AZ27 A1-54 A7-31 A.29 B:-20 CS33 DJ-27 DT-27 DX-20 D.-39 EX23 EZ26 FA-46 FJ-55 FW24 F:-30 F.-126 GA24 G.27 H:-21 I:-21 JJ-20 J:-25 KC-25 KG-25 KO-25 KQ-25 KX32 KZ45 LC-29 LG-29 LJ27 LO-29 LQ-29 LT-88 LU-25 LV-74 LW-52 LY-94 M:-21 N:-21 OJ-21 OT-27 OX-20 O.-31 PA-35 PJ-54 P.-149 QT-27 RZ24 S:-20 TA-72 TC-27 TG-27 TJ-55 TO-27 TQ-27 T:-104 T.-116 UJ-20 U:-25 U.-27 VA-54 VJ-50 VV44 VW53 VY32 V:-51 V.-94 WA-35 WJ-38 WV53 WW54 WY33 W:-35 W.-68 XC-20 XG-20 XO-20 XQ-20 XX39 XZ52 YA-79 YJ-56 YV32 YW33 Y:-68 Y.-122 ZJ24 ZV32 ZW38 ZX49 ZY20 ZZ50 07-23 0.-24 1.-34 4.-20 7.-132 9.-24 .1-97 .6-24 .7-58 .0-24'.split()}   # how much closer two letters stand (measured on x.com, 30 Dec 2026)
def wide(t): return sum(CW.get(c,650) for c in t)+sum(KERN.get(t[i:i+2],0) for i in range(len(t)-1))
def gap(n):   # spaces that are n wide: a thin space (125) or two of them end what whole spaces (226) cannot reach
    return min((' '*k+'\u2009'*t for t in(0,1,2,3) for k in range(1,60)),key=lambda g:(abs(226*g.count(' ')+125*g.count('\u2009')-n)//12,g.count('\u2009')))
def table(a,b,rows,head):   # as the big accounts write it: two columns, the left one for the left photo
    one=lambda v,u:('%s %s'%(v,u[:-1] if str(v)=='1' and u.endswith('S') else u)).strip();nm=lambda n:flat(last(n)).upper();w=wide
    rows=[r for r in rows if w(one(r[0],r[2]))+1500+w(one(r[1],r[2]))<=19300]   # a phone shows about 20,000 of these in one line: a longer row would break the columns
    L,R=[[nm(n)+':']+[one(r[i],r[2]) for r in rows] for i,n in enumerate((a,b))];c=max(max(map(w,L))+1500,9500)
    while c+max(map(w,R))>20000 and c>max(map(w,L))+700: c-=100
    return head+' 🔥\n\n'+'\n'.join(l+gap(c-w(l))+r for l,r in zip(L,R))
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
