# Fanalo Hoops card, drawn on a GitHub runner, with no human check afterwards: every card must pass the tests in check() or it is not sent.
# job: { try:['news'|'mile'|'final'|'night'|'tonight'|'number',..], avoid:[keys, newest first], rest:[names], used:[photo keys], game, day, news:{..}, resume }
# answer: { ok, key, players, photos, text, jpg: base64 } or { ok:false, why }. Photos stay on the runner; nothing is stored in the repo.
import os,sys,json,base64,subprocess,shutil,glob,hashlib,urllib.request,io,re,html as _h,itertools
H=os.path.dirname(os.path.abspath(__file__));D=os.environ['HOOPS_DATA'];os.makedirs(D+'/yuz-model',exist_ok=True);os.makedirs(D+'/cache',exist_ok=True);sys.path.insert(0,H)
UA={'User-Agent':'FanaloMatchDesk/1.0'};HF='https://huggingface.co/opencv/%s/resolve/main/%s'
MODELS=[(D+'/yuz-model/face_recognition_sface_2021dec.onnx',HF%('face_recognition_sface','face_recognition_sface_2021dec.onnx'),'0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79'),(D+'/yuz-model/face_detection_yunet_2023mar.onnx',HF%('face_detection_yunet','face_detection_yunet_2023mar.onnx'),'8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4'),(D+'/yuz-model/yolox.onnx',HF%('object_detection_yolox','object_detection_yolox_2022nov.onnx'),'c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063'),(os.path.expanduser('~/.u2net/birefnet-general-lite.onnx'),'https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx','5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333')]
def models():
    from veri import get
    for o,u,sha in MODELS:
        if not os.path.exists(o): os.makedirs(os.path.dirname(o),exist_ok=True);open(o,'wb').write(get(u,240))
        if hashlib.sha256(open(o,'rb').read()).hexdigest()!=sha: os.remove(o);raise Exception('model file changed: '+os.path.basename(o))
def roster():
    from veri import g,S
    from concurrent.futures import ThreadPoolExecutor as T
    def r(i): d=g(S+'v2/sports/basketball/nba/teams/%d/roster'%i);return [(a['id'],a['displayName'],d['team']['abbreviation'],a.get('jersey')) for a in d['athletes']]
    with T(4) as p: R=sum(p.map(r,range(1,31)),[])
    if len(R)<380: raise Exception('roster looks broken: %d men'%len(R))
    old=json.load(open(D+'/kadro.json')) if os.path.exists(D+'/kadro.json') else []
    if {x[0] for x in R}-{x[0] for x in old} and os.path.exists(D+'/portre.npz'): os.remove(D+'/portre.npz')   # new men: learn the faces again
    json.dump(R,open(D+'/kadro.json','w'))
def shot(page):
    from PIL import Image
    C=D+'/cache';shutil.copytree(H+'/assets',C,dirs_exist_ok=True);open(C+'/card.html','w').write(page);png=C+'/card.png'
    if os.path.exists(png): os.remove(png)
    b=next(x for x in(shutil.which('google-chrome'),shutil.which('chromium'),'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome') if x and os.path.exists(x))
    a=[b,'--headless=new','--no-sandbox','--hide-scrollbars','--allow-file-access-from-files','--window-size=1080,1350','--virtual-time-budget=20000','--user-data-dir='+D+'/chrome'];u='file://'+C+'/card.html'
    for _ in range(3):
        dom=subprocess.run(a+['--dump-dom',u],timeout=60,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL).stdout.decode()
        if 'data-ok="1"' in dom: break
    if 'data-ok="1"' not in dom: raise Exception('the page did not finish')
    bad=json.loads(_h.unescape(re.search(r'data-bad="([^"]*)"',dom)[1]))
    subprocess.run(a+['--force-device-scale-factor=2','--screenshot='+png,u],timeout=60,stderr=subprocess.DEVNULL)
    im=Image.open(png).convert('RGB')
    if im.size!=(2160,2700): raise Exception('drawing size %s'%(im.size,))
    return im.resize((1620,2025),Image.LANCZOS),bad
def look(im,name):   # a finished clean photo: he is in it, whole, near the middle, and nobody else is as big
    import numpy as np
    from yuz import faces,who
    a=np.asarray(im)[...,::-1].copy();h,w=a.shape[:2];F=faces(a,1620);v=im.info.get('yan')
    if v: F=[f for f in F if not(v[0]*w<f[0][0]+f[0][2]/2<(v[0]+v[2])*w and v[1]*h<f[0][1]+f[0][3]/2<(v[1]+v[3])*h)]   # the man in the ring was checked when he was put there
    me=[f for f in F if who(f[2],2)[0][0]==name and who(f[2],2)[0][1]>=.42];bad=[]
    if len(me)!=1: return ['no clear face of '+name]
    x,y,q,s=me[0][0]
    if not .1*h<s<.27*h: bad.append('face size %.2f'%(s/h))
    if abs(x+q/2-w/2)>.16*w or y<.04*h: bad.append('he stands at the edge')
    if any(f[0][3]>.65*s for f in F if f is not me[0]): bad.append('a second big face')
    if min(w,h)<790: bad.append('small picture %dx%d'%(w,h))
    if (a[:int(.6*h)].max(2)>60).mean()<.08: bad.append('too dark')
    return bad
