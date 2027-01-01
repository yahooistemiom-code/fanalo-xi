# The football desk's own card box draws for Sports (Derin, 1 Jan 2027: "FC'ye benzemiyor, bir FC ile konus"). Nothing in code/fc is changed: it is copied to a
# temporary folder on the runner and run there as it is. So the big emblem, the big ring, the man who steps aside and the two-photo post are exactly FC's.
# This file only says WHICH look a story gets (the same order as kod/kartsec.mjs of the football desk) and brings our checked photos.
import os,re,json,base64,shutil,subprocess,tempfile,time
from concurrent.futures import ThreadPoolExecutor as T
import numpy as np
from PIL import Image
import foto,arka
from veri import flat,sport,shirt,PATH
from foto import C
H=os.path.dirname(os.path.abspath(__file__));FC=H+'/../fc';PY=os.environ.get('FC_PY','');BOX=[None]
def box():   # FC's folder once per run; the emblems of the NBA beside the football ones; our logo as small as on every other Sports picture
    if BOX[0]: return BOX[0]
    d=tempfile.mkdtemp()+'/fc';shutil.copytree(FC,d)
    for f in('klasik','motor'):
        p=d+'/kart/%s.mjs'%f;s=open(p).read();open(p,'w').write(re.sub(r'\.logo\{left:\d+px;top:\d+px;width:\d+px\}','.logo{left:54px;top:52px;width:74px}',s))
    L=H+'/../hoops/assets/logo/'
    for f in os.listdir(L):
        if f.endswith('.png'): shutil.copy(L+f,d+'/kart/arma/nba-'+f[:-4].lower()+'.png')
    for f in os.listdir(L+'dark'):
        if f.endswith('.png'): shutil.copy(L+'dark/'+f,d+'/kart/arma/nba-'+f[:-4].lower()+'-beyaz.png')
    BOX[0]=d;return d
_K={}
def clubs(sp):   # words -> emblem
    if sp=='nba': return {k:'nba-'+v.lower() for k,v in arka.NBA.items()}
    if sp!='football': return {}
    if not _K: _K.update({k.replace('-',' '):k for k in json.load(open(FC+'/kart/kulup.json')) if len(k)>5 and not k.startswith('milli')});_K.update(arka.FB)
    return _K
def named(t,sp):   # the clubs of this line in their order, longest names first ("inter miami" is not "inter milan")
    M=clubs(sp);o={}
    for w in sorted(M,key=len,reverse=True):
        for m in re.finditer(r'(?<![\w-])%s(?![\w-])'%re.escape(w),t):
            if not any(a<m.end() and m.start()<b for a,b in o.values()): o.setdefault(M[w],(m.start(),m.end()))
    return sorted(o,key=lambda k:o[k])
def own(name):
    s=shirt(name) if sport(name) in PATH else None;M=clubs(sport(name))
    return next((c for w in (s[0] if s else []) for c in named(flat(w),sport(name))),None)
NO=r'\b(reject\w*|refus\w*|snub\w*|declin\w*|turn(?:s|ed)? down)\b'
def looks(n,P):   # the looks of this story, the best first; the plain photo is always the last one
    sp=sport(P[0]);t=flat(n['caption'].split('\n')[0]);C_=named(t,sp);me=own(P[0]);L=[];add=lambda **k:L.append(dict(man=0,**k));pair=sp=='football'   # the club's own picture exists for football only
    other=next((c for c in C_ if c!=me),None);new=arka.club(n['caption'],sp) if n['kind']=='news' else None;new=new and clubs(sp).get(new[1])
    if n.get('ring'):   # one speaks about the other: the ring. Two equals in one story: two photos of the same size
        if n['kind'] not in('said','quote'): add(t='cift',two=1)
        add(t='halka',two=1)
    elif n['kind'] in('said','quote'): C_[:1] and add(t='arma',crest=C_[0])
    elif re.search(NO,t) and other: add(t='arma',crest=next((c for c in named(t[re.search(NO,t).end():],sp) if c!=me),other),carpi=True)
    elif new and new!=me:
        if pair: add(t='cift',crest=new)
        add(t='arma',crest=new)
    elif new: add(t='arma',crest=new)
    elif n['kind'] in('news','record'):
        if other and me and pair: add(t='cift',crest=other)
        if me and me in C_: add(t='arma',crest=me)
        elif other: add(t='arma',crest=other)
    add(t='temiz');return L
