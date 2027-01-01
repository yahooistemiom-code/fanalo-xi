# Fanalo Sports post, made on a GitHub runner with nobody looking afterwards: every picture must pass look() or nothing is sent.
# job: { try: ['race'|'match'|'pair'|'news'], day, tour, match, near, news: {...}, avoid: [keys, newest first], rest: [names], used: [photo keys], resume }
# answer: { ok, key, players, photos, text, jpg, jpg2? } or { ok: false, why }. Photos stay on the runner; nothing is stored in the repo.
import os,sys,json,base64,io,re,hashlib,time,contextlib,urllib.request
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import veri
from veri import D,UA,get
os.makedirs(D+'/yuz-model',exist_ok=True);os.makedirs(D+'/cache',exist_ok=True)
HF='https://huggingface.co/opencv/%s/resolve/main/%s'
MODELS=[(D+'/yuz-model/face_recognition_sface_2021dec.onnx',HF%('face_recognition_sface','face_recognition_sface_2021dec.onnx'),'0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79'),(D+'/yuz-model/face_detection_yunet_2023mar.onnx',HF%('face_detection_yunet','face_detection_yunet_2023mar.onnx'),'8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4'),(D+'/yuz-model/yolox.onnx',HF%('object_detection_yolox','object_detection_yolox_2022nov.onnx'),'c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063'),(os.path.expanduser('~/.u2net/birefnet-general-lite.onnx'),'https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx','5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333')]
def models():
    for o,u,sha in MODELS:
        if not os.path.exists(o): os.makedirs(os.path.dirname(o),exist_ok=True);open(o,'wb').write(get(u,240))
        if hashlib.sha256(open(o,'rb').read()).hexdigest()!=sha: os.remove(o);raise Exception('model file changed: '+os.path.basename(o))
def look(im,name,note=''):   # the finished photo with fresh eyes: this person is in it, whole face, near the middle, nobody else as big
    import numpy as np
    from yuz import faces,who
    a=np.asarray(im)[...,::-1].copy();h,w=a.shape[:2];F=faces(a,1620);q=im.info.get('yan');F=[f for f in F if not(q and q[0]<(f[0][0]+f[0][2]/2)/w<q[0]+q[2] and q[1]<(f[0][1]+f[0][3]/2)/h<q[1]+q[3])];me=[f for f in F if who(f[2],2)[0][0]==name and who(f[2],2)[0][1]>=.34];bad=[]
    if len(me)!=1: return ['no clear face of '+name]
    x,y,q,s=me[0][0]
    if not (.06 if veri.sport(name)=='nba' else .1)*h<s<.38*h: bad.append('face size %.2f'%(s/h))
    if abs(x+q/2-w/2)>.17*w or y<.03*h: bad.append('stands at the edge')
    from kare import sharp
    A=np.asarray(im);mine=sharp(A,x,y,q,s)
    if any(f[0][3]>.65*s and sharp(A,*f[0])>max(60,.3*mine) for f in F if f is not me[0]): bad.append('a second big face')
    if min(w,h)<680: bad.append('small picture %dx%d'%(w,h))
    if (a[:int(.6*h)].max(2)>60).mean()<.08: bad.append('too dark')
    return bad
def together(im,names):   # a moment: as many clear faces as people in the story, one of them surely recognised
    import numpy as np
    from yuz import faces,who
    a=np.asarray(im)[...,::-1].copy();F=[f for f in faces(a,1620) if f[1]>.7];F=[f for f in F if f[0][3]>.45*F[0][0][3]] if F else [];ok=any(who(f[2],1)[0][0] in names and who(f[2],1)[0][1]>=.42 for f in F)
    return [] if ok and min(2,len(names))<=len(F)<=5 and min(a.shape[:2])>=680 else ['the group is not clear any more (%d faces)'%len(F)]
def seen(r):   # a card of the football desk's box: its own gates measured the place; here only that this person is on it
    import numpy as np
    from yuz import faces,who
    a=np.asarray(r['imgs'][0])[...,::-1].copy();F=[f for f in faces(a,1620) if f[0][3]>.09*a.shape[0]];n=r['faces'][0]
    return [] if F and any(who(f[2],1)[0][0]==n and who(f[2],1)[0][1]>=.34 for f in F[:2]) else ['no clear face of '+n]
def words(t):
    bad=[];n=sum(2 if ord(c)>0x10ff and not 0x2010<=ord(c)<=0x201f else 1 for c in t)   # as X counts
    if not 20<=n<=278: bad.append('text length %d'%n)
    if re.search(r'#|https?:|@|\?|\bnan\b|None|\{|\}|%[ds]',t): bad.append('text breaks a rule')
    if re.search(r'\b(bet|bets|betting|odds|parlay|wager)\b',t,re.I): bad.append('betting word')
    return bad