def check(im,names):   # the finished card, seen with fresh eyes: the right man, his whole face free, nobody else's
    import numpy as np
    from yuz import faces,who
    a=np.asarray(im)[...,::-1].copy();h,w=a.shape[:2];F=[f for f in faces(a,1620) if f[1]>.7 or f[0][3]>.05*h];bad=[];ok=[]
    for f in F:
        x,y,q,s=f[0];n=who(f[2],2);mine=n[0][0] in names and n[0][1]>=.42 and n[0][1]-n[1][1]>=.06
        if mine and n[0][0] not in ok:
            ok.append(n[0][0])
            if x<.02*w or x+q>.98*w or y<.03*h or y+s>.62*h: bad.append('face of %s at the edge'%n[0][0])
        elif s>.035*h: bad.append('a second face (%s)'%n[0][0])
    bad+=['no clear face of '+n for n in names if n not in ok]
    L=a[:int(.55*h)].max(2);k=L.shape[0]*L.shape[1]
    if (L>60).mean()<.08: bad.append('too dark')
    return bad
def jpg(im): o=io.BytesIO();im.save(o,'JPEG',quality=92,subsampling=0);return base64.b64encode(o.getvalue()).decode()
def words(t):   # the post itself
    bad=[]
    if not 20<=len(t)<=275: bad.append('text length %d'%len(t))
    if re.search(r'#|https?:|@|\?|\bnan\b|None|\{|\}|%[ds]',t): bad.append('text breaks a rule')
    if re.search(r'\b(bet|odds|parlay|wager|spread)\b',t,re.I): bad.append('betting word')
    return bad
def cards(job):   # finished, tested cards, best first
    import gece,datetime
    from fikir import number
    a,z,u=job.get('avoid') or [],set(job.get('rest') or []),set(job.get('used') or []);today=datetime.datetime.now(gece.NY).date();o=job.get('game') or None;y=datetime.date.fromisoformat(job['day']) if job.get('day') else today
    def news():
        from haber import news as f
        r=f(job['news'],u,job.get('limit') or 90,not job.get('test'))
        if r: yield r
    from yeni import plan
    if job.get('asof'): import yeni;yeni.now=lambda:datetime.datetime.fromisoformat(job['asof']+'T18:00:00+00:00')   # samples only
    G=dict(plan=lambda:plan(a,z,u,job.get('only')),news=news,number=lambda:number(a,z,u,job.get('only')),**{k:(lambda k=k:getattr(gece,k)(today if k=='tonight' and not job.get('test') else y,a,z,u,o)) for k in('mile','final','night','tonight')})
    for t in job['try']:
        try:
          for again in range(3):   # a card refused because of its photo gets two more tries with other photos
            n=0;had=len(u)
            for r in G[t]():
                bad=words(r['text'])
                try:
                    if not bad and r.get('imgs'):
                        im=r['imgs'][0];bad=[b for i,n in zip(r['imgs'],r['faces']) for b in look(i,n)]
                        if bad: u.update(r['photos'])
                    elif not bad:
                        im,bad=shot(r['html'])
                        if not bad and r['faces']: bad=check(im,r['faces'])
                        if not bad and r.get('heroes'):   # the big man is who he should be
                            import numpy as np
                            from yuz import faces,who
                            f=[who(x[2],2)[0] for x in faces(np.asarray(im)[...,::-1].copy(),2025)[:3]];bad=['no clear face of '+n for n in r['heroes'] if not any(q==n and v>=.42 for q,v in f)]
                        if bad: u.update(r['photos'])
                except Exception as e: bad=['%s: %s'%(type(e).__name__,str(e)[:100])]
                if bad: print('REFUSED',r['key'],bad);continue
                n+=1;yield r,im
            if n or len(u)==had: break
        except Exception as e: print(t,'failed:',type(e).__name__,e);WHY.append('%s: %s'%(t,str(e)[:120]))
