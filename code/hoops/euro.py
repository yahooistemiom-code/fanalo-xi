# EuroLeague: who plays there, the official portraits for the face check, the clubs. Free official numbers, no key.
import os,re,io,unicodedata
from PIL import Image
from veri import g,get,once
H=os.path.dirname(os.path.abspath(__file__));API='https://api-live.euroleague.net/';SEASON='E2026'
CLUBS=dict(IST='Efes',MIL='Milan|Milano',BES='Besiktas',RED='Crvena Zvezda|Red Star',DUB='Dubai',BAR='Barcelona|Barca',MUN='Bayern',ULK='Fenerbahce',HTA='Hapoel',BAS='Baskonia',ASV='ASVEL|Villeurbanne',TEL='Maccabi',OLY='Olympiacos',PAN='Panathinaikos',PRS='Paris',PAR='Partizan',MAD='Real Madrid',PAM='Valencia',VIR='Virtus|Bologna',ZAL='Zalgiris')
flat=lambda t:unicodedata.normalize('NFKD',str(t)).encode('ascii','ignore').decode().lower()
bare=lambda n:re.sub(r'[^a-z ]','',re.sub(r' (jr|sr|ii|iii|iv)\.?$','',flat(n).replace('-',' ')))
def men():   # {bare name: row}
    def f():
        o={}
        for p in g(API+'v3/competitions/E/statistics/players/traditional?SeasonMode=Single&SeasonCode=%s&statisticMode=PerGame&limit=400'%SEASON)['players']:
            a,b=(p['player']['name'].split(', ')+[''])[:2];o[bare(b+' '+re.sub(r' (JR|SR|II|III|IV)\.?$','',a))]=dict(name=b+' '+a,pic=p['player']['imageUrl'],tv=p['player']['team']['tvCodes'],pir=p['pir'])
        if len(o)<150: raise Exception('the EuroLeague table looks broken: %d men'%len(o))
        return o
    return once('euro',f)
def clubs(): return once('euroclubs',lambda:{c['code']:dict(tv=c['tvCode']) for c in g(API+'v2/competitions/E/seasons/%s/clubs'%SEASON)['data']})
def named(text): return [c for c,r in CLUBS.items() if re.search(r'\b(%s)\b'%flat(r),flat(text))]
def club_of(name): tv=men()[bare(name)]['tv'];return next((c for c,i in clubs().items() if i['tv']==tv),None)
def crest(c): return [Image.open(p).convert('RGBA') for p in(H+'/assets/logo/euro/%s.png'%c,H+'/assets/logo/euro/%s-w.png'%c) if os.path.exists(p)]   # cut by hand: no sponsor words; seen by eye, 1 Jan 2027
def learn(name):   # his official portrait, and everybody else's, join the face check for this run only
    import numpy as np,cv2,yuz
    from concurrent.futures import ThreadPoolExecutor as T
    M=men()
    if bare(name) not in M: raise Exception('%s is not in the EuroLeague table'%name)
    def f(k):
        try:
            a=Image.open(io.BytesIO(get(M[k]['pic'],20,2))).convert('RGBA');b=Image.new('RGBA',a.size,(200,200,200,255));b.alpha_composite(a);b=b.convert('RGB');b.thumbnail((900,900));F=yuz.faces(np.asarray(b)[...,::-1].copy());return k,F[0][2] if F else None
        except Exception: return k,None
    with T(1) as p: me=f(bare(name))
    if me[1] is None: raise Exception('no official portrait of '+name)
    yuz._P=yuz._P or yuz.portraits();n,V=yuz._P;R=[me]
    def raw(k):
        try: return k,get(M[k]['pic'],20,2)
        except Exception: return k,b''
    with T(8) as p:
        for k,b in p.map(raw,[k for k in M if k!=bare(name)]):
            try:
                a=Image.open(io.BytesIO(b)).convert('RGBA');q=Image.new('RGBA',a.size,(200,200,200,255));q.alpha_composite(a);q=q.convert('RGB');q.thumbnail((600,600));F=yuz.faces(np.asarray(q)[...,::-1].copy())
                if F: R.append((k,F[0][2]))
            except Exception: pass
    if len(R)<150: raise Exception('only %d EuroLeague portraits'%len(R))
    old={bare(x):i for i,x in enumerate(n)};keep=[i for i in range(len(n)) if bare(n[i]) not in {k for k,_ in R}]   # a former NBA man is not his own rival
    yuz._P=([n[i] for i in keep]+[name if k==bare(name) else M[k]['name'] for k,_ in R],np.array([V[i] for i in keep]+[v for _,v in R]));print('faces learned:',len(R))
