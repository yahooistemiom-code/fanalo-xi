# Reaction circle for the Fanalo result card (runs on a GitHub runner, nothing is stored).
# job: { photo: url, pw: width n8n saw, crop:{x,y,w,h}, opp: beaten club, win: winning club, date: 'YYYYMMDD', slug, oppId, people: [opp names], resume: url }
# answer: { ok: true, x, y, w, h, png: base64 RGBA (card space 2160x2700, circle sits BEHIND the scorer), react: caption } or { ok: false, why }
import sys, os, io, json, re, base64, urllib.request, urllib.parse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
W, H = 2160, 2700
UA = {'User-Agent': 'FanaloMatchDesk/1.0'}
D, RING = 760, 13                      # circle diameter and white ring, card pixels
MARK = (40, 30, 400, 300)              # Fanalo mark (card pixels): the circle never touches it
BOX_TOP = 0.72 * H                     # top of the score box
WORDS = r'reacts?|reacting|dejected|looks on|look on|disappoint\w*|frustrat\w*|despair\w*|after conceding|looks dejected|stands dejected|rues'
_sess = None

def get(url, timeout=25):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()

def load(src):
    if os.path.exists(src): return Image.open(src).convert('RGB')
    return Image.open(io.BytesIO(get(src))).convert('RGB')

def cut(img):
    global _sess
    from rembg import new_session, remove
    if _sess is None: _sess = new_session('isnet-general-use')
    return remove(img, session=_sess, only_mask=True, post_process_mask=False).convert('L')