WHY=[]
def posts(job):
    import sonuc,ikili,haber
    a,z,u=job.get('avoid') or [],set(job.get('rest') or []),set(job.get('used') or [])
    def one(f):
        r=f()
        if r: yield r
        else: WHY.insert(0,'no fitting photo')   # n8n reads this and asks Google
    near=job.get('near',True)
    G=dict(race=lambda:one(lambda:sonuc.race(job['day'],u,near)),match=lambda:one(lambda:sonuc.match(job['tour'],job['match'],job['day'],u,near)),pair=lambda:ikili.pair(a,z,u,job.get('only')),news=lambda:one(lambda:haber.news(job['news'],u)))
    for t in job['try']:
        try:
            for again in range(3):   # refused because of its photo: two more tries with other photos
                had=len(u);n=0
                for r in G[t]():
                    if r['key'] in a: bad=['already shown']
                    else:
                        bad=words(r['text'])
                        if not bad and r.get('box'): bad=seen(r)
                        elif not bad: bad=together(r['imgs'][0],r['group']) if r.get('group') else [b for i,m in zip(r['imgs'],r['faces']) for b in look(i,m)]
                        if bad: u.update(r['photos'])
                    if bad: print('REFUSED',r['key'],bad);WHY.append('%s %s'%(r['key'],bad[0]));continue
                    n+=1;yield r
                if n or len(u)==had: break
        except Exception as e: print(t,'failed:',type(e).__name__,e);WHY.append('%s: %s'%(t,str(e)[:120]))
def jpg(im): o=io.BytesIO();im.convert('RGB').save(o,'JPEG',quality=92,subsampling=0);return base64.b64encode(o.getvalue()).decode()
def sheet(jobs):   # test only: the posts of several jobs side by side, with their words; nothing is posted
    from PIL import Image
    import kare
    I=[];T=[];FULL=[];B=io.StringIO();kare.END[0]=time.time()+660
    for j in jobs:
        t=time.time();WHY.clear();n=0
        import datetime;veri.NOW[0]=datetime.datetime.fromisoformat(j['asof']+'+00:00') if j.get('asof') else None;veri._M.clear()
        with contextlib.redirect_stdout(B):
            if j.get('faces'):   # which of our stars has no face to check against, and can it be learned
                import foto
                from yuz import known
                F=[x for v in(veri.NAMES['football'],veri.NAMES['nba'],veri.NAMES['golf']) for x in v if not known(x)];T.append('no portrait: %s'%F)
                for x in F[j['faces'][0]:j['faces'][1]]:
                    try: foto.meet(x,foto.search(x,()))
                    except Exception as e: print(x,type(e).__name__,str(e)[:80])
                continue
            for r in posts(j):
                b=Image.new('RGB',(648,810),'white')
                if len(r['imgs'])==2:
                    for q,i in enumerate(r['imgs']): b.paste(i.resize((321,401),Image.LANCZOS),(q*327,0))
                else: i=r['imgs'][0].copy();i.thumbnail((648,810));b.paste(i,((648-i.width)//2,0))
                I.append(b);FULL.extend(r['imgs']);T.append('%s %ds\n%s'%(r['key'],time.time()-t,r['text']));n+=1
                if n>=j.get('n',1): break
        if not n: T.append('NOTHING %s: %s'%(j,'; '.join(WHY)))
    c=min(4,max(1,len(I)));S=Image.new('RGB',(658*c,820*max(1,-(-len(I)//c))),'white')
    for i,im in enumerate(I): S.paste(im,(658*(i%c),820*(i//c)))
    z=next((j['full'] for j in jobs if j.get('full')),0)
    if z and FULL:   # one picture in its real size
        S=FULL[min(z,len(FULL))-1]
    return dict(ok=True,key='sheet',players=[],photos=[],text='\n\n'.join(T),log=B.getvalue()[-7000:],jpg=jpg(S))
def teams(P):   # the club of today, for the last look in n8n: the free Gemini knows only old transfers (it called Salah of Trabzonspor a fake, 1 Jan 2027)
    o={}
    for p in P:
        try: s=veri.shirt(p) if veri.sport(p) in veri.PATH else None
        except Exception: s=None
        if s and s[0]: o[p]=' / '.join(s[0][:3])
    return o
def run(job):
    models();veri.roster()
    if job.get('sheet'): return sheet(job['sheet'])
    for r in posts(job): return dict(ok=True,key=r['key'],players=r['players'],photos=r['photos'],text=r['text'],teams=teams(r['players']),jpg=jpg(r['imgs'][0]),**({'jpg2':jpg(r['imgs'][1])} if len(r['imgs'])==2 else {}))
    return dict(ok=False,why='; '.join(WHY)[:280] or 'no fitting photo')
if __name__=='__main__':
    job=json.loads(os.environ.get('JOB') or sys.argv[1])
    try: res=run(job)
    except Exception as e: res=dict(ok=False,why='%s: %s'%(type(e).__name__,str(e)[:200]))
    print({k:(len(v) if k in('jpg','jpg2') else v) for k,v in res.items()})
    if job.get('resume'): urllib.request.urlopen(urllib.request.Request(job['resume'],data=json.dumps(res).encode(),headers={'Content-Type':'application/json',**UA},method='POST'),timeout=60).read()
