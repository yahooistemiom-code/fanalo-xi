# Shared by all cards: his best photo that fits, his true season line, short names.
import re,time
from veri import season,avg,once
from foto import photos,game_photo,played,team,pid
from yerlesim import prepare,fit
import tasar as X
END=[time.time()+480]   # no new photo after this moment
FIRST={'LeBron James':'LeBron','Giannis Antetokounmpo':'Giannis'}   # known by the first name
last=lambda n:FIRST.get(n) or re.sub(r' (Jr|Sr|II|III|IV)\.?$','',n).split(' ',1)[-1]
NEED=945
def picks(name,geos,used=(),old=None,tries=14,test=None):   # -> (prepared photo, place on the card, photo key), best first
    for p in photos(name,old,used)[:tries]:
        if time.time()>END[0]: return
        try:
            no=game_photo(p,name,old)
            if no: print('  ',p['key'],no);continue
            q=prepare(p['url'],name)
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
ONE=((540,120,272),(540,128,245),(540,136,222))   # his face is about a fifth of the card, as on the cards Derin approved
def one(name,used=(),old=None): return pick(name,ONE,used,old)
def shape(q,at):   # where he is on the card, quarter size
    import numpy as np,cv2
    from PIL import Image
    from yerlesim import C
    x,y,s=at;a=np.asarray(Image.open(C+'/'+q['key']+'.png'))[...,3];M=np.float32([[s/4,0,x/4],[0,s/4,y/4]]);return cv2.warpAffine(a,M,(270,225),flags=cv2.INTER_AREA)>100
def apart(a,b):   # two men side by side: shoulders may meet, but nothing lies over the other's head and neck
    A,B=shape(*a[:2]),shape(*b[:2]);o=(A&B).sum()
    def head(M,q,at): x,y,s=at;c,t,h=x+q['cx']*s,y+q['top']*s,q['hh']*s;return M[max(0,int((t-.1*h)/4)):int((t+1.3*h)/4),max(0,int((c-.62*h)/4)):int((c+.62*h)/4)].any()
    return o<=.11*min(A.sum(),B.sum()) and not head(A,*b[:2]) and not head(B,*a[:2]) and A[:,180:].sum()<.06*A.sum() and B[:,:90].sum()<.06*B.sum()
def two(a,b,used=(),old=(None,None)):
    A=[]
    for r in picks(a,((268,165,228),(275,172,208),(280,178,190)),used,old[0]):
        A.append(r)
        if len(A)==2: break
    if A:
        for z in picks(b,((812,165,228),(805,172,208),(800,178,190)),used,old[1]):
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