def person(mk):
    """the main person of a mask: column band with the most mask -> a, b, top, bot, head centre x, head height, share of the mask that is him"""
    m = np.asarray(mk) > 128; h, w = m.shape; cols = m.sum(0)
    if cols.max() < h * 0.15: return None
    c = int(cols.argmax()); a = b = c; lim = max(2, h * 0.01)
    while a > 0 and cols[a - 1] > lim: a -= 1
    while b < w - 1 and cols[b + 1] > lim: b += 1
    rows = np.where(m[:, a:b + 1].any(1))[0]; top, bot = int(rows[0]), int(rows[-1])
    sl = m[top:top + max(20, (bot - top) // 14), a:b + 1]; xs = np.where(sl.any(0))[0]
    hx = a + (xs * sl.sum(0)[xs]).sum() / max(1, sl.sum()); hw = xs[-1] - xs[0]
    hh = min(hw * 1.3, (bot - top) / 5.5)      # raised hands make the top of him wider than his head
    return dict(a=a, b=b, top=top, bot=bot, hx=float(hx), hh=float(max(hh, 20)), share=float(m[:, a:b + 1].sum() / max(1, m.sum())), wfrac=(b - a) / w, area=float(m.mean()))

def disc(d, ss=4):
    m = Image.new('L', (d * ss, d * ss), 0); ImageDraw.Draw(m).ellipse((0, 0, d * ss - 1, d * ss - 1), fill=255); return m.resize((d, d), Image.LANCZOS)

def place(M):
    """circle centre: tucked a little behind the scorer (about 13% hidden), its middle never hidden, as high as possible, clear of the mark and the score box"""
    k = 12; sm = np.asarray(M.resize((W // k, H // k))) > 100; sh, sw = sm.shape; r = D / 2 / k
    yy, xx = np.mgrid[-int(r):int(r) + 1, -int(r):int(r) + 1]; dd = xx * xx + yy * yy; full = dd <= r * r; core = dd <= (0.62 * r) ** 2
    best = None
    for cy in range(int(D / 2 + 150), int(BOX_TOP - 70 - D / 2), 24):
        for cx in range(int(D / 2 + 70), int(W - D / 2 - 70), 24):
            if not (cx + D / 2 < MARK[0] or cx - D / 2 > MARK[2] or cy + D / 2 < MARK[1] or cy - D / 2 > MARK[3]): continue
            X, Y = int(cx / k), int(cy / k); y0, x0 = Y - int(r), X - int(r)
            if y0 < 0 or x0 < 0 or y0 + full.shape[0] > sh or x0 + full.shape[1] > sw: continue
            win = sm[y0:y0 + full.shape[0], x0:x0 + full.shape[1]]
            f = (win & full).sum() / full.sum(); c = (win & core).sum() / full.sum()
            cost = abs(f - 0.13) * 6 + c * 40 + cy / H * 1.2
            if best is None or cost < best[0]: best = (cost, cx, cy, float(f), float(c))
    return best

def find_reaction(job, notes):
    """a photo of the beaten side from this match whose caption says he reacts / looks dejected; one clear person"""
    if job.get('react'): cands = [(job['react'], 'given')]
    else:
        opp, win, date = job['opp'], job.get('win', ''), job['date']
        days = {date[4:8]}
        try:
            import datetime
            for k in (-1, 1): d = datetime.date(int(date[:4]), int(date[4:6]), int(date[6:8])) + datetime.timedelta(days=k); days.add('%02d%02d' % (d.month, d.day))   # photo folders follow US time
        except Exception: pass
        norm = lambda s: re.sub(r'[^a-z0-9 ]', ' ', s.lower())
        GEN = set('manchester city united real club athletic atletico sporting inter borussia olympique racing hotspur albion rovers wanderers saint germain madrid milan paris'.split())
        keys = lambda n: [norm(n).strip()] + [w for w in norm(n).split() if len(w) >= 5 and w not in GEN]
        okey, wkey = keys(opp), (keys(win) if win else [])
        ppl = [norm(x).split()[-1] for x in (job.get('people') or []) if norm(x).split() and len(norm(x).split()[-1]) >= 4]
        seen, cands = set(), []
        def walk(o):
            if isinstance(o, dict):
                u = o.get('url') or o.get('href') or ''; cap = str(o.get('caption') or o.get('alt') or o.get('name') or '')
                m = isinstance(u, str) and re.search(r'/photo/(\d{4})/(\d{4})/(r\d+(?:_\d+)?)_\d+x\d+', u)
                if m and m.group(3) not in seen and m.group(2) in days:
                    seen.add(m.group(3)); c = norm(cap); w = re.search(WORDS, c)
                    if w and 'celebrat' not in c:
                        before = c[:w.start()]
                        named = any(k in before for k in okey) or (any(k in c for k in okey) and any(re.search(r'\b' + n + r'\b', before) for n in ppl))
                        if named and not any(k in before for k in wkey):
                            cands.append(('https://a.espncdn.com/photo/%s/%s/%s_1296x864_3-2.jpg' % (m.group(1), m.group(2), m.group(3)), cap[:160]))
                for v in o.values(): walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        for q in [opp, opp + ' ' + win, win + ' ' + opp, opp + ' reacts', opp + ' dejected'] + [x + ' ' + opp for x in list(job.get('people') or [])[:3]]:
            try: walk(json.loads(get('https://site.web.api.espn.com/apis/search/v2?type=article&limit=40&query=' + urllib.parse.quote(q))))
            except Exception as e: notes.append('search ' + q + ': ' + str(e)[:60])
        if re.fullmatch(r'[a-z0-9_.]+', str(job.get('slug') or '')) and re.fullmatch(r'\d+', str(job.get('oppId') or '')):   # the beaten club's own news feed
            try: walk(json.loads(get('https://site.api.espn.com/apis/site/v2/sports/soccer/%s/news?team=%s&limit=50' % (job['slug'], job['oppId']))))
            except Exception as e: notes.append('team feed: ' + str(e)[:60])
        notes.append('reaction photos by caption: %d' % len(cands))
    for url, cap in cands[:5]:
        try:
            im = load(url); mk = cut(im); p = person(mk)
            if not p: notes.append('no person: ' + cap[:40]); continue
            if p['share'] < 0.62 or p['wfrac'] > 0.7 or p['hh'] < im.height * 0.07 or p['top'] < 2:
                notes.append('not one clear person (share %.2f, width %.2f, head %d): %s' % (p['share'], p['wfrac'], p['hh'], cap[:40])); continue
            return im, mk, p, cap
        except Exception as e: notes.append('reaction failed: ' + str(e)[:80])
    return None

def build(job):
    notes = []
    ph = load(job['photo']); c = dict(job['crop'])
    if job.get('pw') and abs(ph.width - job['pw']) > 2:
        k = ph.width / job['pw']; c = {a: v * k for a, v in c.items()}
    box = tuple(int(round(v)) for v in (c['x'], c['y'], c['x'] + c['w'], c['y'] + c['h']))
    base = ph.crop(box); M = cut(base).resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1))
    best = place(M)
    if not best: return dict(ok=False, why='no room for the circle', notes=notes)
    cost, cx, cy, f, core = best
    if core > 0.004 or f > 0.30: return dict(ok=False, why='the scorer would cover the circle (%.2f, %.3f)' % (f, core), notes=notes)
    r = find_reaction(job, notes)
    if not r: return dict(ok=False, why='no clean reaction photo', notes=notes)
    rp, rm, q, cap = r
    s = max(0.46 * D / q['hh'], D / rp.width, D / rp.height)
    rw, rh = int(rp.width * s), int(rp.height * s)
    ox = int(cx - q['hx'] * s); oy = int(cy - D / 2 - 0.15 * D - q['top'] * s)
    ox = min(int(cx - D / 2), max(int(cx + D / 2) - rw, ox)); oy = max(int(cy + D / 2) - rh, oy)      # the photo always fills the circle
    big = rp.resize((rw, rh), Image.LANCZOS)
    only = rm.copy(); dr = ImageDraw.Draw(only); dr.rectangle((0, 0, max(0, q['a'] - 6), rm.height), fill=0); dr.rectangle((q['b'] + 6, 0, rm.width, rm.height), fill=0)   # only he comes out of the circle
    bigm = only.resize((rw, rh), Image.LANCZOS).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); photo = Image.new('RGBA', (W, H), (0, 0, 0, 0)); photo.paste(big, (ox, oy))
    lm = Image.new('L', (W, H), 0); lm.paste(bigm, (ox, oy))
    sd = Image.new('L', (W, H), 0); ImageDraw.Draw(sd).ellipse((cx - D / 2 + 10, cy - D / 2 + 26, cx + D / 2 + 10, cy + D / 2 + 26), fill=140)
    layer = Image.composite(Image.new('RGBA', (W, H), (0, 0, 0, 255)), layer, sd.filter(ImageFilter.GaussianBlur(34)))
    ring = Image.new('L', (W, H), 0); ring.paste(disc(D + 2 * RING), (int(cx - D / 2 - RING), int(cy - D / 2 - RING)))
    layer = Image.composite(Image.new('RGBA', (W, H), (255, 255, 255, 255)), layer, ring)
    inside = Image.new('L', (W, H), 0); inside.paste(disc(D), (int(cx - D / 2), int(cy - D / 2)))
    layer = Image.composite(photo, layer, inside)
    top = Image.new('L', (W, H), 0); ImageDraw.Draw(top).rectangle((0, 0, W, int(cy - 0.12 * D)), fill=255)
    layer = Image.composite(photo, layer, ImageChops.multiply(lm, top.filter(ImageFilter.GaussianBlur(10))))
    # the scorer stays in front: cut him out of the circle layer
    a = ImageChops.multiply(layer.getchannel('A'), ImageChops.invert(M)); layer.putalpha(a)
    bb = a.point(lambda v: 255 if v > 2 else 0).getbbox(); out = layer.crop(bb)
    buf = io.BytesIO(); out.save(buf, 'PNG', optimize=True)
    return dict(ok=True, x=bb[0], y=bb[1], w=bb[2] - bb[0], h=bb[3] - bb[1], png=base64.b64encode(buf.getvalue()).decode(), react=cap, hidden=round(f, 2), notes=notes)

if __name__ == '__main__':
    # on GitHub the job comes from the dispatch event file (never from the environment, which is printed in the public log)
    ev = os.environ.get('GITHUB_EVENT_PATH')
    job = json.loads(json.load(open(ev))['inputs']['job']) if ev and len(sys.argv) < 2 else json.load(open(sys.argv[1]))
    try: res = build(job)
    except Exception as e: res = dict(ok=False, why='error: ' + str(e)[:200])
    print(json.dumps({k: v for k, v in res.items() if k not in ('png', 'react')}))
    if job.get('resume'):
        req = urllib.request.Request(job['resume'], data=json.dumps(res).encode(), headers={'Content-Type': 'application/json', **UA}, method='POST')
        print('sent', urllib.request.urlopen(req, timeout=60).status)
    elif len(sys.argv) > 2: json.dump(res, open(sys.argv[2], 'w'))
