# Fanalo Hoops card, drawn on a GitHub runner. job: { kind:'stat', want:[..], avoid:[..], rest:[..], resume } or { kind:'news', stat:{the job to fall back on}, news:{players,team,headline,line,both,moved}, more:[other news to try], resume }; a stat job may carry try:['night','final','tonight','stat'], tried in that order, and game + day: the card of a game that has just ended
# answer: { ok:true, key, players, text, jpg: base64 } or { ok:false, why }. Photos stay on the runner; nothing is stored in the repo.
import os,sys,json,base64,subprocess,shutil,glob,hashlib,urllib.request
H=os.path.dirname(os.path.abspath(__file__));D=os.environ.setdefault('HOOPS_DATA',H+'/data');os.makedirs(D+'/yuz-model',exist_ok=True);sys.path.insert(0,H)
UA={'User-Agent':'FanaloMatchDesk/1.0'}
MODELS={'face_recognition_sface/face_recognition_sface_2021dec.onnx':'0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79','face_detection_yunet/face_detection_yunet_2023mar.onnx':'8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4'}
def models():
    for p,sha in MODELS.items():
        d,f=p.split('/');o=D+'/yuz-model/'+f
        if not os.path.exists(o): from veri import get;b=get('https://huggingface.co/opencv/%s/resolve/main/%s'%(d,f),90);open(o,'wb').write(b)
        if hashlib.sha256(open(o,'rb').read()).hexdigest()!=sha: os.remove(o);raise Exception('model file changed: '+f)
def roster():
    from veri import g,S
    from concurrent.futures import ThreadPoolExecutor as T
    def r(i): d=g(S+'v2/sports/basketball/nba/teams/%d/roster'%i);return [(a['id'],a['displayName'],d['team']['abbreviation'],a.get('jersey')) for a in d['athletes']]
    with T(4) as p: R=sum(p.map(r,range(1,31)),[])
    old=json.load(open(D+'/kadro.json')) if os.path.exists(D+'/kadro.json') else []
    if {x[0] for x in R}-{x[0] for x in old} and os.path.exists(D+'/portre.npz'): os.remove(D+'/portre.npz')   # new men: learn the faces again
    json.dump(R,open(D+'/kadro.json','w'))
def shot(html):
    C=D+'/cache'
    for f in glob.glob(H+'/assets/*'): shutil.copy(f,C)
    open(C+'/card.html','w').write(html);png=C+'/card.png'
    if os.path.exists(png): os.remove(png)
    b=next(x for x in(shutil.which('google-chrome'),shutil.which('chromium'),'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome') if x and os.path.exists(x))
    subprocess.run([b,'--headless=new','--no-sandbox','--user-data-dir='+D+'/chrome','--hide-scrollbars','--allow-file-access-from-files','--window-size=1080,1350','--virtual-time-budget=8000','--screenshot='+png,'file://'+C+'/card.html'],timeout=60,stderr=subprocess.DEVNULL)
    import io
    from PIL import Image
    im=Image.open(png).convert('RGB')
    if im.size!=(1080,1350) or max(im.convert('L').getextrema())<120: raise Exception('empty drawing')
    o=io.BytesIO();im.save(o,'JPEG',quality=94,subsampling=0);return base64.b64encode(o.getvalue()).decode()
def run(job):
    models();roster()
    from arsiv import harvest
    harvest()
    from kart_sec import stat,story
    if job['kind']=='news':
        for i,n in enumerate([job['news']]+(job.get('more') or [])):   # no sure photo of him: the next man in the news
            try: r=story(n)
            except Exception as e: r=None;print('story:',e)
            if r: return dict(ok=True,kind='news',i=i,key=r[0],players=n['players'],text='',jpg=shot(r[1]))
        if not job.get('stat'): return dict(ok=False,why='no sure photo for the story')
        job=job['stat']   # no sure photo of the man in the news: a number card instead
    import gece,datetime
    a,z=set(job.get('avoid') or []),set(job.get('rest') or []);today=datetime.datetime.now(gece.NY).date();o=job.get('game');y=datetime.date.fromisoformat(job['day']) if o or job.get('day') else today   # never yesterday's games
    G=dict(night=lambda:gece.night(y,a,z,o),final=lambda:gece.final(y,a,z,o),tonight=lambda:gece.tonight(today,a,z),stat=lambda:stat(job.get('want') or ['form'],a,z))
    for t in job['try'] if 'try' in job else ['stat']:
        try: r=G[t]()
        except Exception as e: r=None;print(t,'failed:',type(e).__name__,e)
        if r: return dict(ok=True,kind='stat',key=r[0],players=r[1],text=r[3],jpg=shot(r[2]))
    return dict(ok=False,why='no card with a sure photo today')
if __name__=='__main__':
    job=json.loads(os.environ.get('JOB') or sys.argv[1])
    try: res=run(job)
    except Exception as e: res=dict(ok=False,why='%s: %s'%(type(e).__name__,str(e)[:200]))
    print({k:(len(v) if k=='jpg' else v) for k,v in res.items()})
    if job.get('resume'): urllib.request.urlopen(urllib.request.Request(job['resume'],data=json.dumps(res).encode(),headers={'Content-Type':'application/json',**UA},method='POST'),timeout=60).read()
    elif len(sys.argv)>2 and res['ok']: open(sys.argv[2],'wb').write(base64.b64decode(res['jpg']))
