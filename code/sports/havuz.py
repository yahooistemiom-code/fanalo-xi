# The chosen photos. havuz.json holds, for every star, photos that somebody has looked at and approved: only their address and the frame, never the photo itself.
# python havuz.py find '<["name", ...]>' <folder>   (runner, looks for candidates)     python havuz.py send <folder> <resume address>
import sys,os,re,json,time,glob,base64,io,urllib.request
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
F=H+'/havuz.json'
def chosen(name,used=()):   # [(key, entry)], best first, not shown lately, still the clothes of today
    from foto import since
    P=json.load(open(F)).get(name,[]) if os.path.exists(F) else []
    return [p for p in P if p['key'] not in used and p['day']>=since(name) and abs((p['box'][2]-p['box'][0])/(p['box'][3]-p['box'][1])-.8)<.01 and abs(p['spot'][1]-52/1080)<.001]   # upright 4:5 and the emblem in its one place, always
def crop(p,ratio=None):   # the approved frame; ratio: a little less at the bottom, for two photos side by side
    import kare
    from PIL import Image
    A=kare.picture(p['url']);x0,y0,x1,y1=p['box']
    if [A.shape[1],A.shape[0]]!=p['size']: raise Exception('the photo has another size now: '+p['key'])
    if ratio: y1=min(y1,int(y0+(x1-x0)/ratio))
    im=Image.fromarray(A[y0:y1,x0:x1]);im=im.resize((1440,int(1440*(y1-y0)/(x1-x0))),Image.LANCZOS) if im.width>1440 else im;im.info['spot']=tuple(p['spot']);return im
def find(names,out,keep=6,secs=560):
    import veri,kos;kos.models();veri.roster()
    import kare,foto
    from concurrent.futures import ThreadPoolExecutor as T
    os.makedirs(out,exist_ok=True)
    for name in names:
        end=time.time()+secs;R=[];print('==',name,flush=True)
        try: L=foto.photos(name,(),None,('celebrat','reacts','podium','poses','smil','trophy','wins'),enough=110,most=260,more=('podium','qualifying','wins','pole','Monaco','British','Italian','Las Vegas','Abu Dhabi') if veri.sport(name)=='f1' else ('wins','final','quarterfinal','Wimbledon','US Open','French Open','Australian Open','Finals'))
        except Exception as e: print('photos:',e);continue
        ex=T(5);J=[(p,ex.submit(foto.note,p['url']),False) for p in L]
        for p,f,loose in J:   # the nearly good ones come back at the end with the milder rules
            if time.time()>end or len(R)>=12: break
            try:
                f.result();no=foto.fits(p,name);r=None
                if not no: r,no=kare.frame(p['url'],name,loose=loose)
            except Exception as e: r,no=None,'%s %s'%(type(e).__name__,str(e)[:80])
            print('  ',p['key'],'ok %.2f %s'%(r[0],r[1].size) if r else no,flush=True)
            if r: R.append((r[0],p,r[1]))
            elif not loose and re.match('no air above|not the same air|would not stand in the middle|one arm in|does not fit',no): J.append((p,f,True))
        ex.shutdown(wait=False,cancel_futures=True);R.sort(key=lambda x:-x[0])
        for q,p,im in R[:keep]:
            A=kare.picture(p['url']);d,w=foto.note(p['url']);t=kare.mark(im);t.thumbnail((300,375));b=io.BytesIO();t.save(b,'JPEG',quality=74)
            json.dump(dict(name=name,q=round(q,2),jpg=base64.b64encode(b.getvalue()).decode(),entry=dict(key=p['key'],url=p['url'],day=d or p['day'],box=list(im.info['box']),size=[A.shape[1],A.shape[0]],spot=list(im.info['spot'])),cap=(w or p['cap'])[:160]),open('%s/%s.json'%(out,p['key']),'w'))
def send(folder,resume):
    I=[json.load(open(f)) for f in sorted(glob.glob(folder+'/**/*.json',recursive=True))];b=json.dumps(dict(ok=True,items=I)).encode();print(len(I),'photos',len(b)>>10,'KB')
    urllib.request.urlopen(urllib.request.Request(resume,data=b,headers={'Content-Type':'application/json','User-Agent':'FanaloMatchDesk/1.0'},method='POST'),timeout=90).read()
if __name__=='__main__':
    if sys.argv[1]=='find': find(json.loads(sys.argv[2]),sys.argv[3])
    else: send(sys.argv[2],sys.argv[3])
