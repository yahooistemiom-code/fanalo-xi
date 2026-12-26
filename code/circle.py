# Reaction circle for the Fanalo result card (runs on a GitHub runner, nothing is stored).
# job: { photo: url, pw: width n8n saw, crop:{x,y,w,h}, opp: beaten club, win: winning club, date: 'YYYYMMDD', slug, oppId, people: [opp names], resume: url }
# answer: { ok: true, x, y, w, h, png: base64 RGBA (card space 2160x2700, circle sits BEHIND the scorer), react: caption } or { ok: false, why }
import sys, os, io, json, re, base64, urllib.request, urllib.parse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
W, H = 2160, 2700
UA = {'User-Agent': 'FanaloMatchDesk/1.0'}
D, RING = 760, 13                      # circle diameter and white ring, card pixels
DMIN, DMAX = 620, 820                  # the smallest and the largest circle
SIZES = (820, 780, 740, 700, 660, 620)
SHARE = 0.40                          # head height as a share of the circle; a job may ask for less, then more of his body is seen (owner, 23 Dec 2026: Klopp's old picture)
MARK = (40, 30, 400, 300)              # Fanalo mark (card pixels): the circle never touches it
BOX_TOP = 0.72 * H                     # top of the score box
WORDS = r'reacts?|reacting|dejected|looks on|look on|disappoint\w*|frustrat\w*|despair\w*|after conceding|looks dejected|stands dejected|rues'
NEAR = False                            # a quote card (owner, 24 Dec 2026: Vinicius in front, Bernardo Silva speaks from the circle): the main man may stand closer and larger
DARK = (10, 10, 20)
FC = False                              # Fanalo FC full-time card (Derin, 26 Dec 2026): the real photo stands in the ring, never a coloured ground; the ring stands at the height of his head, 36-42 % of the card; only hair and forehead come out
FC_SIZES, OUT = (900, 860, 820, 780), 0.09
_sess = None

def get(url, timeout=25):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()

def load(src):
    if os.path.exists(src): return Image.open(src).convert('RGB')
    return Image.open(io.BytesIO(get(src))).convert('RGB')

def main_head(ph, box, given):
    """the main man's head (middle x, top of the hair, height) in photo pixels: the box n8n's look marked on the shown frame, else a face found there. His outline alone is wrong as soon as an arm is up"""
    try:
        x0, y0, x1, y1 = box; bw, bh = x1 - x0, y1 - y0
        if isinstance(given, (list, tuple)) and len(given) == 4:
            a, b, c, d = [float(v) / 1000 for v in given]; hh, hw = (c - a) * bh, (d - b) * bw
            if hh > 0.05 * bh and 0.45 < hw / hh < 1.5: return x0 + (b + d) / 2 * bw, y0 + a * bh, hh
        import cv2
        g = cv2.cvtColor(np.asarray(ph.crop(box)), cv2.COLOR_RGB2GRAY); k = 900 / max(g.shape); g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        for n in ('frontalface_default', 'profileface'):
            cc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_%s.xml' % n)
            for flip in ((False, True) if n == 'profileface' else (False,)):
                fs = cc.detectMultiScale(g[:, ::-1] if flip else g, 1.06, 7, minSize=(60, 60))
                if len(fs):
                    x, y, w, h = [v / k for v in max(fs, key=lambda q: q[2] * q[3])]
                    if flip: x = bw - x - w
                    return x0 + x + w / 2, y0 + max(0, y - 0.28 * h), 1.40 * h
    except Exception: pass
    return None

def true_head(m, hx, top, hh):
    """his head measured on his own cut-out: the face box of a man who looks aside is only half his head. Returns middle x, top of the hair, height (the chin stays where it was found)"""
    h, w = m.shape; chin = top + hh; x0, x1 = int(max(0, hx - 0.75 * hh)), int(min(w, hx + 0.75 * hh)); y0 = int(max(0, top - 0.45 * hh)); on = m[y0:int(min(h, chin)), x0:x1] > 127
    if on.shape[0] < 20 or on.shape[1] < 20: return hx, top, hh
    c = int(np.clip(hx - x0, 0, on.shape[1] - 1)); L, R, T = [], [], None
    for y in range(on.shape[0] - 1, -1, -1):
        r = on[y]; k = c
        if not r[k]:
            near = np.where(r)[0]
            if not len(near) or abs(near - c).min() > 0.30 * hh: break
            k = near[abs(near - c).argmin()]
        a = b = k
        while a > 0 and r[a - 1]: a -= 1
        while b < len(r) - 1 and r[b + 1]: b += 1
        T = y
        if y0 + y < chin - 0.25 * hh and b - a > 0.1 * hh: L.append(a); R.append(b)
    if T is None or len(L) < 10: return hx, top, hh
    a, b = np.percentile(L, 30), np.percentile(R, 70); nt = y0 + T
    if not 0.45 * hh < b - a < 1.15 * hh or not 0.75 * hh < chin - nt < 1.45 * hh: return hx, top, hh      # a hand or a neighbour hangs on his head: keep the face box
    return x0 + (a + b) / 2, float(nt), float(chin - nt)

def longer(ph):
    """a close portrait leaves no room for the words: the photo runs out into the dark ground of the quote card below his chest (as on the approved cards), so the frame may be taller than the photo"""
    h = ph.height; out = Image.new('RGB', (ph.width, int(h * 1.45)), DARK); out.paste(ph, (0, 0)); f = np.zeros((out.height, 1), np.float32); a, b = int(h * 0.80), h
    f[b - 2:] = 1; f[a:b - 2, 0] = np.linspace(0, 1, b - 2 - a) ** 1.2; m = Image.fromarray((f * 255).astype(np.uint8)).resize(out.size)
    return Image.composite(Image.new('RGB', out.size, DARK), out, m)

def finished(card, layer, xy):
    """the whole picture in one JPEG, for a frame that is taller than the photo (n8n can only crop the photo itself)"""
    im = card.convert('RGB').copy(); im.paste(layer, xy, layer); b = io.BytesIO(); im.save(b, 'JPEG', quality=93); return base64.b64encode(b.getvalue()).decode()

_fc = None
MODEL = ('birefnet-lite-1024.onnx', 'https://raw.githubusercontent.com/yahooistemiom-code/fanalo-xi/1481b85530a8baa1133af001411e736ba34ae61b/birefnet-lite-1024.onnx', '5e21883af4fbd61da34d6e43bcc556628ecfdd1ecc6d047191ca64b3a14b0bc6')

def fc_cut(img):
    """the cut-out model of the new Fanalo FC cards (BiRefNet lite, MIT; code/fc/modeller.json): the old one left holes in some faces"""
    global _fc
    import cv2, hashlib, onnxruntime as ort
    if _fc is None:
        d = os.environ.get('FC_MODEL') or os.path.expanduser('~/.u2net'); p = os.path.join(d, MODEL[0])
        if not os.path.exists(p):
            b = get(MODEL[1], 90)
            if hashlib.sha256(b).hexdigest() != MODEL[2]: raise ValueError('model file is not the expected one')
            os.makedirs(d, exist_ok=True); open(p, 'wb').write(b)
        o = ort.SessionOptions(); o.intra_op_num_threads = min(4, os.cpu_count() or 2); o.enable_cpu_mem_arena = o.enable_mem_pattern = False
        _fc = ort.InferenceSession(p, o, providers=['CPUExecutionProvider'])
    rgb = np.asarray(img.convert('RGB')).astype(np.float32) / 255; q = _fc.get_inputs()[0]; n = q.shape[-1]
    x = (cv2.resize(rgb, (n, n), interpolation=cv2.INTER_AREA if max(rgb.shape) > n else cv2.INTER_CUBIC) - np.float32([.485, .456, .406])) / np.float32([.229, .224, .225])
    a = np.clip(cv2.resize(_fc.run(None, {q.name: x.transpose(2, 0, 1)[None]})[0][0, 0], (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_CUBIC), 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8))