def face(name):   # our measured face of this person, in the box's own writing
    from yuz import known;import yuz
    if not known(name): foto.photos(name)
    if not known(name): return None
    N,V=yuz._P;return base64.b64encode((V[list(N).index(name)]*127).round().astype('i1').tobytes()).decode()
CALM=re.compile(r'\b(train(s|ing)|warm(s|ing)?[- ]?up|press conference|arriv\w+|bench|inspects?)\b',re.I)   # a photo from the match goes first
def shots(name,used,day,words,most=26,club=False):   # club: an emblem stands beside this person, so no shirt of the country (Bellingham, 1 Jan 2027); press photos that may stand for this person: date, team and caption are checked here, as for every Sports photo
    o={}
    for wide in (None,foto.WIDE,foto.ANY):
        if wide is not None:
            if len(o)>=(4 if wide is foto.ANY else 16) or sport(name) not in PATH or club and wide is foto.ANY: break   # the shirt of the country only when there is hardly another photo
            wide[0]=True
        try:
            L=[p for p in foto.photos(name,used,day,words) if p['key'] not in o][:most]
            def ok(p):
                try: return p if not foto.fits(p,name,day) else None
                except Exception: return None
            with T(8) as x: G=[p for p in x.map(ok,L) if p]
            for p in G: o.setdefault(p['key'],dict(u='file://'+C+'/'+p['key']+'.jpg',b=(p.get('cap') or '')[:110],s='',on=0 if CALM.search(p.get('cap') or '') else 1))
        finally:
            if wide is not None: wide[0]=False
    print('   %s: %d photos for the box'%(name,len(o)));return list(o.values())[:most]
def card(n,P,used=(),pics=None,day=None,words=()):   # -> dict(t, imgs, photos) or None
    if not PY or not os.path.exists(PY): print('   box: not on this machine');return None
    t0=time.time();L=looks(n,P);two=any(k.get('two') for k in L);who=P[:1]+([n['ring']] if two else []);V=[face(x) for x in who]
    if V[0] is None: print('   box: no face of',P[0]);return None
    if two and V[1] is None: L=[k for k in L if not k.get('two')];who=who[:1];V=V[:1]
    F=[pics if pics is not None else shots(P[0],used,day,words,club=any(k.get('crest') for k in L))]+[shots(x,used,None,()) for x in who[1:]]
    if len(F)>1 and not F[1]: L=[k for k in L if not k.get('two')];F=F[:1];who=who[:1];V=V[:1]
    d=tempfile.mkdtemp();json.dump(dict(donus=None,klasik=True,adet=1,tur=2,bakis=False,sure=170,kisi=[dict(ad=x,v=[v]) for x,v in zip(who,V)],foto=F,kart=L),open(d+'/is.json','w'));print('   looks:',[k['t']+(':'+k['crest'] if k.get('crest') else '') for k in L])
    try: r=subprocess.run([PY,box()+'/kutu.py',d+'/is.json',d+'/o'],capture_output=True,text=True,timeout=330,env={**{k:v for k,v in os.environ.items() if k not in('JOB','PYTHONPATH','PYTHONHOME','LD_LIBRARY_PATH','pythonLocation')}})
    except subprocess.TimeoutExpired: print('   box: too slow');return None
    print('\n'.join('   | '+re.sub(r'file://\S+','[photo]',x)[:190] for x in (r.stdout+('' if os.path.exists(d+'/o/sonuc.json') else r.stderr[-600:])).split('\n') if x.strip()))
    if not os.path.exists(d+'/o/sonuc.json'): return None
    S=json.load(open(d+'/o/sonuc.json'))
    for x in (S.get('dene') or [])[:8]: print('   gate:',str(x)[:150])
    if not S.get('kart'): print('   box: no card,',S.get('neden'));return None
    k=S['kart'][0];I=[Image.open(k[a]).convert('RGB') for a in('jpg','jpg2') if k.get(a)];print('   box: %s in %ds'%(k['t'],time.time()-t0))
    return dict(t=k['t'],imgs=I,photos=[f['u'].split('/')[-1].split('.')[0] for f in k['foto']],second=bool((k.get('spec') or {}).get('two')))
