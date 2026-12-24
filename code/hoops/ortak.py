# Shared by all cards: his best photo that fits, his true season line, short names.
import re,time
from veri import season,avg,once
from foto import photos,played,team,pid
from yerlesim import prepare,fit
import tasar as X
END=[time.time()+480]   # no new photo after this moment
last=lambda n:re.sub(r' (Jr|Sr|II|III|IV)\.?$','',n).split(' ',1)[-1]
NEED=945
def picks(name,geos,used=(),old=False,tries=6,test=None):   # -> (prepared photo, place on the card, photo key), best first
    for p in photos(name,old,used)[:tries]:
        if time.time()>END[0]: return
        try: q=prepare(p['url'],name)
        except Exception as e: print('  ',p['key'],type(e).__name__,str(e)[:80]);continue
        if not q['ok']: print('  ',p['key'],q['why']);continue
        if test:
            if test(q): yield q,p['key']
            else: print('  ',p['key'],'does not fit the ring')
            continue
        for g in geos:
            f=fit(q,*g,NEED)
            if f: yield q,f,p['key'];break
        else: print('  ',p['key'],'does not fit')
def pick(name,*a,**k):
    r=next(picks(name,*a,**k),None)
    if not r: print('no photo of',name)
    return r
def side(q,at):   # the mark goes where he is not
    x,y,s=at;return 'right' if x+q['left']*s<140 and x+q['right']*s<930 else 'left'
ONE=((540,112,250),(540,120,215),(540,130,185))
def one(name,used=(),old=False): return pick(name,ONE,used,old)
def shape(q,at):   # where he is on the card, quarter size
    import numpy as np,cv2
    from PIL import Image
    from yerlesim import C
    x,y,s=at;a=np.asarray(Image.open(C+'/'+q['key']+'.png'))[...,3];M=np.float32([[s/4,0,x/4],[0,s/4,y/4]]);return cv2.warpAffine(a,M,(270,225),flags=cv2.INTER_AREA)>100
def apart(a,b):   # two men side by side: hardly an arm of one over the other
    A,B=shape(*a[:2]),shape(*b[:2]);o=(A&B).sum();return o<=.045*min(A.sum(),B.sum()) and A[:,165:].sum()<.05*A.sum() and B[:,:105].sum()<.05*B.sum()
def two(a,b,used=(),old=(False,False)):
    A=[]
    for r in picks(a,((280,170,200),(280,180,170)),used,old[0]):
        A.append(r)
        if len(A)==2: break
    if A:
        for z in picks(b,((800,170,200),(800,180,170)),used,old[1]):
            for r in A:
                if apart(r,z): return r,z
            print('   arms over each other')
    return None
def row_(name): return once('rows',lambda:{r['name']:r for r in season()}).get(name)
def true(name):   # his season line, only when the table and his own game log say the same
    r=row_(name);G=played(name)
    if not r or not G: return None
    if r['gp']!=len(G) or any(int(r[k])!=sum(x[k] for x in G) for k in('pts','reb','ast','blk','stl')): print('numbers differ:',name,r['gp'],len(G));return None
    n=len(G);return dict(r,G=G,ppg=r['pts']/n,rpg=r['reb']/n,apg=r['ast']/n)
def out(key,players,photo,html,text,faces): return dict(key=key,players=players,photos=photo,html=html,text=text,faces=faces)