def cut(img):
    if FC: return fc_cut(img)
    global _sess
    from rembg import new_session, remove
    if _sess is None: _sess = new_session('isnet-general-use')
    return remove(img, session=_sess, only_mask=True, post_process_mask=False).convert('L')

def person(mk, at_x=None):
    """the main person of a mask: column band with the most mask -> a, b, top, bot, head centre x, head height, share of the mask that is him"""
    m = np.asarray(mk) > 128; h, w = m.shape; cols = m.sum(0)
    if cols.max() < h * 0.15: return None
    c = min(w - 1, max(0, int(at_x))) if at_x is not None else int(cols.argmax()); a = b = c; lim = max(2, h * 0.01)
    while a > 0 and cols[a - 1] > lim: a -= 1
    while b < w - 1 and cols[b + 1] > lim: b += 1
    rows = np.where(m[:, a:b + 1].any(1))[0]; top, bot = int(rows[0]), int(rows[-1])
    sl = m[top:top + max(20, (bot - top) // 14), a:b + 1]; xs = np.where(sl.any(0))[0]
    hx = a + (xs * sl.sum(0)[xs]).sum() / max(1, sl.sum()); hw = xs[-1] - xs[0]
    hh = min(hw * 1.3, (bot - top) / 5.5)      # raised hands make the top of him wider than his head
    # a close portrait (he runs out of the frame at the bottom) has no full body to measure by: find the neck instead
    if bot >= h - 3:
        wd = m[top:bot + 1, a:b + 1].sum(1).astype(float); k = max(3, len(wd) // 60); wd = np.convolve(wd, np.ones(k) / k, 'same'); run = 0.0; neck = None
        for i, v in enumerate(wd):
            if v > run: run = v; at = i
            elif run > w * 0.06 and i - at > run * 0.35 and v < run * 0.80: neck = i; break
            if i > 0.8 * len(wd): break
        hh = float(neck) if neck else max(hh, min(run * 1.3, (bot - top) * 0.75))
    return dict(a=a, b=b, top=top, bot=bot, hx=float(hx), hh=float(max(hh, 20)), share=float(m[:, a:b + 1].sum() / max(1, m.sum())), wfrac=(b - a) / w, area=float(m.mean()))

def disc(d, ss=4):
    m = Image.new('L', (d * ss, d * ss), 0); ImageDraw.Draw(m).ellipse((0, 0, d * ss - 1, d * ss - 1), fill=255); return m.resize((d, d), Image.LANCZOS)

def fc_stand(m, hx, top, hh, D, front, cx, cy):
    """how he stands in the ring: (scale, shift, how far his hair comes out) with his photo filling the whole ring, or why not. m: his own cut-out in photo pixels, front: the main man's cut-out on the card, who may not cover his face"""
    h, w = m.shape; best = None
    for sh in (0.48, 0.45, 0.51, 0.42, 0.54, 0.57, 0.60):
        s = sh * D / hh
        if s > 2.65: continue
        for up, dx in [(u, x) for u in (OUT, 0.12, 0.06) for x in (0, 0.03, -0.03, 0.06, -0.06, 0.09, -0.09, 0.12, -0.12)]:
            hole = side = 0; hid = tot = 0
            for i in range(140):
                a = i * 2.39996; u = np.sqrt((i + 0.5) / 140); x = int(cx + dx * D + 0.47 * sh * D * u * np.cos(a)); y = int(cy - (0.5 + up) * D + (0.5 + 0.5 * u * np.sin(a)) * sh * D); tot += 1; hid += 0 <= x < W and 0 <= y < H and front[y, x] > 110
            for i in range(48):      # the photo reaches the ring all round, with a little to spare
                a = np.deg2rad(i * 7.5); x = hx + (np.cos(a) * 0.505 - dx) * D / s; y = top + (0.5 + up + np.sin(a) * 0.505) * D / s
                hole += not (0 <= x < w and 0 <= y < h)
            for g in range(45, 136, 9):      # his own body, not an empty stand, in the middle of the lower arc
                a = np.deg2rad(g); x = int(hx + (np.cos(a) * 0.45 - dx) * D / s); y = int(top + (0.5 + up + np.sin(a) * 0.45) * D / s); side += not (0 <= x < w and 0 <= y < h and m[y, x] > 127)
            if hid / tot > 0.02: hole += 1000
            c = hole * 100 + side * 0.25 + abs(sh - 0.48) * 14 + abs(dx) * 8 + abs(up - OUT) * 12
            if best is None or c < best[0]: best = (c, s, dx, hole, up)
    if best is None: return 'the photo is too small'
    return ('the main man covers his face' if best[3] >= 1000 else 'his photo does not fill the ring (%d)' % best[3]) if best[3] else (best[1], best[2], best[4])

def place(M, D=D, side='', ylo=0.0, yhi=1.0, over=0.10, head=None):
    """circle centre: tucked a little behind the scorer (about 10%, never over 18% hidden), its middle never hidden, high up in a corner, clear of the mark and the score box"""
    k = 12; sm = np.asarray(M.resize((W // k, H // k))) > 100; sh, sw = sm.shape; r = D / 2 / k
    yy, xx = np.mgrid[-int(r):int(r) + 1, -int(r):int(r) + 1]; dd = xx * xx + yy * yy; full = dd <= r * r; core = dd <= (0.62 * r) ** 2
    best = None; edge = []
    if head:      # the outline of his head: the ring starts behind his hair or ear, as on the new cards
        hx, ht, hh = head; c = int(np.clip(hx / k, 0, sw - 1)); lim = 0.75 * hh / k
        for Y in range(int(max(0, (ht + 0.05 * hh) / k)), int(min(sh, (ht + 0.75 * hh) / k))):
            a = b = c
            if not sm[Y, c]: continue
            while a > 0 and sm[Y, a - 1] and c - a < lim: a -= 1
            while b < sw - 1 and sm[Y, b + 1] and b - c < lim: b += 1
            edge.append((Y * k, a * k, (b + 1) * k))
    for cy in range(int(D / 2 + (OUT * D + 100 if FC else 150)), int(BOX_TOP - 70 - D / 2), 24):
        if not (ylo * H <= cy <= yhi * H): continue
        for cx in range(int(D / 2 + (52 if FC else 70)), int(W - D / 2 - (52 if FC else 70)) + 1, 24):
            if (side == 'left' and cx > W / 2) or (side == 'right' and cx < W / 2): continue   # only the corner the check found calm and empty
            if not (cx + D / 2 < MARK[0] or cx - D / 2 > MARK[2] or cy + D / 2 < MARK[1] or cy - D / 2 > MARK[3]): continue
            X, Y = int(cx / k), int(cy / k); y0, x0 = Y - int(r), X - int(r)
            if y0 < 0 or x0 < 0 or y0 + full.shape[0] > sh or x0 + full.shape[1] > sw: continue
            win = sm[y0:y0 + full.shape[0], x0:x0 + full.shape[1]]
            f = (win & full).sum() / full.sum(); c = (win & core).sum() / full.sum()
            if head:
                R = D / 2 + RING; der = max([(e - (cx - np.sqrt(R * R - (y - cy) ** 2)) if cx > hx else cx + np.sqrt(R * R - (y - cy) ** 2) - l) for y, l, e in edge if abs(y - cy) < R] or [-999])
                if not 24 <= der <= 180: continue
            if f > (0.24 if head else 0.18): continue                                     # mostly in the open: never squeezed between heads
            cost = abs(f - over) * 6 + c * 40 + cy / H * 2.0 + min(cx, W - cx) / W * 1.6 + (0.3 if cx < W / 2 else 0)   # high up, out in a corner (right preferred), like the reference cards
            if head: cost += max(0, cy - (ht + 0.55 * hh)) / H * 9      # beside his head, not beside his shoulder
            if best is None or cost < best[0]: best = (cost, cx, cy, float(f), float(c))
    return best

def find_reaction(job, notes):
    """a photo of the beaten side from this match whose caption says he reacts / looks dejected; one clear person"""
    heads = {str(r.get('url')): r.get('head') for r in (job.get('reacts') or []) if isinstance(r, dict)}
    if job.get('react'): cands = [(job['react'], 'given')]
    elif job.get('checked'):   # n8n's Gemini look already vetted Google and ESPN pictures: only those, never an unchecked one
        cands = [(str(r.get('url')), str(r.get('cap') or '')[:160]) for r in (job.get('reacts') or []) if isinstance(r, dict) and re.match(r'https://', str(r.get('url') or ''))]
        notes.append('reaction photos checked by the look: %d' % len(cands))
    else:
        opp, win, date = job['opp'], job.get('win', ''), str(job.get('date') or '00000000')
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
        seen, cands, spare = set(), [], []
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
                    elif not w and any(k in c for k in okey) and not any(k in c for k in wkey) and (any(re.search(r'\b' + n + r'\b', c) for n in ppl) or re.search(r'gestures?|looks?|coach|manager|walks? off|applaud', c)) \
                            and not re.search(r'celebrat|scor(es|ing|ed)|battl|vies|challeng|compet|duel|tackl|warm|prematch|pre match|arriv|training|line ?up|penalty', c):
                        spare.append(('https://a.espncdn.com/photo/%s/%s/%s_1296x864_3-2.jpg' % (m.group(1), m.group(2), m.group(3)), cap[:160]))   # no "dejected" caption: a beaten player of tonight, alone in the frame
                for v in o.values(): walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        for q in [opp, opp + ' ' + win, win + ' ' + opp, opp + ' reacts', opp + ' dejected'] + [x + ' ' + opp for x in list(job.get('people') or [])[:3]]:
            try: walk(json.loads(get('https://site.web.api.espn.com/apis/search/v2?type=article&limit=40&query=' + urllib.parse.quote(q))))
            except Exception as e: notes.append('search ' + q + ': ' + str(e)[:60])
        if re.fullmatch(r'[a-z0-9_.]+', str(job.get('slug') or '')) and re.fullmatch(r'\d+', str(job.get('oppId') or '')):   # the beaten club's own news feed
            try: walk(json.loads(get('https://site.api.espn.com/apis/site/v2/sports/soccer/%s/news?team=%s&limit=50' % (job['slug'], job['oppId']))))
            except Exception as e: notes.append('team feed: ' + str(e)[:60])
        g = [(str(r.get('url')), str(r.get('cap') or '')[:160]) for r in (job.get('reacts') or []) if isinstance(r, dict) and re.match(r'https://', str(r.get('url') or ''))]   # Google (n8n searched the last 24 hours): tried first
        notes.append('reaction photos: google %d, espn by caption %d, spare %d' % (len(g), len(cands), len(spare))); cands = g[:5] + cands[:4] + spare[:3]
    for url, cap in cands[:9]:
        try:
            im = load(url); mk = cut(im); hd = head_box(heads.get(url), im, mk); p = person(mk, hd[0] + hd[2] / 2 if hd else None)
            if p: p['head'] = hd
            if not p: notes.append('no person: ' + cap[:40]); continue
            if (not hd and p['share'] < 0.62) or p['wfrac'] > (0.99 if FC and hd else 0.95 if NEAR and hd else 0.7 if SHARE > 0.35 else 0.85) or p['hh'] < im.height * 0.07 or p['top'] < 2:
                notes.append('not one clear person (share %.2f, width %.2f, head %d): %s' % (p['share'], p['wfrac'], p['hh'], cap[:40])); continue
            yield im, mk, p, cap
        except Exception as e: notes.append('reaction failed: ' + str(e)[:80])

def head_box(hd, img, mk):
    """the head n8n's Gemini look marked ([ymin, xmin, ymax, xmax], 0-1000), as a face square like face_box gives; None when the cut-out has no head there"""
    try:
        y0, x0, y1, x1 = [float(v) / 1000 for v in hd]; x0, x1, y0, y1 = x0 * img.width, x1 * img.width, y0 * img.height, y1 * img.height
        h = y1 - y0; w = x1 - x0
        if h < 24 or w < 16 or not (0.45 < w / h < 1.6): return None
        m = np.asarray(mk) > 100
        if m[int(y0):int(y1), int(x0):int(x1)].mean() < 0.35: return None
        f = h / 1.45; return (x0 + x1) / 2 - f / 2, y0 + 0.30 * f, f, f
    except Exception: return None

def face_box(img, q):
    """his face (OpenCV), the biggest one inside his own columns: a raised arm makes the mask-measured head too big"""
    try:
        import cv2
        g = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2GRAY)
        cc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        fs = cc.detectMultiScale(g, 1.08, 5, minSize=(max(24, img.width // 40), max(24, img.width // 40)))
        fs = [f for f in fs if q['a'] - 10 <= f[0] + f[2] / 2 <= q['b'] + 10 and f[1] + f[3] / 2 - q['top'] < 1.6 * f[3] + 0.12 * (q['bot'] - q['top'])]   # at the top of him: a shirt number is not a face
        if not len(fs): return None
        x, y, w, h = max(fs, key=lambda f: f[2] * f[3]); return float(x), float(y), float(w), float(h)
    except Exception: return None

def others_in_circle(rm, q, cx, cy, ox, oy, s, D):
    """share of the circle covered by ANY other person of the reaction photo (owner rule: only he is in the circle, not even half a face at the edge)"""
    m = np.asarray(rm) > 100; h, w = m.shape
    rx, ry, rr = (cx - ox) / s, (cy - oy) / s, D / 2 / s
    yy, xx = np.ogrid[0:h, 0:w]
    disc = (xx - rx) ** 2 + (yy - ry) ** 2 <= rr * rr
    band = (xx >= q['a'] - 6) & (xx <= q['b'] + 6)
    return float((m & disc & ~band).sum() / max(1, disc.sum()))

def fine_head(rp, rm, hx, top, hh, notes):
    """a second, close cut-out of the head and shoulders: the first one sees the whole photo and is coarse at the hair.
    Then the hair is matted (every strand gets its own transparency) and the old background's colour is taken out of the edge.
    Returns the mask and the photo with those clean edge colours"""
    try:
        import cv2
        cy = top + hh / 2; x0, y0, x1, y1 = [int(v) for v in (max(0, hx - 1.7 * hh), max(0, cy - 1.5 * hh), min(rp.width, hx + 1.7 * hh), min(rp.height, cy + 1.9 * hh))]
        c = rp.crop((x0, y0, x1, y1)); k = max(1.0, 1024.0 / max(c.size)); big = c.resize((round(c.width * k), round(c.height * k)), Image.LANCZOS)
        near = np.asarray(cut(big).resize(c.size, Image.LANCZOS)).astype(np.float32); far = np.asarray(rm).astype(np.float32).copy()
        part = far[y0:y1, x0:x1]; core = (slice(int(max(0, top + 0.2 * hh - y0)), int(top + 0.9 * hh - y0)), slice(int(max(0, hx - 0.2 * hh - x0)), int(hx + 0.2 * hh - x0)))
        if near[core].mean() < 150: notes.append('close cut-out lost him'); near = part
        # the close one counts around the head and fades into the first one lower down and at the sides
        yy, xx = np.mgrid[y0:y1, x0:x1]; w = np.clip((1.45 * hh - np.abs(xx - hx)) / (0.25 * hh), 0, 1) * np.clip((cy + 1.0 * hh - yy) / (0.4 * hh), 0, 1)
        a = part * (1 - w) + near * w
        el = lambda f: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(f * hh / 2) + 3,) * 2)
        def solid(b):
            cs, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); o = np.zeros_like(b); cv2.drawContours(o, cs, -1, 1, -1); return o
        tight = solid(cv2.morphologyEx((a > 128).astype(np.uint8), cv2.MORPH_OPEN, el(0.05)))       # surely him
        wide = solid(cv2.morphologyEx((a > 90).astype(np.uint8), cv2.MORPH_CLOSE, el(0.12)))        # him, with dark hair the cut-out was unsure of
        sure = np.maximum(cv2.erode(tight, el(0.16), borderValue=1), cv2.erode(wide, el(0.34), borderValue=1)); far0 = cv2.dilate(wide, el(0.08))
        # the middle of his head is him, whatever is in front of it (hands, a headband): only the outline is matted
        mid = ((xx - hx) / (0.32 * hh)) ** 2 + ((yy - cy) / (0.42 * hh)) ** 2 < 1; sure[mid & (cv2.erode(wide, el(0.06), borderValue=1) > 0)] = 1
        # owner, 23 Dec 2026 (Donnarumma: the ring ran over the back of his hair): dark hair on a dark background looks like background to the steps below.
        # Where the cut-out itself is certain, a little inside its edge, it is him
        firm = cv2.erode(solid((a > 225).astype(np.uint8)), el(0.09), borderValue=1); sure[firm > 0] = 1
        from pymatting import estimate_alpha_cf, estimate_foreground_ml
        tri = np.full(tight.shape, 0.5); tri[sure > 0] = 1.0; tri[far0 == 0] = 0.0
        # flat patches beside his hair in the colour of the old background are background (hair has texture); JPEG blocks would otherwise stay on as grey squares
        f32 = np.asarray(c).astype(np.float32); kn = (far0 == 0).astype(np.float32); sg = 0.22 * hh
        bgc = cv2.GaussianBlur(f32 * kn[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(kn, (0, 0), sg), 1e-3)[..., None]
        sm = cv2.GaussianBlur(f32, (0, 0), max(1.0, 0.012 * hh)); g = cv2.cvtColor(np.asarray(c), cv2.COLOR_RGB2GRAY).astype(np.float32); kw = max(5, int(0.05 * hh)) | 1
        sd = np.sqrt(np.maximum(cv2.blur(g * g, (kw, kw)) - cv2.blur(g, (kw, kw)) ** 2, 0))
        flat = (np.abs(sm - bgc).max(-1) < 22) & (sd < 9) & (sure == 0) & (((xx - hx) / (0.42 * hh)) ** 2 + ((yy - cy) / (0.47 * hh)) ** 2 > 1); reach = cv2.connectedComponents((flat | (far0 == 0)).astype(np.uint8))[1]
        tri[flat & np.isin(reach, np.unique(reach[far0 == 0]))] = 0.0
        rgb = np.asarray(c).astype(np.float64) / 255; al = np.zeros(tri.shape) if FC else np.clip(estimate_alpha_cf(cv2.GaussianBlur(rgb, (0, 0), 0.9), tri), 0, 1)
        # a background as dark as his hair: colours cannot tell them apart there, so the cut-out decides (a dark rest beside dark hair is not seen)
        lum = np.array([0.299, 0.587, 0.114]); dk = np.clip((135 - bgc @ lum) / 25, 0, 1) * np.clip((115 - sm @ lum) / 25, 0, 1)
        al = np.maximum(al, np.clip((a / 255.0 - 0.15) / 0.85, 0, 1) * dk)
        if FC: al = np.clip((a / 255.0 - 0.04) / 0.92, 0, 1)      # the new model's own edge, as on the new cards
        fg = estimate_foreground_ml(rgb, al)
        m2 = al * 255.0; far[y0:y1, x0:x1] = part * (1 - w) + m2 * w
        ph = np.asarray(rp).astype(np.float64).copy(); ph[y0:y1, x0:x1] = np.clip(fg, 0, 1) * 255
        return Image.fromarray(np.clip(far, 0, 255).astype(np.uint8)), Image.fromarray(ph.astype(np.uint8))
    except Exception as ex: notes.append('close cut-out failed: ' + str(ex)[:60]); return rm, rp

def front(card, M, cx, cy, D, notes):
    """the people of the main photo who stand in front of the circle, cut out again up close and matted strand by strand: the coarse mask kept
    dark blots of the old background beside their hair. Returns (alpha, clean colours) on the card, or (M, None) when that is not possible"""
    try:
        import cv2
        from pymatting import estimate_alpha_cf, estimate_foreground_ml
        R = int(D / 2 + RING + 70); x0, y0, x1, y1 = max(0, int(cx - R)), max(0, int(cy - R)), min(W, int(cx + R)), min(H, int(cy + R))
        c = card.crop((x0, y0, x1, y1)); m0 = np.asarray(M.crop((x0, y0, x1, y1))).astype(np.float32)
        yy, xx = np.mgrid[y0:y1, x0:x1]; disc_ = (xx - cx) ** 2 + (yy - cy) ** 2 <= (D / 2 + RING) ** 2
        if ((m0 > 20) & disc_).sum() < 150: return M, None                     # nobody in front of it
        # the close cut-out sees more than the circle, so that it knows who is a person
        X0, Y0, X1, Y1 = max(0, x0 - 260), max(0, y0 - 100), min(W, x1 + 260), min(H, y1 + 500)
        near = np.asarray(cut(card.crop((X0, Y0, X1, Y1)))).astype(np.float32)[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]
        el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1,) * 2)
        both = ((m0 > 200) & (near > 200)).astype(np.uint8); some = ((m0 > 25) | ((near > 60) & (cv2.dilate((m0 > 25).astype(np.uint8), el(40)) > 0))).astype(np.uint8)
        sure = cv2.erode(both, el(15), borderValue=1); far = cv2.dilate(some, el(12)) == 0
        rgb8 = np.asarray(c); f32 = rgb8.astype(np.float32); kn = far.astype(np.float32); sg = 45.0
        bgc = cv2.GaussianBlur(f32 * kn[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(kn, (0, 0), sg), 1e-3)[..., None]
        sm = cv2.GaussianBlur(f32, (0, 0), 3.0); g = cv2.cvtColor(rgb8, cv2.COLOR_RGB2GRAY).astype(np.float32); kw = 15
        sd = np.sqrt(np.maximum(cv2.blur(g * g, (kw, kw)) - cv2.blur(g, (kw, kw)) ** 2, 0))
        flat = (np.abs(sm - bgc).max(-1) < 24) & (sd < 7) & (sure == 0); lab = cv2.connectedComponents((flat | far).astype(np.uint8))[1]
        tri = np.full(m0.shape, 0.5); tri[sure > 0] = 1.0; tri[far | (flat & np.isin(lab, np.unique(lab[far])))] = 0.0
        if not (tri == 1).any() or not (tri == 0).any(): return M, None
        rgb = rgb8.astype(np.float64) / 255; soft = cv2.GaussianBlur(rgb, (0, 0), 0.8); big = max(tri.shape)
        if FC: al = near / 255.0 * (some > 0)
        elif big > 1250:      # a crest asks for a much wider area than a circle: worked out at a smaller size, otherwise it takes minutes
            k = 900 / big; sz = (int(tri.shape[1] * k), int(tri.shape[0] * k)); al = cv2.resize(estimate_alpha_cf(cv2.resize(soft, sz, interpolation=cv2.INTER_AREA), cv2.resize(tri, sz, interpolation=cv2.INTER_NEAREST)), tri.shape[::-1], interpolation=cv2.INTER_CUBIC); al[tri == 1] = 1; al[tri == 0] = 0
        else: al = estimate_alpha_cf(soft, tri)
        al = np.clip(al, 0, 1)
        al = np.clip((al - 0.06) / 0.88, 0, 1); fg = np.clip(estimate_foreground_ml(rgb, al), 0, 1)
        # scraps that hang on nobody are not hair
        n, lb = cv2.connectedComponents((al > 0.25).astype(np.uint8)); keep = np.unique(lb[(sure > 0)]); al[(lb > 0) & ~np.isin(lb, keep)] = 0
        A = np.asarray(M).copy(); A[y0:y1, x0:x1] = (al * 255).astype(np.uint8)
        C = np.asarray(card).copy(); C[y0:y1, x0:x1] = (fg * 255).astype(np.uint8)
        notes.append('people in front of the circle matted, changed %.1f%%' % (100 * np.abs(al * 255 - m0)[disc_].mean() / 255))
        return Image.fromarray(A), Image.fromarray(C)
    except Exception as ex: notes.append('front matting failed: ' + str(ex)[:60]); return M, None

def silhouette(rm, q, rw, rh, ox, oy):
    """his whole cut-out at its place on the card (his own columns only). It is never trimmed with a shape: a trimmed head looks sawn off"""
    m = rm.copy(); d = ImageDraw.Draw(m)
    if q['a'] > 6: d.rectangle((0, 0, int(q['a'] - 6), rm.height), fill=0)
    if q['b'] < rm.width - 7: d.rectangle((int(q['b'] + 6), 0, rm.width, rm.height), fill=0)
    m = m.resize((rw, rh), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8)).point(lambda v: max(0, min(255, int((v - 45) * 1.35))))
    out = Image.new('L', (W, H), 0); out.paste(m, (ox, oy)); return out

def bitten(sil, whole, cx, cy, D, hh):
    """how much of his head the ring would run over: places on the ring where the first cut-out surely has him and the final one does not (share of a head, squared)"""
    yy, xx = np.ogrid[0:H, 0:W]; d2 = (xx - cx) ** 2 + (yy - cy) ** 2
    band = (d2 >= (D / 2 - 6) ** 2) & (d2 <= (D / 2 + RING + 6) ** 2) & (yy < cy - 0.12 * D)
    return float((band & (np.asarray(whole) > 235) & (np.asarray(sil) < 128)).sum() / max(1.0, RING * hh))

def sawn(sil, cx, cy, D, ox, oy, rw):
    """an arm or a head that comes out over the ring but is cut off by the edge of the photo itself (owner, 23 Dec 2026: a hand sawn off in a straight line)"""
    m = np.asarray(sil) > 100; yy, xx = np.ogrid[0:H, 0:W]; out = m & ((xx - cx) ** 2 + (yy - cy) ** 2 > (D / 2 + RING) ** 2) & (yy < cy - 0.12 * D)
    t, l, r_ = max(0, oy), max(0, ox), min(W, ox + rw)
    return bool(out[t:t + 5].any(0).sum() > 12 or out[:, l:l + 5].any(1).sum() > 12 or out[:, max(0, r_ - 5):r_].any(1).sum() > 12)

def framed(rp, x, y, d):
    """is the part of the photo behind the circle not one real photo? '' = fine. A ruler-straight upright or level line right through it = a border or two pictures side by side;
    a band without any picture in it = an empty or faded-out edge (owner, 23 Dec 2026)"""
    n = 400; c = np.asarray(rp.crop((int(x), int(y), int(x + d), int(y + d))).resize((n, n), Image.LANCZOS)).astype(np.float32)
    yy, xx = np.mgrid[0:n, 0:n]; ins = (xx - n / 2) ** 2 + (yy - n / 2) ** 2 <= (n / 2 - 2) ** 2
    for name, a, i in (('upright', c, ins), ('level', c.transpose(1, 0, 2), ins.T)):
        g = a[:, 3:] - a[:, :-3]; ok = i[:, 3:] & i[:, :-3]; tall = ok.sum(0)
        for sg in (1, -1):
            f = ((g * sg).max(-1) > 16) & ok; k = f.sum(0) / np.maximum(tall, 1)
            if ((k > 0.93) & (tall > 0.3 * n)).any(): return 'a straight %s line runs through the photo' % name
        if name == 'upright': continue                                    # a dark stand or a blurred wall at the side is normal; under his chest there must be a picture
        w = i.sum(0); sd = np.array([a[i[:, j], j].std(0).max() if j > 0.6 * n and w[j] > 0.3 * n else 99 for j in range(n)]); run = 0
        for v in sd:
            run = run + 1 if v < 5 else 0
            if run > 0.04 * n: return 'an empty band in the photo'
    return ''

def pops(sil, cx, cy, D, x, y, hh):
    """may the head come out over the ring? '' = yes, else why not. x, y, hh: the middle and the height of his head on the card.
    Everything that would show outside must be his head and hair, whole and clean; a raised arm, a torn edge or a gap in the face = he stays inside"""
    m = np.asarray(sil); yy, xx = np.ogrid[0:H, 0:W]
    out = ((xx - cx) ** 2 + (yy - cy) ** 2 > (D / 2 + RING) ** 2) & (yy < cy - 0.12 * D)
    vis = out & (m > 30); n = int(vis.sum())
    if n < 200: return ''                                             # nothing comes out: nothing to spoil
    zone = (np.abs(xx - x) <= 1.0 * hh) & (yy >= y - 1.05 * hh)
    side = (vis & ~zone).sum() / n
    if side > 0.004: return 'an arm or something else would stick out (%.3f)' % side
    soft = (vis & (m < 215)).sum() / n
    if soft > 0.30: return 'the edge of his hair is not clean (%.2f)' % soft
    core = (((xx - x) / (0.24 * hh)) ** 2 + ((yy - y) / (0.40 * hh)) ** 2) <= 1
    face = core & (yy > y - 0.12 * hh); whole = (m[core] > 128).mean(); ff = (m[face] > 200).mean()   # the face must be solid; thin dark hair may let a little through
    if ff < 0.97: return 'the cut-out misses a part of his face (%.3f)' % ff
    if whole < 0.93: return 'the cut-out misses a part of his head (%.3f)' % whole
    return ''

def layout(src, notes):
    """the best frame of one main photo for the circle layout, or (None, why)"""
    if src.get('side') == 'skip': return None, 'no free corner behind his head'
    ph = load(src['photo']); c = dict(src['crop'])
    if src.get('long'): ph = longer(ph)
    if src.get('pw') and abs(ph.width - src['pw']) > 2:
        k = ph.width / src['pw']; c = {a: v * k for a, v in c.items()}
    box = tuple(int(round(v)) for v in (c['x'], c['y'], c['x'] + c['w'], c['y'] + c['h']))
    # a tight hero crop may leave no room: try a smaller circle, then open the frame a little (never past the photo edge)
    c0 = dict(x=box[0], y=box[1], w=box[2] - box[0], h=box[3] - box[1]); outs = []
    # a scorer who fills the frame leaves no room: slide the frame so he stands off-centre (the circle takes the free side), then open it a little
    for z in (1.0, 1.15, 1.32, 1.5, 1.7):
        w = c0['w'] * z; h = c0['h'] * z
        if w > ph.width * 1.004 or h > ph.height * 1.004: break
        w = min(w, ph.width); h = min(h, ph.height)      # n8n rounds the photo's size: a full-height crop can be half a pixel too tall
        y = min(max(0, c0['y'] - (h - c0['h']) * 0.10), ph.height - h)
        for sh in ((0, 0.08, -0.08, 0.16, -0.16, 0.26, -0.26) if FC else (0, 0.16, -0.16, 0.26, -0.26)):
            x = c0['x'] + c0['w'] / 2 - w / 2 + sh * w
            if x < 0 or x + w > ph.width: continue
            bx = tuple(int(round(v)) for v in (x, y, x + w, y + h))
            if not any(o[1] == bx for o in outs): outs.append((z, bx))
    # 21 Dec 2026: frames a little tighter than the crop, tried only when none of the frames above fits (a head too low, a photo without spare width); 950 px keeps the card sharp
    near = []
    for z in ((0.94, 0.88, 0.80, 0.72, 0.64) if NEAR else (0.94, 0.88)):
        w = c0['w'] * z; h = c0['h'] * z
        if w < 950: break
        for dy in (0.5, 1.0, 0.0):
            for sh in (0, 0.10, -0.10, 0.2, -0.2):
                x = c0['x'] + c0['w'] / 2 - w / 2 + sh * w; y = c0['y'] + (c0['h'] - h) * dy
                if x < 0 or x + w > ph.width: continue
                near.append((z, tuple(int(round(v)) for v in (x, y, x + w, y + h))))
    if NEAR: outs, near = outs + near, []      # a quote card: the main man may be brought closer at once
    bl = (min(o[1][0] for o in outs), min(o[1][1] for o in outs), max(o[1][2] for o in outs), max(o[1][3] for o in outs))
    ML = cut(ph.crop(bl))                                           # one cut-out of the area all frames share serves them all
    # owner rule, 21 Dec 2026 (measured on the approved circle cards): the scorer's head sits near the middle (43-53% across), its height
    # is about 15-18% of the card, its top 6-16% down; the circle (about a third of the card wide) is beside his head, at its height.
    # Every frame is scored against that layout and the closest wins; a frame with the scorer pushed to an edge or blown up is never used.
    MH = main_head(ph, box, src.get('head')) if FC else None
    tight = False; best = None; by = {}; why = 'no room for the circle'; seen = {}
    def miss(k, v):
        if k not in seen or v < seen[k][0]: seen[k] = (v, k)
    for z, b in outs + near:
        if z < 1 and best and not NEAR: break
        if z < 1 and not tight and not NEAR:      # the second round gets its own cut-out, so cards that fitted before stay exactly as they were
            tight = True; bl = (min(o[1][0] for o in near), min(o[1][1] for o in near), max(o[1][2] for o in near), max(o[1][3] for o in near)); ML = cut(ph.crop(bl))
        Mz = ML.crop((b[0] - bl[0], b[1] - bl[1], b[2] - bl[0], b[3] - bl[1])).resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1))
        at = None
        if FC and MH: at = ((MH[0] - b[0]) / (b[2] - b[0]) * W, (MH[1] - b[1]) / (b[3] - b[1]) * H, MH[2] / (b[3] - b[1]) * H)
        hp = person(Mz, at[0] if at else None)
        if not hp: continue
        if at: at = true_head(np.asarray(Mz), *at); hp.update(hx=at[0], top=at[1], hh=at[2])
        hxr, hhr, tpr = hp['hx'] / W, hp['hh'] / H, hp['top'] / H
        near_ok = (SHARE < 0.35 or NEAR and 0.025 <= tpr and tpr + hhr <= 0.60) and 0.24 <= hxr <= 0.62 and 0.11 <= hhr <= 0.80 and 0.0 <= tpr <= 0.22      # his own old picture (owner, 23 Dec 2026, Klopp): a close portrait is welcome too, he may stand a little to the left
        if NEAR and tpr < 0.025 and hp['top'] < 60: miss('his head would touch the top edge', 3); continue
        if not near_ok and (not ((0.38 if FC and src.get('side') == 'left' else 0.34) <= hxr <= (0.66 if FC and src.get('side') == 'left' else 0.62)) or not (0.11 <= hhr <= (0.36 if FC else 0.22)) or not ((0.015 if FC else 0.04) <= tpr <= 0.22)):
            miss('layout x %.2f head %.2f top %.2f z %.2f' % (hxr, hhr, tpr, z), abs(hxr - 0.48) + abs(hhr - 0.165)); continue
        # owner rule, 21 Dec 2026: the circle is not one fixed size. It follows the scorer: about 1.6 times his head, never under 620 (29% of the
        # card width) and never over 820 (38%); its middle stays near the height of his head, on the free side.
        # a team-mate cut in half at the left or right edge looks careless: such a frame costs points
        ms = np.asarray(Mz.resize((216, 270))) > 120; ga, gb = hp['a'] / W * 216, hp['b'] / W * 216
        cutoff = max(float(ms[20:190, :10].mean()) if ga > 14 else 0.0, float(ms[20:190, -10:].mean()) if gb < 202 else 0.0)
        ideal = 880 if FC else min(DMAX, max(DMIN, 1.62 * hhr * H)); hc = tpr + hhr / 2
        if near_ok: hc = min(hc, 0.24)
        if NEAR: ideal = 900
        for d in (FC_SIZES if FC else (940, 880) + SIZES if NEAR else SIZES):
            r0 = place(Mz, d, src.get('side') or '', max(0.12, hc - 0.10), min(0.40, hc + (0.12 if FC else 0.14)), head=(hp['hx'], hp['top'], hp['hh']) if FC else None)
            if not r0: miss('no circle spot (x %.2f z %.2f)' % (hxr, z), 1); continue
            if r0[4] > 0.004 or r0[3] > 0.30: miss('scorer covers the circle', 2); continue
            lay = cutoff * 9 + abs(hxr - (0.42 if near_ok and hhr > 0.22 else 0.48)) * 4 + abs(hhr - (0.24 if NEAR else 0.165)) * (3 if near_ok else 12) + abs(tpr - 0.11) * 3 + abs(z - 1) * 1.2 + abs(d - ideal) / ideal * 3 + r0[0]   # open the frame only as far as needed
            if best is None or lay < best[0]: best = (lay, r0, Mz, b, d, z, hxr, hhr)
            if d not in by or lay < by[d][0]: by[d] = (lay, r0, Mz, b, d, z, hxr, hhr)   # the best frame for every circle size
    if not best: return None, (' | '.join(k for _, k in sorted(seen.values())[:3]) or why)
    return dict(ph=ph, best=best, by=by), ''

def grown(use, side, hh, rp):
    """owner, 23 Dec 2026 (Hazard and Beria): a small circle beside a lot of free space looks lost. Same frame, larger circle, only when it still looks right:
    there is room for it (it hardly touches the main person), the second head stays smaller than the main one, and his photo stays sharp. Else None = the size as before"""
    _, r0, M, box, d0, z, hxr, hhr = use
    if d0 > 700: return None
    hd = person(M); hc = (hd['top'] + hd['hh'] / 2) / H if hd else 0.2
    for d in SIZES:
        if d < d0 + 60: break
        if SHARE * d > 0.90 * hhr * H or max(SHARE * d / hh, d / rp.width, d / rp.height) > 1.9: continue
        r = place(M, d, side, max(0.12, hc - 0.10), min(0.40, hc + 0.14), 0.05)
        if r and r[3] <= 0.08 and r[4] <= 0.002: return (use[0], r, M, box, d, z, hxr, hhr)
    return None

def build(job):
    global D, SHARE, NEAR, FC
    NEAR = job.get('near') is True; FC = job.get('stil') == 'fc'
    try: SHARE = min(0.52 if NEAR else 0.40, max(0.22, float(job.get('share') or (0.50 if NEAR else 0.40))))
    except (TypeError, ValueError): SHARE = 0.40
    notes = []
    # the main photo first, then up to three other photos the card accepted: the first one that fits the circle layout is used (owner, 21 Dec 2026)
    opts = [dict(photo=job['photo'], crop=job['crop'], pw=job.get('pw'), side=job.get('side') or '', head=job.get('head'))]
    opts += [dict(photo=a['photo'], crop=a['crop'], pw=a.get('pw'), side=a.get('side') or '', head=a.get('head')) for a in (job.get('alts') or [])[:3]
             if isinstance(a, dict) and re.match(r'https://', str(a.get('photo') or '')) and isinstance(a.get('crop'), dict)]
    if NEAR and job.get('words') is True: opts += [dict(o, long=True) for o in opts]
    L = None; pick = 0; whys = []
    for k, o in enumerate(opts):
        try: L, why = layout(o, notes)
        except Exception as e: L, why = None, 'error ' + str(e)[:60]
        if L: pick = k; break
        whys.append('photo %d: %s' % (k, why))
    if not L: return dict(ok=False, why='; '.join(whys)[:200], notes=notes)
    src = opts[pick]; ph = L['ph']
    D0 = L['best'][4]
    kk = (src['pw'] / ph.width) if src.get('pw') and abs(ph.width - src['pw']) > 2 else 1.0
    got = False
    def rounds():
        kept = []
        for c in find_reaction(job, notes):
            kept.append(c)
            for g in ((True, False) if job.get('kind') == 'news' else (False,)): yield (*c, g, False)
        if NEAR and job.get('words') is True:      # quote cards only, as on the owner's example of 24 Dec 2026: no photo lets his head come out cleanly = the whole head stands inside the ring
            for c in kept: yield (*c, False, True)
    for rp, rm, q, cap, big_try, within in rounds():
        # head and shoulders fill the circle as on the approved cards (head about 40% of the circle); spread arms may run out of it
        fb = q.get('head') or face_box(rp, q)
        hh, hx, top = (fb[3] * 1.45, fb[0] + fb[2] / 2, fb[1] - 0.30 * fb[3]) if fb else (q['hh'], q['hx'], q['top'])
        # the circle also follows the quality of this photo: the largest size at which his face is not enlarged more than 2.6 times
        fit = [d for d in sorted(L['by'], reverse=True) if (0.49 * d / hh if FC else max(SHARE * d / hh, d / rp.width, d / rp.height)) <= 2.65]
        use = L['best'] if D0 in fit else L['by'][fit[0]] if fit else L['by'][min(L['by'])]
        if big_try:
            use = grown(use, src.get('side') or '', hh, rp)
            if not use: continue      # no room or no need: the next round draws the size as before
        _, r0, M, box, D, z, hxr, hhr = use; cost, cx, cy, f, core = r0
        if FC:
            hx, top, hh = true_head(np.asarray(rm), hx, top, hh); fm, clean = fine_head(rp, rm, hx, top, hh, notes); own = np.asarray(fm).copy(); own[:, :max(0, int(q['a'] - 6))] = 0; own[:, int(q['b'] + 6):] = 0
            st = fc_stand(own, hx, top, hh, D, np.asarray(M), cx, cy)
            if isinstance(st, str): notes.append(st + ' (head %d px): ' % hh + cap[:40]); continue
            s, dx, up_ = st; rw, rh = int(rp.width * s), int(rp.height * s); ox = int(cx + dx * D - hx * s); oy = int(cy - (0.5 + up_) * D - top * s)
            sil = silhouette(fm, q, rw, rh, ox, oy); bt = bitten(sil, silhouette(rm, q, rw, rh, ox, oy), cx, cy, D, hh * s)
            w = pops(sil, cx, cy, D, ox + hx * s, oy + (top + hh / 2) * s, hh * s) or ('a part of him is cut off by the edge of the photo' if sawn(sil, cx, cy, D, ox, oy, rw) else 'the ring would run over his head (%.2f)' % bt if bt > 0.045 else '')
            if w: notes.append('head cannot come out cleanly, ' + w + ': ' + cap[:40]); continue
            oc = others_in_circle(rm, q, cx, cy, ox, oy, s, D); w = 'another person in the ring (%.3f)' % oc if oc > 0.003 else framed(rp, (cx - D / 2 - ox) / s, (cy - D / 2 - oy) / s, D / s)      # the real ground is seen now
            if w: notes.append(w + ': ' + cap[:40]); continue
            got = True; break
        s = max((0.42 if within else SHARE) * D / hh, D / rp.width, D / rp.height)
        if s > 2.65: notes.append('reaction photo too small (x%.1f): %s' % (s, cap[:40])); continue   # a blown-up face is soft
        rw, rh = int(rp.width * s), int(rp.height * s)
        mx = hx if fb else 0.5 * q['hx'] + 0.5 * (q['a'] + q['b']) / 2
        ox = int(cx - mx * s); oy0 = int(cy - D / 2 - 0.15 * D - top * s)
        ox = min(int(cx - D / 2), max(int(cx + D / 2) - rw, ox))      # the photo always fills the circle
        # owner, 21 Dec 2026: his head always comes out over the ring, whole and clean. A photo that cannot do that is not used; the next one is tried
        oy = max(int(cy + D / 2) - rh, oy0)
        if within: oy = max(int(cy + D / 2) - rh, min(int(cy - D / 2), int(cy - 0.37 * D - top * s)))
        hcx, hcy = ox + hx * s - cx, oy + (top + hh / 2) * s - cy
        if abs(hcx) > 0.25 * D or not (-0.62 * D < hcy < 0.12 * D): notes.append('his head is not in the circle: ' + cap[:40]); continue
        oc = others_in_circle(rm, q, cx, cy, ox, oy, s, D)
        if oc > 0.003: notes.append('another person in the circle (%.3f): %s' % (oc, cap[:40])); continue
        if within:
            up0, dn = oy + top * s - (cy - D / 2), oy + (top + hh) * s - cy
            w = 'his hair would touch the ring' if up0 < 0.05 * D or dn > 0.30 * D or hh * s > 0.60 * D or abs(hcx) > 0.12 * D else framed(rp, (cx - D / 2 - ox) / s, (cy - D / 2 - oy) / s, D / s)
            if w: notes.append('not inside the ring either, ' + w + ': ' + cap[:40]); continue
            sil = Image.new('L', (W, H), 0); clean = rp.convert('RGBA'); notes.append('his head stands inside the ring'); got = True; break
        fm, clean = fine_head(rp, rm, hx, top, hh, notes); sil = silhouette(fm, q, rw, rh, ox, oy)
        w = pops(sil, cx, cy, D, ox + hx * s, oy + (top + hh / 2) * s, hh * s)
        bt = bitten(sil, silhouette(rm, q, rw, rh, ox, oy), cx, cy, D, hh * s)
        if not w and sawn(sil, cx, cy, D, ox, oy, rw): w = 'a part of him is cut off by the edge of the photo'
        if not w: w = framed(rp, (cx - D / 2 - ox) / s, (cy - D / 2 - oy) / s, D / s)
        if not w and bt > 0.045: w = 'the ring would run over his head (%.2f)' % bt
        if w: notes.append('head cannot come out cleanly, ' + w + ': ' + cap[:40]); continue
        got = True; break
    if not got: return dict(ok=False, why='no clean reaction photo', notes=notes)
    crop_out = dict(x=int(round(box[0] * kk)), y=int(round(box[1] * kk)), w=int(round((box[2] - box[0]) * kk)), h=int(round((box[3] - box[1]) * kk)))
    notes.append('main photo %d, layout: scorer x %.2f, head %.2f; frame x%.2f, circle %d, face x%.1f%s' % (pick, hxr, hhr, z, D, s, ', grown' if big_try else ''))
    big = rp.resize((rw, rh), Image.LANCZOS)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); photo = Image.new('RGBA', (W, H), (0, 0, 0, 0)); photo.paste(big, (ox, oy))
    sd = Image.new('L', (W, H), 0); ImageDraw.Draw(sd).ellipse((cx - D / 2 + 10, cy - D / 2 + 26, cx + D / 2 + 10, cy + D / 2 + 26), fill=140)
    layer = Image.composite(Image.new('RGBA', (W, H), (0, 0, 0, 255)), layer, sd.filter(ImageFilter.GaussianBlur(34)))
    ring = Image.new('L', (W, H), 0); ring.paste(disc(D + 2 * RING), (int(cx - D / 2 - RING), int(cy - D / 2 - RING)))
    layer = Image.composite(Image.new('RGBA', (W, H), (255, 255, 255, 255)), layer, ring)
    inside = Image.new('L', (W, H), 0); inside.paste(disc(D), (int(cx - D / 2), int(cy - D / 2)))
    layer = Image.composite(photo, layer, inside)
    up = Image.new('L', (W, H), 0); ImageDraw.Draw(up).rectangle((0, 0, W, int(cy - 0.12 * D)), fill=255)
    pop = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pop.paste(clean.resize((rw, rh), Image.LANCZOS), (ox, oy))
    head = Image.composite(photo, pop, inside); head.putalpha(ImageChops.multiply(sil, up)); layer = Image.alpha_composite(layer, head)      # his whole head and hair, exactly as cut out
    # the scorer stays in front: cut him out of the circle layer
    seen = layer; MF, CF = front(ph.crop(box).resize((W, H), Image.LANCZOS).convert('RGB'), M, cx, cy, D, notes)
    if CF is None: a = ImageChops.multiply(layer.getchannel('A'), ImageChops.invert(MF)); layer = layer.copy()
    else:      # at soft hair the clean hair colour is laid over the inset; where he is solid the card's own photo shows
        a = ImageChops.multiply(layer.getchannel('A'), MF.point(lambda v: 255 if v < 225 else int(255 * (255 - v) / 30)))
        layer = Image.composite(CF.convert('RGBA'), layer, MF)
    layer.putalpha(a)
    bb = a.point(lambda v: 255 if v > 2 else 0).getbbox(); out = layer.crop(bb)
    buf = io.BytesIO(); out.save(buf, 'PNG', optimize=True)
    ground = Image.new('RGB', (bb[2] - bb[0] + 160, bb[3] - bb[1] + 160), (38, 40, 48)); sb = seen.crop(bb); ground.paste(sb.convert('RGB'), (80, 80), sb.getchannel('A'))   # the same ground all round, also when the head is near the top of the card
    orig = Image.new('RGB', ground.size, (38, 40, 48)); po = photo.crop((bb[0] - 80, bb[1] - 80, bb[2] + 80, bb[3] + 80)); orig.paste(po.convert('RGB'), (0, 0), po.getchannel('A'))
    two = Image.new('RGB', (2 * ground.width + 40, ground.height), (255, 255, 255)); two.paste(orig, (0, 0)); two.paste(ground, (ground.width + 40, 0)); ground = two   # left the untouched photo, right the inset: a missing piece shows by comparing
    lb = io.BytesIO(); ground.save(lb, 'JPEG', quality=92)   # for the final look: the inset whole, on a plain dark ground
    if src.get('long'): pick -= len(opts) // 2
    whole = dict(full=True) if src.get('long') and box[3] > ph.height / 1.45 + 1 else {}
    if whole: crop_out = {k: int(round(v)) for k, v in src['crop'].items()}; x0y0 = bb[:2]; bb = (0, 0, W, H); done = finished(ph.crop(box).resize((W, H), Image.LANCZOS), out, x0y0)
    return dict(ok=True, **whole, look=base64.b64encode(lb.getvalue()).decode(), pick=pick, x=bb[0], y=bb[1], w=bb[2] - bb[0], h=bb[3] - bb[1], png=done if whole else base64.b64encode(buf.getvalue()).decode(), crop=crop_out, react=cap, hidden=round(f, 2), notes=notes)

if __name__ == '__main__':
    # on GitHub the job comes from the dispatch event file (never from the environment, which is printed in the public log)
    ev = os.environ.get('GITHUB_EVENT_PATH')
    job = json.loads(json.load(open(ev))['inputs']['job']) if ev and len(sys.argv) < 2 else json.load(open(sys.argv[1]))
    try: res = __import__(job['kind']).build(job) if job.get('kind') in ('pair', 'trio', 'crest') else build(job)   # pair.py: the two stacked photos of the duel card; trio.py: three photos, one above two; crest.py: the speaker and his club's crest
    except Exception as e: res = dict(ok=False, why='error: ' + str(e)[:200])
    print(json.dumps({k: v for k, v in res.items() if k not in ('png', 'react', 'jpg', 'look')}))
    if job.get('resume'):
        req = urllib.request.Request(job['resume'], data=json.dumps(res).encode(), headers={'Content-Type': 'application/json', **UA}, method='POST')
        print('sent', urllib.request.urlopen(req, timeout=60).status)
    elif len(sys.argv) > 2: json.dump(res, open(sys.argv[2], 'w'))