WHY=[]
def sheet(jobs):   # test only, nothing is posted: the cards of several jobs side by side, with their words
    from PIL import Image
    import time,ortak
    from arsiv import harvest
    import contextlib
    harvest();I=[];T=[];B=io.StringIO();ortak.END[0]=time.time()+660
    for j in jobs:
        t=time.time();WHY.clear();n=0
        def quiet(g):
            while 1:
                with contextlib.redirect_stdout(B): x=next(g,None)
                if x is None: return
                yield x
        for r,im in quiet(cards(j)):
            if len(r.get('imgs') or [])==2:   # as X shows two photos
                b=Image.new('RGB',(648,810),'white')
                for q,i in enumerate(r['imgs']): b.paste(i.resize((321,367),Image.LANCZOS),(q*327,0))
                im=b
            I.append(fit_(im,648,810));T.append('%s %ds\n%s'%(r['key'],time.time()-t,r['text']));n+=1
            if n>=j.get('n',1): break
        if not n: T.append('NOTHING %s: %s'%(j,'; '.join(WHY)))
    c=min(4,max(1,len(I)));S=Image.new('RGB',(648*c,810*max(1,-(-len(I)//c))))
    for i,im in enumerate(I): S.paste(im,(648*(i%c),810*(i//c)))
    return dict(ok=True,key='sheet',players=[],photos=[],text='\n\n'.join(T),log=B.getvalue()[-6000:],jpg=jpg(S))
def fit_(im,w,h):   # whole picture on a grey sheet of this size
    from PIL import Image
    im=im.copy();im.thumbnail((w,h));b=Image.new('RGB',(w,h),'white');b.paste(im,((w-im.width)//2,(h-im.height)//2));return b
def pool(names):   # test only: every photo that would pass, man by man, one row each
    from PIL import Image,ImageDraw
    import duz,time
    from foto import photos,game_photo
    R=[];T=[];end=time.time()+600
    for n in names:
        I=[];why={}
        for p in photos(n,None,(),40):
            if time.time()>end or len(I)==9: break
            try:
                no=game_photo(p,n);r=None
                if not no: r,no=duz.frame(p['url'],n)
            except Exception as e: r,no=None,type(e).__name__
            if r: I.append((r[0],fit_(duz.mark(r[1]),200,250),p['key']))
            else: no=re.sub(r'[\d(].*','',no)[:32];why[no]=why.get(no,0)+1
        I.sort(key=lambda x:-x[0]);R.append(I);T.append('%s %d | %s'%(n,len(I),', '.join('%s %d'%(k,v) for k,v in sorted(why.items(),key=lambda x:-x[1])[:4])))
    S=Image.new('RGB',(1800,250*len(R)))
    for y,I in enumerate(R):
        for x,(q,i,k) in enumerate(I): S.paste(i,(200*x,250*y));ImageDraw.Draw(S).text((200*x+5,250*y+236),'%s %.2f'%(k,q),fill=(255,255,0))
    return dict(ok=True,key='pool',players=[],photos=[],text='\n'.join(T),jpg=jpg(S))
def cuts(names):   # test only: the cut-outs of several players with their jersey number (kit), one picture
    from PIL import Image,ImageDraw
    import time
    from foto import photos,game_photo
    from yerlesim import prepare,C
    I=[];T=[];end=time.time()+600
    for n in names:
        for p in photos(n)[:14]:
            if time.time()>end: break
            try:
                no=game_photo(p,n)
                if no: T.append('%s %s %s'%(n,p['key'],no));continue
                q=prepare(p['url'],n)
            except Exception as e: T.append('%s %s %s'%(n,p['key'],str(e)[:40]));continue
            if not q['ok']: T.append('%s %s %s'%(n,p['key'],q['why']));continue
            a=Image.open(C+'/'+q['key']+'.png');b=Image.new('RGB',a.size,(90,90,90));b.paste(a,mask=a.split()[3]);s=q['face'];b=b.crop((int(q['cx']-1.9*s),int(q['y']-.6*s),int(q['cx']+1.9*s),int(q['y']+3.2*s))).resize((220,220));ImageDraw.Draw(b).text((5,5),'%s %s'%(q['kit'],p['key']),fill=(255,255,0));I.append((q['kit'][0],b));T.append('%s %s %s'%(n,p['key'],q['kit']))
    I=[b for _,b in sorted(I,key=lambda x:x[0])];S=Image.new('RGB',(220*10,220*max(1,-(-len(I)//10))))
    for i,b in enumerate(I): S.paste(b,(220*(i%10),220*(i//10)))
    return dict(ok=True,key='cuts',players=[],photos=[],text='\n'.join(T),jpg=jpg(S))
def run(job):
    models();roster()
    if job.get('sheet'): return sheet(job['sheet'])
    if job.get('cuts'): return cuts(job['cuts'])
    if job.get('pool'): return pool(job['pool'])
    if job['try']!=['news']:
        from arsiv import harvest
        try: harvest()
        except Exception as e: print('harvest:',e)
    for r,im in cards(job): return dict(ok=True,key=r['key'],players=r['players'],photos=r['photos'],text=r['text'],jpg=jpg(im),**({'jpg2':jpg(r['imgs'][1])} if len(r.get('imgs') or [])==2 else {}))
    return dict(ok=False,why='; '.join(WHY) or 'no card passed the tests')
if __name__=='__main__':
    job=json.loads(os.environ.get('JOB') or sys.argv[1])
    try: res=run(job)
    except Exception as e: res=dict(ok=False,why='%s: %s'%(type(e).__name__,str(e)[:200]))
    print({k:(len(v) if k in('jpg','jpg2') else v) for k,v in res.items()})
    if job.get('resume'): urllib.request.urlopen(urllib.request.Request(job['resume'],data=json.dumps(res).encode(),headers={'Content-Type':'application/json',**UA},method='POST'),timeout=60).read()
