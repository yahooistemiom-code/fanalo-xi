"""FANALO FC kutu: one card job, start to finish, on a GitHub runner (or this Mac).
   photos -> free filter -> face check -> ONE cheap look (n8n asks Gemini which photo) -> cut -> draw -> layout gate -> finished card back to n8n
   usage: python kutu.py job.json [out folder]      on GitHub the job comes from the event file, never from an env line (public log)
job: { donus: resume url | null, kisi: [{ad, v:[b64 int8 vectors], ref:[picture urls]}], foto: [[{u,b,s}], ...per person], yasak: [dhash], bakis: bool, adet: 2,
       kart: [ {t, man:0, two:1, crest:'arsenal', ...template fields} ... best first ], klasik: true = the old look (klasik.mjs). A 'cift' comes back with jpg and jpg2: one post, two photos }
The log holds only counts, template names and reasons: no url, no name (public repo)."""
import base64, concurrent.futures as cf, json, os, re, subprocess, sys, tempfile, time, traceback, urllib.request
import numpy as np, cv2
KOK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, KOK)
MODEL = os.environ.setdefault('FC_MODEL', KOK + '/model'); T0 = time.time(); UA = {'User-Agent': 'FanaloMatchDesk/1.0', 'Accept': 'image/jpeg,image/png,image/webp,*/*'}
ESKI, ESKI_URL = {}, 'https://raw.githubusercontent.com/yahooistemiom-code/fanalo-xi/main/crest/%s.jpg'   # the 565 approved club and country photos
def amblem_yenile(im, b, siyah):
    """the approved photo carries our small emblem with the old wavy edge: the same emblem from the full-size original in the same place, size and colour; nothing else is touched (Derin, 26 Dec)"""
    try:
        p = next(p for p in (KOK + '/kart/fanalo-beyaz.png', KOK + '/../kart/fanalo-beyaz.png') if os.path.exists(p)); A = cv2.imread(p, -1)[..., 3]; h = round(88 * A.shape[0] / A.shape[1]); x, y, r = 496, 1176, 8
        a = np.zeros((h + 2 * r, 88 + 2 * r), 'f4'); a[r:-r, r:-r] = cv2.resize(A, (88, h), interpolation=cv2.INTER_AREA) / 255.; q = im[y - r:y + h + r, x - r:x + 88 + r].copy()
        eski = cv2.dilate((a > .02).astype('u1'), np.ones((5, 5), 'u1')); zemin = cv2.inpaint(q, eski, 5, cv2.INPAINT_TELEA).astype('f4'); renk_ = np.median(q[a > .99], 0); ust = np.repeat(a[..., None], 3, 2)
        im[y - r:y + h + r, x - r:x + 88 + r] = np.clip(np.where(eski[..., None] > 0, zemin * (1 - ust) + renk_ * ust, q), 0, 255).astype('u1'); return cv2.imencode('.jpg', im, [1, 96])[1].tobytes()
    except Exception: return b
def eski_kulup(slug):
    """the approved photo of a club or country as it is, or None. Two tries, a whole 1080x1350 JPEG or nothing"""
    if not slug: return None
    if slug in ESKI: return ESKI[slug]
    k = json.load(open(next(p for p in (KOK + '/kart/kulup.json', KOK + '/../kart/kulup.json') if os.path.exists(p)))).get(slug); b = None
    for sn in (6, 12) if k else ():
        try:
            with urllib.request.urlopen(urllib.request.Request(ESKI_URL % k['id'], headers=UA), timeout=sn) as r: b = r.read()
            im = cv2.imdecode(np.frombuffer(b, 'u1'), 1)
            if im is not None and im.shape[:2] == (1350, 1080) and b[:2] == b'\xff\xd8' and b.rstrip(b'\0')[-2:] == b'\xff\xd9': b = amblem_yenile(im, b, k.get('siyah')); ESKI[slug] = b; return b
        except Exception: pass
        b = None
    return b
TANI = .363                                                    # proof photos only: the face model's own published limit for "the same man"; old photos of legends stay below YES, and here the title names him too
SURE, YES, GAP, OTHER, LOW = .50, .42, .05, .50, .30           # face likeness: arsiv/arastirma/foto-yuz (61,621 wrong pairs, none over SURE)
DAIRE = 230                                                    # radius of the circle on the 1080 card (41-44 % of its width, YARICAP in yer.mjs)
SERIT_NET = 1.0                                             # men side by side, after all heads got the same size
NET_IYI = .9                                                 # the big man: while a photo this sharp is there, a softer one is not even offered. What passes in the small ring is not good enough for the whole card (Maresca, 26 Dec: refused at 1.17, liked at 0.76)
NETLIK = 1.8                                                   # real pixels: no photo on any card is softer than this (Chris Wood, 26 Dec). Every photo Derin approved needs less than 1.6
KENAR = (60, 40)                                               # with words, without: a lone man's middle (head and body) at most this many px from the middle of the card, or another photo is taken. The 13 photos Derin approved: 42 and 14
BUYUT = 1.62                                                   # a photo is enlarged at most this much on the 1080 card
TEK_ADAM = {'temiz', 'soz', 'uc', 'takim', 'liste', 'form', 'kalan', 'sezon', 'tablo', 'cift', 'yaris', 'yol', 'kacirir', 'dusus', 'karne'}   # old-look cards with one man alone: he as a whole stands in the middle
KESIK_MAN = {'kiyas', 'duello', 'haber', 'arma', 'kelimeArka', 'rekor', 'ikiAn'}   # templates where something stands behind him
TAM = {'kiyas', 'arma', 'kelimeArka', 'rekor'}                 # ... and the photo behind him is darker or tinted: the whole body is cut
YER = {k: tuple(v) for k, v in json.load(open(next(p for p in (KOK + '/kart/yer.json', KOK + '/../kart/yer.json') if os.path.exists(p)))).items() if k != '_'}   # one table for the page and this filter
YER.update({k: YER['duo'] for k in ('duello', 'haber', 'ikiAn')}); GRI = '#1c1c2c'
# the old look (klasik.mjs): cx, top, face width, how far the head may be lowered, how far the photo must reach down, how much bigger than planned the head may get for that, how far the photo may reach over the side, and no words on the card
BOS_KART = {'temiz', 'halka', 'arma', 'cift'}; KAFA = 270      # text-free: the photo fills the card; a head wider than 270 px looks too big (Derin on Yamal and Pochettino, 26 Dec)
YAKIN = 225                                                     # a lone man on a photo without words: his face this wide. Mac Allister stood too far back with 186 (Derin, 1 Jan 2027); twelve other posted ones had 223 on average. Only as far as the photo stays sharp (NET_IYI)
class Yer(dict): pass
SERIT = {'uclu': dict(n=3, H=980, top=170, face=176)}   # men side by side in leaning strips: the same numbers as serit() in karakter.mjs
def klasik_yer(s, ikinci=False):
    t = s['t']
    if t in SERIT: return Yer(tur='serit', **SERIT[t], enaz=60 if ikinci else 150)   # three men: the hair of the first one starts under our logo
    if ikinci: return 'daire' if t in ('halka', 'soz', 'once', 'form') else Yer(tur='alt') if t in ('duello', 'atisma') else klasik_yer(dict(t='temiz'))
    if s.get('an'): return 'an'
    if s.get('yerFoto'): return None
    if t in ('duello', 'atisma'): return Yer(tur='ust')
    bos = t in BOS_KART; cx, top, face, drop, pay = (362, 128, 190, 190, 150) if t == 'arma' or t in ('soz', 'soru') and s.get('crest') else (392, 118, 185, 170, 150) if s.get('two') is not None and t in ('halka', 'soz', 'once', 'form') or s.get('konu') else (540, 112, 172, 190, 0)
    return Yer(tur='tam', cx=cx, top=top, face=face, drop=drop, pay=pay, low=1352 if bos else 1080 if t in ('soz', 'soru') else 960, mx=4 if bos else 1.4 if s.get('two') is not None else 1.8, bos=bos, **({'hedef': YAKIN} if t in ('temiz', 'cift') else {}))
def yer_sec(s):
    """where the main man of this card stands"""
    if s.get('klasik'): return klasik_yer(s)
    if s.get('an'): return 'tablo' if s.get('tablo') else 'an'
    if s['t'] == 'yer': return None
    return YER['duo'] if s.get('two') is not None else YER['arma'] if s.get('crest') else YER.get(s['t'], YER['solo'])
S = dict(model='birefnet-lite-1024.onnx', ikinci='modnet.onnx', genis_sac_payi=1.3, kapi=dict(gecer_en_cok=.005, ret_en_az=.06, kutu_kat=[.85, 1.17], orta_ret=.03, tek_kutu_ret=.025, top_en_cok=.08), kesimsiz_kafa_ustu=dict(pay=.05))
sure, gunluk = {}, []
def say(*a): gunluk.append(' '.join(map(str, a))); print('%5.1f' % (time.time() - T0), *a, flush=True)
class Saat:
    def __init__(s, ad): s.ad = ad
    def __enter__(s): s.t = time.time()
    def __exit__(s, *a): sure[s.ad] = round(sure.get(s.ad, 0) + time.time() - s.t, 1)

inmeyen = {}                                                   # why pictures did not come: {'403': 2, 'buyuk': 1}
def espn_yedek(u):
    """the full size of a photo of today comes to ESPN's server only hours later (27 Dec: every photo of the day answered 404); the cut that the page itself shows is there at once"""
    m = re.search(r'espncdn\.com/combiner/i\?img=(/photo/\d{4}/\d{4}/r\d+)\.jpg', u); return f'https://a.espncdn.com{m[1]}_1296x729_16-9.jpg' if m else None
def indir(u, en_cok=22e6, sn=9):
    b = indir_(u, en_cok, sn); y = None if b else espn_yedek(u); return b or (indir_(y, en_cok, sn) if y else None)
def indir_(u, en_cok=22e6, sn=9):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=sn) as r:
            b = r.read(int(en_cok) + 1); n = '' if 9000 < len(b) <= en_cok else 'buyuk' if len(b) > en_cok else 'kucuk'
            if n: inmeyen[n] = inmeyen.get(n, 0) + 1; return None
            return b
    except Exception as e: n = str(getattr(e, 'code', '') or type(e).__name__); inmeyen[n] = inmeyen.get(n, 0) + 1; return None
def hepsini_indir(U, sabir=False):
    """all at once; after 6 s ten pictures are enough, after 13 s we go on with what is here. sabir = a later round: big files, so wait for them"""
    ex = cf.ThreadPoolExecutor(36); F = [ex.submit(indir, u, 22e6, 18 if sabir else 9) for u in U]; t = time.time(); al = lambda f: f.result() if f.done() else None
    while not all(f.done() for f in F) and time.time() - t < (32 if sabir else 13) and not (not sabir and time.time() - t > 6 and sum(al(f) is not None for f in F) >= 10): time.sleep(.1)
    ex.shutdown(wait=False, cancel_futures=True); return [al(f) for f in F]
def dhash(im):
    g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (9, 8), interpolation=cv2.INTER_AREA).astype(int); return '%016x' % int(''.join('1' if x else '0' for x in (g[:, 1:] > g[:, :-1]).flatten()), 2)
_f = lambda a, b: bin(int(a, 16) ^ int(b, 16)).count('1')
def iz(im, yuz):
    """256 bits around the face: finds the same photo in another crop or size (10,604 pairs, 25 Dec: every pair up to 53 was the same shot, first different one 62)"""
    x, y, w, h = yuz; s, t = 3.2 * w, 3. * h; g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), max(.5, s / 37)); a = cv2.warpAffine(g, np.float32([[17 / s, 0, -(x + w / 2 - s / 2) * 17 / s], [0, 16 / t, -(y - .9 * h) * 16 / t]]), (17, 16), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(int)
    return '%064x' % int(''.join('1' if v else '0' for v in (a[:, 1:] > a[:, :-1]).flatten()), 2)
def ayni_foto(a, b, n=6):
    """a, b: 16 hex (whole picture) or 80 hex (whole picture + face)"""
    return _f(a[:16], b[:16]) <= n or len(a) == 80 == len(b) and _f(a[16:], b[16:]) <= 52

# ---- who is it
def coz(s): v = np.frombuffer(base64.b64decode(s), 'i1').astype('f4'); return v / np.linalg.norm(v)
def galeri():
    """vectors of every club portrait in this repo, no names: only to notice that a face is surely ANOTHER known man"""
    p = os.environ.get('FC_GALERI', MODEL + '/galeri.npy'); return np.load(p) if os.path.exists(p) else np.zeros((0, 128), 'f4')
class Kimlik:
    def __init__(s, kisi):
        import foto; G = galeri(); s.ben = []
        for k in kisi:
            V = [coz(v) for v in k.get('v') or []]
            if not V:                                          # nobody stored: the picture of his encyclopedia page
                for u in (k.get('ref') or [])[:2]:
                    b = indir(u); im = b and foto.open_image(b); F = foto.find_faces(im) if im is not None and im is not False else []
                    if len(F) == 1 and 'vec' in F[0] and F[0]['yaw'] < .7: V.append(F[0]['vec'])
            s.ben.append(np.array(V, 'f4').reshape(-1, 128))
        s.baska = []
        for i, B in enumerate(s.ben):
            o = G[(G @ B.T).max(1) < .60] if len(B) and len(G) else G
            r = [b for j, b in enumerate(s.ben) if j != i and len(b) and kisi[j].get('ad') != kisi[i].get('ad')]; s.baska.append(np.vstack([o] + r) if r else o)
    def sor(s, F, i):
        """-> ('yes'|'maybe'|'wrong'|'unknown', index of his face)"""
        R = [(j, f, float((s.ben[i] @ f['vec']).max()) if len(s.ben[i]) else None, float((s.baska[i] @ f['vec']).max()) if len(s.baska[i]) else 0.) for j, f in enumerate(F) if 'vec' in f and f['h'] >= 40]
        if not R: return 'unknown', None
        big = max(R, key=lambda r: r[1]['h'] * (r[1]['score'] >= .7))
        if not len(s.ben[i]): return ('wrong', None) if big[3] >= OTHER and big[1]['yaw'] < .9 else ('unknown', None)
        j, f, own, oth = max(R, key=lambda r: r[2])
        if own >= YES and own - oth >= .03: return ('yes' if own >= SURE and own - oth >= GAP else 'maybe'), j
        if own < .18 and big[1]['yaw'] < .5 and big[1]['score'] >= .8 and big[1]['h'] >= 90: return 'wrong', None   # a clear face that is nowhere near his
        if own < LOW and big[3] >= OTHER and big[1]['yaw'] < .9 and big[1]['score'] >= .7: return 'wrong', None
        return 'unknown', None

# ---- does the photo fit the place on the card (the same walk as stand() in sablon.mjs)
def dur(w, h, yuz, cx, top, face, drop, mx=1.75, tepe=None):
    hx, ht, fw = yuz[0] + yuz[2] / 2, tepe if tepe is not None else yuz[1] - yuz[3] * .35, yuz[2]; k = max(face / fw, cx / hx, (1080 - cx) / max(1, w - hx)); son = max(k, face * mx / fw)
    while True:
        hi = max(min(drop, ht * k), 58) if drop else top; lo = min(top, hi) if drop else top; t = min(hi, max(lo, 1352 - (h - ht) * k))
        if (h - ht) * k + t >= 1352 or k * 1.01 > son: return k, t, (h - ht) * k + t
        k *= 1.01
def dur_klasik(w, h, yuz, y, tepe=None):
    """the walk of stand() for the old look -> k, top of his hair on the card, where the photo ends"""
    hx, ht, fw = yuz[0] + yuz[2] / 2, tepe if tepe is not None else yuz[1] - yuz[3] * .35, yuz[2]; cx, face, r = y['cx'], y['face'], max(1, w - hx)
    k = max(min(face / fw, max(1.6, .86 * face / fw)), cx / hx, (1080 - cx) / r)
    if y['pay']: k = max(k, min(1.12 * k, max((cx + y['pay']) / hx, (1080 - cx + y['pay']) / r)))
    son = max(k, face * y['mx'] / fw)
    while True:
        hi = max(min(y['drop'], ht * k), 58); lo = min(y['top'], hi); t = min(hi, max(lo, y['low'] - (h - ht) * k))
        if (h - ht) * k + t >= y['low'] or k * 1.01 > son: return k, t, (h - ht) * k + t
        k *= 1.01
def el_payi(im, yuz, k, l, t):
    """share of the words' ground (card y 900-1290) that has the colour of his own face: hands and arms the headline would cover"""
    H, W = im.shape[:2]; x, y, w, h = map(int, yuz); f = cv2.cvtColor(im[max(0, y + int(.45 * h)):y + int(.8 * h), max(0, x + int(.2 * w)):x + int(.8 * w)], cv2.COLOR_BGR2YCrCb).reshape(-1, 3)
    c = cv2.resize(im[int(min(H - 2, max(0, (900 - t) / k))):int(max(2, min(H, (1290 - t) / k))), int(max(0, (64 - l) / k)):int(min(W, (1016 - l) / k))], (120, 50)) if len(f) else None
    if c is None: return 0.
    m, s = np.median(f, 0), np.maximum(f.std(0), (18, 4, 4)); z = cv2.cvtColor(c, cv2.COLOR_BGR2YCrCb).reshape(-1, 3); ok = (np.abs(z[:, 0] - m[0]) < 2.4 * s[0]) & (np.abs(z[:, 1:] - m[1:]) < 1.8 * s[1:]).all(1); return float(cv2.morphologyEx(ok.reshape(50, 120).astype('u1'), cv2.MORPH_OPEN, np.ones((4, 4), 'u1')).mean())
def isik_sira(A, daire=False):
    """a face much darker than the same man's other photos stands in the shade (compared only with himself, never with a fixed number: skin is not light). The small face in the ring must be brighter than the big one: a phone shows it 60 px wide (Pochettino, 25 Dec night)"""
    alt = .80 if daire else .64; L = [a['isik'] for a in A if a.get('isik')]
    if len(L) < 4: return A
    m = float(np.median(L)); o = []
    for a in A:
        r = (a.get('isik') or m) / m; a['puan'] -= (90 if daire else 60) * max(0, (1. if daire else .9) - r)
        if r >= alt: o.append(a)
    return o
def tablo_yeri(W, H, k, f, G):
    """table card: can his face stand near the middle (750 of 1080, or 330) with the 424 px table beside it and no other face under it? Same rules as tabloYeri on the page; his shoulders are guessed from the face (measured on 12 photos, 26 Dec), the page measures them exactly"""
    for z in (1, .94, .88, .82):
        K = k * z
        if W * K < 1080 or f['h'] * K < 118: continue
        for hedef, x0, x1 in ((750, 42, 494), (330, 586, 1038)):
            fx = (f['x'] + f['w'] / 2) * K; l = min(0, max(1080 - W * K, hedef - fx)); t = min(0, 350 - (f['y'] + f['h'] / 2) * K)
            if abs(fx + l - hedef) > 100 or l + (f['x'] - .3 * f['w']) * K < 40 or l + (f['x'] + 1.3 * f['w']) * K > 1040: continue
            c, b = fx + l, 1.45 * f['w'] * K
            if (min(x1 - 14, c + b) - max(x0 + 14, c - b)) / 424 > .25: continue
            if not any(l + (g['x'] + 1.25 * g['w']) * K > x0 and l + (g['x'] - .25 * g['w']) * K < x1 and t + (g['y'] + 1.1 * g['h']) * K > 580 and t + (g['y'] - .5 * g['h']) * K < 960 for g in G): return True
    return False


def olc(b, i, kim, yasak, yer, govde=False, gercek=False):
    """one downloaded photo -> measured candidate or the reason it fell"""
    import foto
    im = foto.open_image(b)
    if im is None: return None, 'acilmadi'
    if min(im.shape[:2]) < 420: return None, 'kucuk'
    if max(im.shape[:2]) > 2600: k = 2600 / max(im.shape[:2]); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    H, W = im.shape[:2]; d = dhash(im)
    m = foto.measure(im)
    if m['faces']: f = m['faces'][m['main']]; d += iz(im, [f[q] for q in 'xywh'])
    if any(ayni_foto(d, y) for y in yasak): return None, 'daha once kullanildi'
    if yer in ('an', 'tablo'):                                            # a moment, not one man (the cup being lifted): the main faces together, above the words
        G = [f for i, f in enumerate(m['faces']) if i == m['main'] or f['score'] > .75]; F = [f for f in G if f['h'] >= .5 * max(g['h'] for g in G) and (yer == 'an' or f is m['faces'][m['main']] or f.get('sharp', 1) > .1)]; k = max(1080 / W, 1350 / H)
        if not F: return None, 'yuz yok'
        if m['text'] or m['seam'][0] > .62: return None, 'ustunde yazi'
        if k > 1.8: return None, 'kucuk'                       # an old scan may be a little softer than a photo of today
        s, best = 1080 / k, None                               # s = how much width the card shows: slide the frame to where the most main faces are whole and none is cut by the edge
        for q in np.linspace(0, max(0, W - s), 49):
            ic = [f for f in F if q + .2 * f['w'] <= f['x'] and f['x'] + 1.2 * f['w'] <= q + s]; kes_ = [f for f in F if f not in ic and f['x'] + f['w'] > q and f['x'] < q + s]
            if ic: g = np.average([f['x'] + f['w'] / 2 for f in ic], weights=[f['h'] for f in ic]); n = sum(f['h'] for f in ic) - 1.3 * sum(f['h'] for f in kes_) - .4 * max(f['h'] for f in ic) * abs(g - q - s / 2) / (s / 2); best = max(best or (-1e9,), (n, float(q), len(kes_)), key=lambda z: z[0])
        if not best and yer == 'tablo': g = max(F, key=lambda f: f['h']); best = (0, float(min(max(0, W - s), max(0, g['x'] + g['w'] / 2 - s / 2))), 0)   # the page itself looks for the frame and the free place (tabloKur)
        if not best: return None, 'yuzler kenarda'
        q, kesik_ = best[1], best[2]; F = [f for f in F if q <= f['x'] and f['x'] + f['w'] <= q + s]; y0, y1 = min(f['y'] for f in F), max(f['y'] + f['h'] for f in F); x0, x1 = min(f['x'] for f in F), max(f['x'] + f['w'] for f in F); orta = q + s / 2
        if yer == 'tablo': F = [max(F, key=lambda f: f['h'])] if max(f['h'] for f in F) > 1.35 * min(f['h'] for f in F) else F; y0, y1, x0, x1 = min(f['y'] for f in F), max(f['y'] + f['h'] for f in F), min(f['x'] for f in F), max(f['x'] + f['w'] for f in F)
        if y1 * k - (H * k - 1350) > (1150 if gercek else 940): return None, 'yuzler yazinin altinda'
        l, t = min(0, max(1080 - W * k, 540 - orta * k)), min(0, max(1350 - H * k, (350 if yer == 'tablo' else 560 if gercek else 470) - (y0 + y1) / 2 * k))   # same sum as yer in sablon.mjs
        if yer != 'tablo' and any(l + (f['x'] - .15 * f['w']) * k < 158 and l + (f['x'] + 1.15 * f['w']) * k > 48 and t + (f['y'] - .5 * f['h']) * k < 156 and t + (f['y'] + f['h']) * k > 46 for f in G): return None, 'logonun altinda kafa'
        return dict(im=im, d=d, yuzler=[[int(f[q]) for q in 'xywh'] for f in F], hepsi=[[int(f[q]) for q in 'xywh'] for f in G if f['h'] * k > 34 and (f in F or f.get('sharp', 1) > .1)], yuz=[int(x0), int(y0), int(x1 - x0), int(y1 - y0)], orta=round(orta, 1), puan=60 + (0 if yer == 'tablo' else 6 * min(6, len(F))) + 10 * min(1, W / 2000) - 20 * kesik_ - (60 if yer == 'tablo' and not tablo_yeri(W, H, k, max(F, key=lambda f: f['h']), G) else 0) - (8 * (len(G) - 1) if yer == 'tablo' else 0), k=k, net=round(k / max(.3, m['real']), 2), kim='yer'), ''
    if yer is None:                                            # a place, not a man: a wide clean picture
        if any(f['h'] > .16 * H for f in m['faces']) or m['text'] or m['seam'][0] > .62 or m['flat'] > .5: return None, 'yer fotosu degil'
        k = max(1080 / W, 1350 / H); return (None, 'kucuk') if k > BUYUT else (dict(im=im, d=d, yuz=None, puan=60 + 10 * min(1, W / 2000), k=k, net=round(k / max(.3, m['real']), 2), kim='yer'), '')
    if not m['faces']: return None, 'yuz yok'
    kim_ne, j = kim.sor(m['faces'], i)
    if kim_ne == 'wrong': return None, 'baska kisi'
    j = m['main'] if j is None else j; f = m['faces'][j]; yuz = [f['x'], f['y'], f['w'], f['h']]; d = d[:16] + iz(im, yuz)
    if any(ayni_foto(d, y) for y in yasak): return None, 'daha once kullanildi'
    if m['seam'][0] > .62: return None, 'kolaj'
    if m['flat'] > .55 and (yer != 'daire' or gercek): return None, 'duz zemin'   # in the circle he is cut out: what stood behind him is not seen
    if m['text']: return None, 'ustunde yazi'
    if f['y'] < .12 * f['h'] or f['x'] < -.04 * f['w'] or f['x'] + f['w'] > W + .04 * f['w']: return None, 'kafa kesik'
    if f.get('sharp', 1) < .10: return None, 'bulanik'
    if f.get('parlak', 200) < 98: return None, 'yuzu karanlik'   # the bright parts of a face (92nd percentile, 0..255): 575 faces of 25 Dec, below 98 every one stood in the shade, whatever the skin
    x0, y0, w0, h0 = [int(v) for v in yuz]; q = cv2.cvtColor(im[max(0, y0 + int(.15 * h0)):y0 + int(.85 * h0), max(0, x0 + int(.15 * w0)):x0 + int(.85 * w0)], cv2.COLOR_BGR2GRAY); orta = float(np.median(q)) if q.size else 0.; isik = (orta + f.get('parlak', 200)) / 2
    if yer == 'daire' and orta < 40: return None, 'yuzu karanlik'
    goz = foto.gozler(im, f) if f['h'] >= 70 and f['yaw'] < 1 else None   # (more closed eye, more open eye) 0..1
    # closed eyes alone throw nothing out: a strong photo with a natural face may pass (Derin about Endrick, 25 Dec night). Ugly, blurred or comic faces are seen by the photo choice and the last look
    yuzu = -10 * (goz is not None and goz[0] < .5 and f['yaw'] < .5) - 14 * max(0, .62 - f.get('denge', 1)) / .3   # one eye shut; half of the face in the dark
    if yer == 'daire':                                         # same sum as yuvarlakIci() in yer.mjs: head width .72 r (.46 when his body is the news), the body must reach the bottom of the ring and its sides
        F, son = (.46, 1.2) if govde else (.52, 1.25) if gercek else (.72, 1.33); DAIRE = 216 if gercek else globals()['DAIRE']; k0 = F * DAIRE / yuz[2]; az = 2.12 * DAIRE / max(1, H - (yuz[1] - .30 * yuz[3])); k = max(k0, az); need = k / max(.3, f.get('real', 1) if f['h'] > 90 else m['real']); hx = yuz[0] + yuz[2] / 2
        if az > son * k0: return None, 'altta foto kalmiyor'
        if min(hx, W - hx) * k0 * son < (.9 if gercek else .66) * DAIRE: return None, 'yanda foto kalmiyor'   # with the real ground the photo itself must reach the ring's edge
        if k > BUYUT: return None, 'kucuk'
        if gercek:                                             # the real ground is seen in the ring: an empty white sky behind him is a white disc on a dark card (Derin, 1 Jan 2027, Branthwaite: "arkadaki background bembeyaz, guzel durmuyor")
            r = DAIRE / k; cy = yuz[1] + .6 * yuz[3]; q = im[int(max(0, cy - r)):int(cy + r), int(max(0, hx - r)):int(hx + r)]; g = cv2.cvtColor(q, cv2.COLOR_BGR2GRAY) if q.size else None
            if g is not None and float((g > 222).mean()) > .30: return None, 'bembeyaz arka'
        if need > NETLIK: return None, 'buyutulmus kucuk foto'
        if any(g is not f and g['h'] > .5 * f['h'] and abs(g['x'] + g['w'] / 2 - yuz[0] - yuz[2] / 2) * k < DAIRE and g['score'] > .75 for g in m['faces']): return None, 'ikinci yuz'
        return dict(im=im, d=d, yuz=yuz, puan=100 - 22 * max(0, need - 1) - 16 * min(1, f['yaw']) + 8 * min(1, f.get('sharp', 0) / .6) + yuzu + dict(yes=14, maybe=0).get(kim_ne, -8), k=k, t=0, kim=kim_ne, isik=isik), ''
    if isinstance(yer, Yer): return olc_klasik(im, m, f, yuz, d, yer, yuzu, isik, kim_ne)
    cx, top, face, drop = yer; iki = tuple(yer) == YER['duo']; k, t, end = dur(W, H, yuz, cx, top, face, drop, 1.25 if iki else 1.75)   # two faces: the big one may not fill the card (Haaland + Guardiola, 25 Dec)
    if iki and k * yuz[2] > 1.27 * face: return None, 'cok yakin cekim'
    need = k / max(.3, f.get('real', 1) if f['h'] > 90 else m['real'])
    if k > BUYUT: return None, 'kucuk'
    if need > NETLIK: return None, 'buyutulmus kucuk foto'
    if end < 1000: return None, 'altta foto kalmiyor'
    L, R = -(yuz[0] + yuz[2] / 2) * k + cx, 0; o = [g for g in m['faces'] if g is not f and g['h'] > .55 * f['h'] and 0 < (g['x'] + g['w'] / 2) * k + L < 1080 and g['score'] > .75 and g.get('sharp', 0) > .1]
    if o: return None, 'ikinci yuz'
    ce = t + (yuz[1] + yuz[3] * 1.45 - (yuz[1] - .35 * yuz[3])) * k + yuz[3] * k                     # where the crest on his chest ends: it should stand above the words
    ust = cv2.cvtColor(cv2.resize(im[:max(8, int(yuz[1] + yuz[3]))], (64, 48), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY); beyaz = float((ust > 222).mean())   # an empty white sky behind him looks like a cut-out on paper (Clement, 25 Dec)
    if beyaz > .34: return None, 'bembeyaz arka'
    p = yuzu - 60 * max(0, beyaz - .12) - min(14, max(0, ce - 900) * .05) - 22 * el_payi(im, yuz, k, -(yuz[0] + yuz[2] / 2) * k + cx, t - (yuz[1] - .35 * yuz[3]) * k) + 100 - 45 * max(0, k * f['w'] / face - 1) - 22 * max(0, need - 1) - 16 * min(1, f['yaw']) + 8 * min(1, f.get('sharp', 0) / .6) - max(0, 1352 - end) * .06 + dict(yes=14, maybe=0).get(kim_ne, -8)
    return dict(im=im, d=d, yuz=yuz, puan=p, k=k, t=t, kim=kim_ne, isik=isik), ''

def yakinlas(w, h, yuz, y, net):
    """how wide his face is planned on THIS photo: closer than before, never softer than NET_IYI, never farther away. net = real pixels needed at scale 1"""
    if not y.get('hedef'): return y
    k = dur_klasik(w, h, yuz, y)[0]; en = min(y['hedef'] / yuz[2], 1.6, (NET_IYI - .005) / net)
    return Yer(y, face=en * yuz[2]) if en > k * 1.02 else y

def olc_klasik(im, m, f, yuz, d, y, yuzu, isik, kim_ne):
    """the same questions for a card of the old look"""
    H, W = im.shape[:2]; hx, ht = yuz[0] + yuz[2] / 2, yuz[1] - .35 * yuz[3]; say_ = lambda k: k / max(.3, f.get('real', 1) if f['h'] > 90 else m['real'])
    if y['tur'] == 'serit':                                    # one man of two or three in his strip; same sum as serit() and kapla() in karakter.mjs. All get the same head size, so nobody may need a much bigger one than the plan
        w = 1080 / y['n']; WW = w + 92; az = max((y['H'] - y['top']) / max(1, H - ht), y['H'] / H, WW / W); k = max(az, y['face'] / yuz[2]); kafa = k * yuz[2]; l, t = min(0, max(WW - W * k, w / 2 + 46 - hx * k)), min(0, max(y['H'] - H * k, y['top'] - ht * k)); fx, tepe_ = l + hx * k, t + ht * k
        if k > BUYUT or say_(k) > NETLIK: return None, 'kucuk'
        if kafa > 268: return None, 'kafa buyuk'
        if abs(fx - WW / 2) > 34: return None, 'seritte ortada degil'
        if tepe_ < y['enaz'] or tepe_ > y['top'] + 90: return None, 'kafa kesik'
        if any(g is not f and g['h'] > .5 * f['h'] and g['score'] > .75 and 0 < l + (g['x'] + g['w'] / 2) * k < WW and t + g['y'] * k < y['H'] for g in m['faces']): return None, 'ikinci yuz'
        return dict(im=im, d=d, yuz=yuz, puan=100 + yuzu - 40 * max(0, kafa / y['face'] - 1.05) - 34 * max(0, say_(k) - 1) - 16 * min(1, f['yaw']) + 8 * min(1, f.get('sharp', 0) / .6) - abs(fx - WW / 2) * .2 + dict(yes=14, maybe=0).get(kim_ne, -8), k=k, t=t, kim=kim_ne, isik=isik, net=round(float(say_(k)), 2), kafa=float(kafa)), ''
    if y['tur'] != 'tam':                                      # duel: each man has one half of the card behind the falling line; same sum as ikiKat() in karakter.mjs
        cx, top, HH = (300, 78, 724) if y['tur'] == 'ust' else (790, -20, 732); k0 = max(150 / yuz[2], 1080 / W, HH / H); k = max(k0, min(195 / yuz[2], cx / hx if cx > 540 else (1080 - cx) / max(1, W - hx))); l, t = min(0, max(1080 - W * k, cx - hx * k)), min(0, max(HH - H * k, top - ht * k)); fx, ust, alt = l + hx * k, t + ht * k, t + (yuz[1] + yuz[3]) * k
        if k > BUYUT or say_(k) > NETLIK: return None, 'kucuk'
        if k * yuz[2] > 300: return None, 'kafa buyuk'
        if abs(fx - cx) > 190: return None, 'yanda yazi yeri yok'
        if alt > 560 or y['tur'] == 'ust' and ust < 6: return None, 'altta foto kalmiyor'
        if any(g is not f and g['h'] > .5 * f['h'] and g['score'] > .75 and 0 < l + (g['x'] + g['w'] / 2) * k < 1080 and 0 < t + g['y'] * k < HH for g in m['faces']): return None, 'ikinci yuz'
        return dict(im=im, d=d, yuz=yuz, puan=100 + yuzu - 30 * max(0, k * yuz[2] / 195 - 1) - 22 * max(0, say_(k) - 1) - 16 * min(1, f['yaw']) + 8 * min(1, f.get('sharp', 0) / .6) - abs(fx - cx) * .08 + dict(yes=14, maybe=0).get(kim_ne, -8), k=k, t=t, kim=kim_ne, isik=isik), ''
    y = yakinlas(W, H, yuz, y, say_(1)); k, t, end = dur_klasik(W, H, yuz, y); kafa = k * yuz[2]; need = say_(k); l = y['cx'] - hx * k; ustu = t - ht * k
    if k > BUYUT: return None, 'kucuk'
    if need > NETLIK: return None, 'buyutulmus kucuk foto'      # a card without words is only its photo: soft is seen at once (Chris Wood, 26 Dec). Every photo Derin approved needs less than 1.6
    if y['bos'] and kafa > KAFA: return None, 'kafa buyuk'
    if end < y['low'] - (6 if y['bos'] else 45): return None, 'altta foto kalmiyor'
    if not y['bos'] and kafa > 1.62 * y['face']: return None, 'kafa buyuk'
    if any(g is not f and g['h'] > .55 * f['h'] and 0 < (g['x'] + g['w'] / 2) * k + l < 1080 and g['score'] > .75 and g.get('sharp', 0) > .1 for g in m['faces']): return None, 'ikinci yuz'
    ust = cv2.cvtColor(cv2.resize(im[:max(8, int(yuz[1] + yuz[3]))], (64, 48), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY); beyaz = float((ust > 222).mean())
    if beyaz > .34: return None, 'bembeyaz arka'
    ce = t + (yuz[1] + yuz[3] * 1.45 - ht) * k + yuz[3] * k
    p = yuzu - 60 * max(0, beyaz - .12) + 100 - (30 * max(0, kafa / y['hedef'] - 1) + 45 * max(0, 1 - kafa / y['hedef']) if y.get('hedef') else 30 * max(0, kafa / y['face'] - 1)) - (40 if y['bos'] else 22) * max(0, need - 1) - 16 * min(1, f['yaw']) + 8 * min(1, f.get('sharp', 0) / .6) + dict(yes=14, maybe=0).get(kim_ne, -8)
    if not y['bos']: p -= min(14, max(0, ce - 860) * .05) + 22 * el_payi(im, yuz, k, l, ustu)
    return dict(im=im, d=d, yuz=yuz, puan=p, k=k, t=t, kim=kim_ne, isik=isik, net=round(float(need), 2)), ''

def yakin_yer(a, y):
    """the same plan for a photo that was measured already, also when it was measured for another card"""
    return yakinlas(a['im'].shape[1], a['im'].shape[0], a['yuz'], y, a['net'] / a['k']) if a.get('net') and a.get('k') and a['yuz'] else y

def taninan(iyi, neden=None):
    """two or more photos where the face IS his: then nobody we could not recognise stays on the sheet (his son Tim Weah stood between George's photos, 26 Dec)"""
    kal = [a for a in iyi if a.get('kim') in ('yes', 'maybe')]
    if len(kal) < 2 or len(kal) == len(iyi): return iyi
    if neden is not None: neden['yuzu taninmadi'] = neden.get('yuzu taninmadi', 0) + len(iyi) - len(kal)
    return kal


def serit_net(L):
    """men side by side get the head of the biggest one: how soft is the worst of them then? A small sharp man blown up beside a giant is a soft photo too"""
    en = min(270, max(a.get('kafa') or 0 for a in L)); return max((a.get('net') or 0) * max(1, en / max(1, a.get('kafa') or en)) for a in L)
def net_once(iyi, neden=None, sinir=NET_IYI):
    """the big photo: sharp ones only, WITHOUT exception. None left = the flow searches again, wider (George Weah, 26 Dec: one photo of 34 was left, needed 1.61, and it went out because nothing else was there)"""
    kal = [a for a in iyi if a.get('net') is None or a['net'] <= sinir]
    if neden is not None: neden['buyuk fotoya yumusak'] = neden.get('buyuk fotoya yumusak', 0) + len(iyi) - len(kal)
    return kal

# ---- one picture with numbered choices: one cheap look instead of fifteen
def pafta(A, yol):
    n = min(8, len(A)); hu = []
    for i, a in enumerate(A[:n]):
        im, H, W = a['im'], *a['im'].shape[:2]
        if a.get('kare'): x0, y0, k = a['kare'][0], a['kare'][1], 384 / a['kare'][2]   # exactly the crop that will be posted
        elif a['yuz']: k = 384 / 1080 * a['k']; hx = a['yuz'][0] + a['yuz'][2] / 2; x0 = min(max(0, hx - 192 / k), max(0, W - 384 / k)); y0 = min(max(0, a['yuz'][1] - .6 * a['yuz'][3]), max(0, H - 480 / k))
        else: k = max(384 / W, 480 / H); x0, y0 = (W - 384 / k) / 2, (H - 480 / k) / 2
        c = cv2.warpAffine(im, np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]]), (384, 480), flags=cv2.INTER_AREA); cv2.rectangle(c, (0, 0), (58, 50), (0, 0, 0), -1); cv2.putText(c, str(i + 1), (12, 38), 0, 1.2, (0, 255, 255), 3); hu.append(c)
    while len(hu) % 4: hu.append(np.zeros((480, 384, 3), 'u1'))
    g = np.vstack([np.hstack(hu[i:i + 4]) for i in range(0, len(hu), 4)]); cv2.imwrite(yol, g, [1, 84]); return n
def yakin(A, yol):
    """the faces of the sheet once more, enlarged, same numbers: a red patch or smeared skin cannot be seen on the small sheet (Haaland, 28 Dec)"""
    hu = []
    for i, a in enumerate(A[:min(8, len(A))]):
        c = np.zeros((480, 384, 3), 'u1')
        if a['yuz']: x, y, w, h = a['yuz'][:4]; k = 480 / (1.5 * h); c = cv2.warpAffine(a['im'], np.float32([[k, 0, 192 - (x + w / 2) * k], [0, k, -(y - .3 * h) * k]]), (384, 480), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        cv2.rectangle(c, (0, 0), (58, 50), (0, 0, 0), -1); cv2.putText(c, str(i + 1), (12, 38), 0, 1.2, (0, 255, 255), 3); hu.append(c)
    while len(hu) % 4: hu.append(np.zeros((480, 384, 3), 'u1'))
    cv2.imwrite(yol, np.vstack([np.hstack(hu[i:i + 4]) for i in range(0, len(hu), 4)]), [1, 86]); return base64.b64encode(open(yol, 'rb').read()).decode()
def yolla(url, veri, sn=60):
    b = json.dumps(veri).encode(); q = urllib.request.Request(url, data=b, headers={'Content-Type': 'application/json', 'User-Agent': UA['User-Agent']})
    for i in range(3):
        try:
            with urllib.request.urlopen(q, timeout=sn) as r: return json.loads(r.read() or b'{}')
        except Exception as e: say('gonderilemedi', type(e).__name__, getattr(e, 'code', '')); time.sleep(2 + 3 * i)
    return None

# ---- cut: near look at the hair from kesim.py; whole body only when the ground behind him changes
class Kes:
    def __init__(s): s.k = None; s.hafiza = {}
    def __call__(s, a, tam, klasor):
        key = (id(a), tam)
        if key in s.hafiza: return s.hafiza[key]
        from kesim import Kesici
        with Saat('kesim'):
            s.k = s.k or Kesici(MODEL, S); r = s.k.kes(a['im'], a['yuz']); out = None
            if r.ok:
                H, W = a['im'].shape[:2]; x0, y0, x1, y1 = r.kutu; near = cv2.resize(r.rgba, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA if r.olcek > 1 else cv2.INTER_CUBIC); rgb, al = a['im'].copy(), np.zeros((H, W), 'f4')
                if tam: al = s.k.alfa(cv2.cvtColor(a['im'], cv2.COLOR_BGR2RGB).astype('f4') / 255)
                w = np.zeros((H, W), 'f4'); m = max(6, int(.12 * (y1 - y0))); w[y0 if y0 == 0 else y0 + m:y1 if y1 == H else y1 - m, x0 if x0 == 0 else x0 + m:x1 if x1 == W else x1 - m] = 1
                w = cv2.GaussianBlur(w, (0, 0), m / 3) if tam else w * 0 + 1; n = np.zeros((H, W), 'f4'); n[y0:y1, x0:x1] = near[..., 3] / 255.; al = al * (1 - w) + n * w if tam else n
                if tam:                                        # keep only what hangs together with him
                    c, lab = cv2.connectedComponents((al > .5).astype('u1')); hx, hy = int(a['yuz'][0] + a['yuz'][2] / 2), int(a['yuz'][1] + a['yuz'][3] / 2); keep = cv2.dilate((lab == lab[hy, hx]).astype('u1'), np.ones((25, 25), 'u1')); al = al * keep if lab[hy, hx] else al
                rgb[y0:y1, x0:x1] = near[..., :3]; p = f"{klasor}/kesik-{a['d']}-{int(tam)}.png"; cv2.imwrite(p, np.dstack([rgb, (al.clip(0, 1) * 255).astype('u1')]), [cv2.IMWRITE_PNG_COMPRESSION, 1]); out = dict(kesik=p, kafa=r.kafa)
        s.hafiza[key] = (out, r.neden); return s.hafiza[key]
    def govde(s, a):
        """every person in the photo as a mask, once per photo"""
        from kesim import Kesici
        if 'govde' not in a:
            with Saat('kesim'): s.k = s.k or Kesici(MODEL, S); a['govde'] = s.k.alfa(cv2.cvtColor(a['im'], cv2.COLOR_BGR2RGB).astype('f4') / 255) > .5
        return a['govde']
    def ortasi(s, a, y, tepe=None):
        """where the middle of the card should lie on his face, so that he as a whole (head AND body) stands in the middle (Derin, 26 Dec: Bellingham's head was in the middle, his body leaned out to the right). -> cx for stand(), None = already fine"""
        M = s.govde(a); H, W = M.shape; x, yy, w, h = a['yuz']; hx = x + w / 2; k, t, _ = dur_klasik(W, H, a['yuz'], y, tepe); ht = tepe if tepe is not None else yy - .35 * h; l = y['cx'] - hx * k; ust = t - ht * k
        y0, y1 = int(max(0, ht)), int(min(H, (905 - ust) / k)); x0, x1 = int(max(0, -l / k)), int(min(W, (1080 - l) / k))
        if y1 - y0 < 20 or x1 - x0 < 20: return None
        P = M[y0:y1, x0:x1].astype('u1'); P = cv2.resize(P, (max(8, int((x1 - x0) * k / 4)), max(8, int((y1 - y0) * k / 4))), interpolation=cv2.INTER_NEAREST); n, L = cv2.connectedComponents(P)
        i = L[min(P.shape[0] - 1, max(0, int((yy + h / 2 - y0) * k / 4))), min(P.shape[1] - 1, max(0, int((hx - x0) * k / 4)))]
        if not i: return None
        kol = (L == i).sum(0); orta = (kol * np.arange(len(kol))).sum() / max(1, kol.sum()) * 4 + max(0., l)      # his middle on the card
        f = y['cx'] - orta; d = (.9 if y.get('bos') else .62) * f + (.6 * (abs(f) - 150) * (1 if f > 0 else -1) if abs(f) > 150 else 0); d = max(-150., min(210., d));      # a man who leans far out goes further (Bruno Fernandes bent forward: "hala biraz daha sagda", 26 Dec); to the left less, our logo stands there. A photo without words has nothing to make room for: there his body counts almost fully (Maguire, 26 Dec)
        d = min(d, -l) if d > 0 else max(d, 1080 - W * k - l) if d < 0 else 0      # never past the edge of the photo, never bigger for it
        a['kayik'] = round(orta + (d if abs(d) >= 14 else 0) - y['cx'])          # what is left after the move: measured, not judged by eye
        return round(y['cx'] + d, 1) if abs(d) >= 14 else None
    def logoda(s, a, yer):
        """share of our logo's place (card x 50-154, y 48-153) that lies on his body. yer = left, top, width of the photo on the card"""
        from kesim import Kesici
        H, W = s.govde(a).shape; k = yer[2] / W; x0, x1, y0, y1 = [int(round(v)) for v in ((50 - yer[0]) / k, (154 - yer[0]) / k, (48 - yer[1]) / k, (153 - yer[1]) / k)]; p = a['govde'][max(0, y0):max(0, min(H, y1)), max(0, x0):max(0, min(W, x1))]
        return float(p.sum()) / max(1, (x1 - x0) * (y1 - y0))
    def tepe(s, a):
        from kesim import Kesici
        if 'tepe' not in a:
            with Saat('kesim'): s.k = s.k or Kesici(MODEL, S); a['tepe'] = s.k.kafa_ustu(a['im'], a['yuz'])
        return a['tepe']

def foto_yaz(a, klasor, kesik=None, tepe=None):
    """measured photo -> the photo object of sablon.mjs"""
    p = f"{klasor}/foto-{a['d']}.jpg"; H, W = a['im'].shape[:2]
    if not os.path.exists(p): cv2.imwrite(p, a['im'], [1, 95])
    f = dict(dosya=p, w=W, h=H, yuz=[round(v, 1) for v in a['yuz']] if a['yuz'] else [W / 2 - 100, H * .3, 200, 260])
    if a.get('yuzler'): f['yuzler'] = a['yuzler']; f['orta'] = a['orta']; f['hepsi'] = a.get('hepsi') or a['yuzler']
    if a.get('kafa'): f['kafa'] = a['kafa']
    if a.get('insan') is not None: f['insan'] = p[:-4] + '-insan.png'; cv2.imwrite(f['insan'], a['insan'])
    if kesik:
        f['kesik'] = kesik['kesik']; z = p[:-4] + '-zemin.jpg'
        if kesik.get('kafa'): f['kafa_ust'] = kesik['kafa'][1]; f['kafa_x'] = round(a['yuz'][0] + a['yuz'][2] / 2, 1)
        from zemin import ground; ground(p, kesik['kesik'], z); f['zemin'] = z
    elif tepe is not None: f['kafa_ust'] = tepe
    return f

_RENK = {}
def renk(slug):
    """the club's own colour, darkened: tint of the photo behind its crest"""
    if slug not in _RENK:
        im = cv2.imread(f'{KOK}/kart/arma/{slug}.png', -1); _RENK[slug] = None
        if im is not None and im.ndim == 3 and im.shape[2] == 4:
            P = im[im[..., 3] > 200][:, :3]; H = cv2.cvtColor(P[None], cv2.COLOR_BGR2HSV)[0].astype(int); ok = (H[:, 1] > 90) & (H[:, 2] > 60)
            if ok.mean() > .08 and len(P) > 1: h = np.bincount(H[ok, 0], weights=H[ok, 1] * H[ok, 2] / 255., minlength=180); h = np.convolve(np.r_[h[-4:], h, h[:4]], np.ones(9), 'valid'); q = np.uint8([[[int(h.argmax()), 225, 132]]]); b, g, r = map(int, cv2.cvtColor(q, cv2.COLOR_HSV2BGR)[0, 0]); _RENK[slug] = '#%02x%02x%02x' % (r, g, b); near = np.abs((H[:, 0] - int(h.argmax()) + 90) % 180 - 90) < 12; _RENK[slug] = GRI if (near & ok).mean() > .72 and not os.path.exists(f'{KOK}/kart/arma/{slug}-beyaz.png') else _RENK[slug]   # a crest of one colour would drown in its own colour: Liverpool stands there in white (kart/beyaz.py), others get grey-blue ground
    return _RENK[slug]
def insanlar(kes, im, yuzler=()):
    """everybody who matters in a photo with several people, whole bodies: the table may not stand on them. And how far each main head reaches to both sides, hair included"""
    from kesim import Kesici
    with Saat('kesim'): kes.k = kes.k or Kesici(MODEL, S); H, W = im.shape[:2]; m = (kes.k.alfa(cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype('f4') / 255) > .4).astype('u1') * 255; B = kes.k.insanlar(im)
    kafa = []
    for x, y, w, h in yuzler:
        o, a, b = int(x + w / 2), int(x), int(x + w)
        for r in range(max(0, int(y - .3 * h)), min(H - 1, int(y + .6 * h)), max(1, int(h / 20))):
            if m[r, min(W - 1, o)]:
                i = j = min(W - 1, o)
                while i > max(0, x - .9 * w) and m[r, i - 1]: i -= 1
                while j < min(W - 1, x + 1.9 * w) and m[r, j + 1]: j += 1
                a, b = min(a, i), max(b, j)
        kafa.append([a, b])
    for x, y, w, h in B:
        if h >= .45 * max(b[3] for b in B): cv2.rectangle(m, (int(x + .12 * w), int(y + .04 * h)), (int(x + .88 * w), int(y + h)), 255, -1)
    return cv2.dilate(m, np.ones((9, 9), 'u1')), kafa
def ciz(isler, klasor):
    """[(name, spec)] -> {name: warnings}; html by node, picture by one Chrome"""
    json.dump(dict(isler), open(klasor + '/isler.json', 'w'))
    with Saat('cizim'): r = subprocess.run(['node', KOK + '/kart/kutu.mjs', klasor + '/isler.json', klasor], capture_output=True, text=True, timeout=90)
    out = {}
    for l in r.stdout.splitlines():
        if l.startswith('{'): j = json.loads(l); out[j['ad']] = j['uyari']; olcu[j['ad']] = {k: j[k] for k in ('yuvarlak', 'arma', 'orta', 'tabloYer', 'yaziIzi', 'golge', 'anafoto') if j.get(k)}
    if not out: say('cizim hatasi', re.sub(r'\S*/\S*', '[yol]', r.stderr[-300:]))
    return out

def portreler(P, klasor):
    """small faces from our own portrait table, sent with the photo choice: {man: base64}. Head measures lie beside the page. -> {man: photo object}; what can not be read is simply not there"""
    O, M_ = {}, {}
    for p in (KOK + '/kart/portre-yuz.json', KOK + '/../kart/portre-yuz.json'):
        if os.path.exists(p): M_ = json.load(open(p)); break
    for i, (k, b) in enumerate((P or {}).items()):
        try:
            h = base64.b64decode(b); im = cv2.imdecode(np.frombuffer(h, 'u1'), -1); o = M_[k]; H, W = im.shape[:2]; y = f'{klasor}/portre{i}.png'; cv2.imwrite(y, im); boy = (o['cene'] - o['ust']) * W; en = boy * .56
            O[k] = dict(dosya=y, w=W, h=H, yuz=[o['cx'] * W - en / 2, o['ust'] * W + .25 * boy, en, boy * .75])
        except Exception as e: say('portre okunamadi', type(e).__name__)
    return O
def konu_foto(k, klasor, ad='konu-foto'):
    """the ring shows a real photo of THIS story (Weah with his Ballon d'Or), not one from the shelf. k = {u: address, kes: [middle x, middle y, side], all as parts of its width}. The square is never enlarged: the ring is at most 472 px wide"""
    b = indir(k['u']); im = cv2.imdecode(np.frombuffer(b, 'u1'), 1) if b else None
    if im is None: return None, 'konu fotosu inmedi'
    H, W = im.shape[:2]; cx, cy, en = [v * W for v in k['kes']]; en = min(en, W, H); x = int(min(max(0, cx - en / 2), W - en)); y = int(min(max(0, cy - en / 2), H - en)); q = im[y:y + int(en), x:x + int(en)]
    if q.shape[0] < 480: return None, f'konu fotosu kucuk {q.shape[0]}'
    p = f'{klasor}/{ad}.jpg'; cv2.imwrite(p, cv2.resize(q, (960, 960), interpolation=cv2.INTER_AREA) if q.shape[0] > 960 else q, [1, 95]); return p, ''

olcu = {}
def cizdir(q, ad, klasor):
    """draws the card; when only the place is the trouble, once more with the man on the other side or on a neutral ground"""
    u = ciz([(ad, q)], klasor).get(ad, 'CIZILMEDI')
    for sart, deg in (('YUVARLAK YERI YOK|ARMA YERI YOK|ARMA KAPALI|COK SOLDA', dict(yan='sol')), ('ARMA SILIK', dict(beyaz=1) if q.get('klasik') else dict(tint=GRI))):
        if 'beyaz' in deg and q.get('beyaz') == 1: deg = dict(beyaz=0)      # the white crest is lost on this ground: the crest in its own colours (Derin, 26 Dec: Balde, Liverpool must be red)
        if u and re.search(sart, u): ad2 = ad + list(deg)[0]; u2 = ciz([(ad2, {**q, **deg})], klasor).get(ad2, 'CIZILMEDI'); ad, u = (ad2, u2) if not u2 else (ad, u)
    return ad, u
def calis(J, klasor):
    import foto; kisi, neden, kim = J.get('kisi') or [], {}, None
    with Saat('kimlik'): kim = Kimlik(kisi)
    K = J['kart']; A = []; tur = J.get('tur', 1)
    if J.get('klasik'): K = [k if k['t'] == 'deger' else {**k, 'klasik': True} for k in K]   # Hazard's price card stays exactly as it was
    ilk = K[0]; eski = bool(ilk.get('klasik')); ikili_ = next((k for k in K if k.get('two') is not None), ilk)
    def ayikla(B, L, i, yer):
        with Saat('olcum'): R = [olc(b, i, kim, J.get('yasak') or [], yer, bool(ikili_.get('body')), eski) if b else (None, 'inmedi') for b in B]
        iyi = []
        for (a, n), p in sorted(((r, p) for r, p in zip(R, L)), key=lambda x: -(x[0][0]['puan'] if x[0][0] else -999)):
            if not a and p.get('gol') and duz_yer is not None:      # the goal itself, but no room for the ring or the crest beside him: it can still go out as a clean photo
                a, n2 = olc(bayt[p['u']], i, kim, J.get('yasak') or [], duz_yer, False, eski) if p['u'] in bayt else (None, n)
                if a: a['duz'] = True
            if not a: neden[n] = neden.get(n, 0) + 1; continue
            if any(ayni_foto(a['d'], b['d'], 8) for b in iyi): neden['ayni foto'] = neden.get('ayni foto', 0) + 1; continue
            a['p'] = p; iyi.append(a)
        return iyi
    for i, L in enumerate(J['foto']):
        L = L[:72 if tur > 1 else 36]
        with Saat('indir'): B = hepsini_indir([p['u'] for p in L], tur > 1)
        yer = yer_sec(ilk) if not i else klasik_yer(ikili_, True) if eski else 'daire'; say(f'kisi {i}: {len(L)} adres, {sum(b is not None for b in B)} indi', json.dumps(inmeyen))
        bayt = {p['u']: b for p, b in zip(L, B) if b}; tk = next((k for k in K if k['t'] == 'temiz'), None); duz_yer = yer_sec(tk) if eski and not i and tk and ilk['t'] in ('halka', 'arma') and isinstance(yer, Yer) else None
        iyi = ayikla(B, L, i, yer); cok = eski and not i and ilk['t'] == 'halka' and ilk.get('uc') is not None and isinstance(yer, Yer)   # several players of one story
        if cok and not net_once(iyi):                          # he stands on the right of his photos: there is room for the ring on his left, and he need not be blown up (Maguire, 29 Dec)
            sol = Yer(yer, cx=1080 - yer['cx']); iyi2 = net_once(ayikla(B, L, i, sol))
            for a in iyi2: a['yan'] = 'sol'
            if iyi2: iyi, yer = iyi2, sol
            say('yuvarlak solda', len(iyi2))
        if eski and not i and isinstance(yer, Yer) and not (cok and tur < 3):            # no photo has room for the first card: measure the same photos for the next ones, down to the plain photo
            for j, k in enumerate(K[1:], 1):
                if iyi: break
                y2 = yer_sec(k)
                if y2 != yer and isinstance(y2, Yer): neden, yer = {}, y2; iyi = ayikla(B, L, i, yer); K = K[j:] if iyi else K; say('yer degisti', k['t'], len(iyi))
        if eski and isinstance(yer, Yer) or yer in ('an', None): iyi = net_once(iyi, neden, 1.3 if tur > 2 and yer in ('an', None) else NET_IYI)   # a crowd or an old cup photo may be a touch softer, but only when two wider searches found none
        if not iyi and cok and tk and tur > 2 and yer != yer_sec(tk):   # several players of one story: two wider searches brought no photo sharp enough beside a ring. The story still goes out, with the plain photo (29 Dec)
            neden, yer = {}, yer_sec(tk); iyi = net_once(ayikla(B, L, i, yer), neden, NET_IYI); K = [tk] if iyi else K; say('yuvarlaksiz', len(iyi))
        if isinstance(yer, Yer): iyi = taninan(iyi, neden)
        n = len(iyi); iyi = sorted(isik_sira(iyi, i > 0), key=lambda a: -a['puan']); neden['yuzu karanlik'] = neden.get('yuzu karanlik', 0) + n - len(iyi)
        iyi.sort(key=lambda a: -a['p'].get('on', 0))                # stable: the wished-for kind first, then by quality
        g = [a for a in iyi if a['p'].get('gol')][:5]; v = {id(a) for a in g}; iyi = g + [a for a in iyi if id(a) not in v] if g else iyi   # photos that point to the goal of today: up to five of them first on the sheet, older ones beside them
        A.append(iyi); say(f'kisi {i}: {len(iyi)} uygun', json.dumps(neden, ensure_ascii=False))
    if not A or not A[0]: return dict(ok=False, neden='uygun foto yok', elenen=neden)
    if J.get('bakis') and J.get('donus'):                      # which photo: kit, mood, watermark, season. One picture per person
        P = [];
        for i, L in enumerate(A):
            if L: y = f'{klasor}/pafta{i}.jpg'; n = pafta(L, y); P.append(dict(kisi=i, n=n, **({'yakin': yakin(L, f'{klasor}/yakin{i}.jpg')} if any(a['yuz'] for a in L[:n]) else {}), jpg=base64.b64encode(open(y, 'rb').read()).decode(), bilgi=[dict(no=j + 1, baslik=(a['p'].get('b') or '')[:110], kim=a['kim'], d=a['d'], net=a.get('net'), **({'gol': a['p']['gol']} if a['p'].get('gol') else {})) for j, a in enumerate(L[:n])]))
        with Saat('bakis'): c = yolla(J['donus'], dict(asama='secim', no=J.get('no'), paftalar=P), 125)   # on a busy hour the choice comes at the third try
        if not c or 'sira' not in c: return dict(ok=False, neden='secim cevabi yok', elenen=neden)
        for n in c.get('gol') or []:
            if 0 < n <= len(A[0]): A[0][n - 1]['bugun'] = True
        A = [[L[n - 1] for n in (c['sira'][i] if i < len(c['sira']) else []) if 0 < n <= len(L)] for i, L in enumerate(A)]; say('secim', [len(x) for x in A])
        if not A[0]: return dict(ok=False, neden='bakis hicbir fotoyu begenmedi', elenen=neden)
    kes, kart, dene = Kes(), [], []; hazir = []; yuzler_ = portreler((c or {}).get('portre') if J.get('bakis') and J.get('donus') else J.get('portre'), klasor)
    for i, s in enumerate(K):                                  # its own photo for the ring; when it does not come: the shelf photo, or this card is left out
        if s.get('konuFoto'):
            p, n = konu_foto(s['konuFoto'], klasor, f'konu-foto{i}'); s = {k: v for k, v in s.items() if k != 'konuFoto'}
            if n: dene.append((s['t'], n))
            if p: s['konu'] = p
            elif not s.get('konu'): continue
        hazir.append(s)
    K = hazir; TEMIZ_ = ('halka', 'arma', 'temiz', 'cift')
    if K and K[0]['t'] in TEMIZ_ and any(a.get('bugun') for a in A[0][:5]): K = [{**k, 'yalnizBugun': True} for k in K if k['t'] in TEMIZ_] + K   # today's goal on every kind of card first, only then an older photo of him
    for si, s in enumerate(K):                                 # best template first; every try is another photo
        if len(kart) >= J.get('adet', 1): break
        iki = s.get('two') is not None
        coklu = s['t'] == 'halka' and s.get('uc') is not None and len(A) > 2      # several players of one story: the ring takes the one with the better photo (Maguire, Shaw, Lisandro, 29 Dec)
        havuz = [x for k in range(3) for L_ in (A[1], A[2]) for x in L_[k:k + 1]] if coklu else A[1][:4] if len(A) > 1 else []
        if iki and not havuz: dene.append((s['t'], 'ikinci kisinin fotosu yok')); continue
        if s['t'] == 'uclu' and (len(A) < 3 or not A[2]): dene.append((s['t'], 'ucuncu kisinin fotosu yok')); continue
        if s['t'] == 'yaris' and any(r.get('portre') and r['portre'] not in yuzler_ for r in s['rows']): dene.append((s['t'], 'kucuk yuz gelmedi')); continue
        yb = s.get('yalnizBugun'); s0 = {k: v for k, v in s.items() if k != 'yalnizBugun'}
        for a in A[0][:5]:
            s = s0
            if yb and not a.get('bugun') or a.get('duz') and s['t'] not in ('temiz', 'cift'): continue
            if s['t'] == 'cift' and (s.get('olay') or s.get('konu')) and a['kim'] not in ('yes', 'maybe'): dene.append((s['t'], 'yuzu taninmadi')); continue   # a police car or a court only beside a face we are sure of
            if len(kart) >= J.get('adet', 1) or time.time() - T0 - max(0, sure.get('bakis', 0) - 12) > J.get('sure', 150) or J.get('her') and any(k['sira'] == si for k in kart): break   # her = one card of each template (tests)
            tekan = bool(s.get('klasik') and s.get('an') and s['t'] in ('temiz', 'cift') and len(a.get('yuzler') or []) == 1 and len(a.get('hepsi') or [0]) == 1)   # a club story whose photo shows one man alone: he is framed like any single man, head and body in the middle (Maguire hung to the right, 26 Dec)
            if tekan: s, a = {k: v for k, v in s.items() if k != 'an'}, {**a, 'yuzler': None, 'hepsi': None}
            q = {**s, **({'yan': a['yan']} if a.get('yan') and iki else {})}; a_ = s.get('crest') or (s.get('lose') or {}).get('crest')
            if not s.get('klasik'): q.setdefault('tint', GRI if s.get('carpi') else renk(a_) if a_ and s['t'] != 'yer' else '#3a0a18' if s['t'] == 'kelimeArka' else None)
            tam = s['t'] in ('arma', 'duello', 'atisma') if s.get('klasik') else s['t'] in TAM; tam = tam or (s['t'] in ('soz', 'soru') and bool(s.get('crest'))); kesik = None; tepe = None
            if s['t'] == 'yer' or not a['yuz'] or a['kim'] == 'yer' and not tekan: pass
            elif tam or s.get('konu') or (iki and s['t'] != 'cift' and s['t'] not in SERIT if s.get('klasik') else s['t'] in KESIK_MAN or iki):
                kesik, n = kes(a, tam, klasor)
                if not kesik: dene.append((s['t'], 'kesim ' + ' '.join(n))); continue
            else:
                t = kes.tepe(a); tepe = t['kafa_ustu']
                if t['kesik']: dene.append((s['t'], 'kafa ustten kesik')); continue
            if s.get('tablo') and a.get('insan') is None: a['insan'], a['kafa'] = insanlar(kes, a['im'], a['yuzler'])
            q['man'] = foto_yaz(a, klasor, kesik, tepe)
            if s['t'] == 'yaris': q['rows'] = [dict(ad=r['ad'], n=r['n'], man=yuzler_[r['portre']] if r.get('portre') else q['man']) for r in s['rows']]   # the leader's face comes from his own big photo, the others from our portraits
            if s.get('klasik') and s['t'] in TEK_ADAM and (s['t'] == 'cift' or not iki and not s.get('crest')) and not s.get('konu') and a['yuz'] and (a['kim'] != 'yer' or tekan) and not a.get('yuzler'):
                a['kayik'] = 0; y_ = yakin_yer(a, klasik_yer(s)); cx = kes.ortasi(a, y_, tepe); q['yer'] = {**({'cx': cx} if cx else {}), **({'face': round(y_['face'], 1)} if y_.get('hedef') else {})}
                if abs(a['kayik']) > KENAR[s['t'] in BOS_KART]: dene.append((s['t'], f"adam kenarda {a['kayik']}")); continue
            if not q.get('tint'): q.pop('tint', None)
            if s.get('klasik') and s.get('carpi') and os.path.exists(f'{KOK}/kart/arma/{a_}-beyaz.png') and (lambda c: c and int(c[1:3], 16) > 1.6 * max(int(c[3:5], 16), int(c[5:7], 16)))(renk(a_)): q['beyaz'] = 1   # a red X on a red crest: the white crest
            elif s.get('carpi') and not s.get('klasik') and os.path.exists(f'{KOK}/kart/arma/{a_}-beyaz.png') and (lambda c: c and int(c[1:3], 16) > 1.6 * max(int(c[3:5], 16), int(c[5:7], 16)))(renk(a_)): q['crest'] = a_ + '-beyaz'   # a red X on a red crest: the white crest
            ucuncu = None
            for ikinci in havuz if iki else [None]:
                if iki:
                    if s['t'] in SERIT:                          # strips: nobody is cut out, every head must be whole
                        L3 = [ikinci] + ([next((x for x in A[2][:5] if not kes.tepe(x)['kesik'] and serit_net([a, ikinci, x]) <= SERIT_NET), None)] if s['t'] == 'uclu' else []); kb = all(x is not None and not kes.tepe(x)['kesik'] for x in L3) and serit_net([a, *L3]) <= SERIT_NET; n = ['kafa ustten kesik ya da yan yana yumusak']; ucuncu = L3[1] if kb and len(L3) > 1 else None
                        if kb: q['two'] = foto_yaz(ikinci, klasor, None, kes.tepe(ikinci)['kafa_ustu']); q['men'] = [q['man'], q['two']] + ([foto_yaz(ucuncu, klasor, None, kes.tepe(ucuncu)['kafa_ustu'])] if ucuncu else [])
                    elif s['t'] == 'cift': ikinci['kayik'] = 0; t2 = kes.tepe(ikinci); kb, n = None if t2['kesik'] else True, ['kafa ustten kesik']; q['two'] = foto_yaz(ikinci, klasor, None, t2['kafa_ustu']); cx2 = None if t2['kesik'] or not ikinci['yuz'] else kes.ortasi(ikinci, yakin_yer(ikinci, klasik_yer(s, True)), t2['kafa_ustu']); q['yer2'] = {**({'cx': cx2} if cx2 else {}), **({'face': round(yakin_yer(ikinci, klasik_yer(s, True))['face'], 1)} if ikinci['yuz'] else {})}; kb, n = (None, [f"adam kenarda {ikinci['kayik']}"]) if kb and abs(ikinci['kayik']) > KENAR[1] else (kb, n)   # in a two-photo post each man stands alone in his photo (Rashford's body hung to the right, 26 Dec)
                    else:
                        kb, n = kes(ikinci, s['t'] in ('duello', 'atisma'), klasor)
                        if kb: q['two'] = foto_yaz(ikinci, klasor, kb)
                    if not kb: dene.append((s['t'], 'yuvarlak kesim ' + ' '.join(n))); continue
                ad, u = cizdir(q, f'kart{len(dene)}-{len(kart)}-{si}', klasor)
                if 'TERS SAC' in u and not kesik and u.count('|') < 2:      # the space above him was filled with his own hair, mirrored: fill it with the empty ground instead
                    kesik, n = kes(a, False, klasor)
                    if kesik: q['man'] = foto_yaz(a, klasor, kesik, tepe); ad, u = cizdir(q, ad + 'z', klasor)
                if not u and a['yuz'] and a['kim'] != 'yer' and s['t'] != 'yer' and olcu.get(ad, {}).get('anafoto'):
                    pay = kes.logoda(a, [float(v) for v in olcu[ad]['anafoto'].split(',')]); u = 'LOGO ADAMDA %.2f' % pay if pay > .015 else u   # no face, hand or arm under our logo
                if not u: break
                dene.append((s['t'], u[:160])); say(s['t'], 'kapi:', re.sub(r'[^\w .:,-]', '', u)[:80])
                if not re.search('YUVARLAK (BOS|KAFA|KAFADA)|KUCUK YUVARLAK|kucuk foto|^2. FOTO', u): u = 'ana'; break   # the main man's photo is the trouble: next main photo
            else: continue
            if u: continue
            def al(n):
                im = cv2.imread(f'{klasor}/{n}.png'); im = cv2.resize(im, (1080, 1350), interpolation=cv2.INTER_AREA) if im.shape[1] != 1080 else im; y = f'{klasor}/{n}.jpg'; cv2.imwrite(y, im, [1, 93]); return y, im
            def eski(n):                                       # the club's photo is the old desk's own file, byte for byte (Derin, 26 Dec); drawn again only if it cannot be had
                b = eski_kulup(s.get('crest'))
                if not b: return al(n)
                y = f'{klasor}/{n}.jpg'; open(y, 'wb').write(b); return y, cv2.imread(y)
            (y, im), ek = al(ad), {}; say(s['t'], 'cizildi')
            if s['t'] == 'cift':                               # one post, two photos. bak = both beside each other, only for the last look
                y2, im2 = eski(ad + '-2') if s.get('crest') and not iki else al(ad + '-2'); b = f'{klasor}/{ad}-bak.jpg'; cv2.imwrite(b, cv2.resize(np.hstack([im, np.full((1350, 24, 3), 255, 'u1'), im2]), None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA), [1, 86]); ek = dict(jpg2=y2, bak=b)
            kart.append(dict(sira=si, t=s['t'], jpg=y, **ek, spec={k: 'haber-foto' if k == 'konu' and '/' in str(v) else v for k, v in s0.items() if k != 'klasik'}, olcu=olcu.get(ad), foto=[dict(u=x['p']['u'], b=x['p'].get('b'), d=x['d'], kim=x['kim']) for x in (a, ikinci, ucuncu) if x]))
    return dict(ok=bool(kart), neden='' if kart else 'hicbir kart kapidan gecmedi', kart=kart, dene=dene, elenen=neden)

def olc_kanit(b, cift, kim, yasak):
    """a proof photo: TWO named men in one picture -> the 4:5 crop with both whole, or why not. The title already names both; here at least one face must be known to us and the other may not be somebody else we know"""
    import foto
    im = foto.open_image(b)
    if im is None: return None, 'acilmadi'
    if min(im.shape[:2]) < 420: return None, 'kucuk'
    if max(im.shape[:2]) > 3000: k = 3000 / max(im.shape[:2]); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    H, W = im.shape[:2]; m = foto.measure(im); d = dhash(im)
    F = [f for f in m['faces'] if 'vec' in f and f['h'] >= 40 and f['score'] >= .6]
    if len(F) < 2: return None, 'iki yuz yok'
    if m['text'] or m['seam'][0] > .62: return None, 'yazi ya da kolaj'
    en = max(f['h'] for f in F); B = [f for f in F if f['h'] >= .45 * en]
    if len(B) < 2: return None, 'iki yuz yok'
    if len(B) > 4: return None, 'kalabalik'
    def ben(i, f): return float((kim.ben[i] @ f['vec']).max()) if len(kim.ben[i]) else 0.
    S = [[ben(i, f) for f in B] for i in cift]; n = len(B)
    (p, q) = max(((x, y) for x in range(n) for y in range(n) if x != y), key=lambda z: S[0][z[0]] + S[1][z[1]] + .1 * (B[z[0]]['h'] + B[z[1]]['h']) / en)
    s0, s1 = S[0][p], S[1][q]
    if max(s0, s1) < TANI: return None, 'ikisi de taninmadi'      # nobody we know: the title alone proves nothing
    for i, f, s in ((cift[0], B[p], s0), (cift[1], B[q], s1)):    # the one we did not recognise: surely another known man?
        o = float((kim.baska[i] @ f['vec']).max()) if len(kim.baska[i]) else 0.
        if s < TANI and o >= OTHER or o > s + .1 and o >= YES: return None, 'baska kisi'
    f, g = B[p], B[q]; uc = [h for h in B if h is not f and h is not g and h['h'] > .8 * min(f['h'], g['h'])]
    if any(h.get('sharp', 1) < .08 for h in (f, g)): return None, 'bulanik'
    x0, x1 = min(h['x'] - .4 * h['w'] for h in (f, g)), max(h['x'] + 1.4 * h['w'] for h in (f, g)); y0, y1 = min(h['y'] - .5 * h['h'] for h in (f, g)), max(h['y'] + h['h'] * 1.3 for h in (f, g))
    if y0 < -.15 * en or x0 < -.3 * en or x1 > W + .3 * en: return None, 'kafa kesik'
    ara = (max(f['x'], g['x']) - min(f['x'] + f['w'], g['x'] + g['w'])) / en      # how far apart they stand, in heads
    ar = .8                                                       # ALWAYS upright 4:5, both photos (Derin, 27 Dec, Buffon: "hepsi dikey olmak zorunda"): X shows two upright photos whole beside each other, a wide or square one pushes the second out of the picture. Two men too far apart for it = another photo
    en_cok = min(H, W / ar); hc = min(en_cok, max((x1 - x0) / .86 / ar, (y1 - y0) / .5, 3.6 * en, 1350 / 1.15))   # as close as the two men allow, never enlarged for nothing
    if x1 - x0 > ar * hc * .99: return None, 'yan yana sigmiyor'
    if y1 - y0 > .72 * hc: return None, 'boylar uymuyor'
    wc = ar * hc; kx = min(max(0, (x0 + x1) / 2 - wc / 2), W - wc); ky = min(max(0, y0 - .08 * hc), H - hc)
    cx = (x0 + x1) / 2
    if abs(cx - kx - wc / 2) > .05 * wc:                          # the two men belong in the middle (Derin, 27 Dec: "bu ortalama isini cok iyi yapman lazim"): the photo ends too early on one side -> closer, or another photo
        wc = 2 * min(cx, W - cx); hc = wc / ar
        if x1 - x0 > wc * .99 or y1 - y0 > .72 * hc or hc < 3 * en: return None, 'ortalanamiyor'
        kx = min(max(0, cx - wc / 2), W - wc); ky = min(max(0, y0 - .08 * hc), H - hc)
    if x0 < kx - .25 * en or x1 > kx + wc + .25 * en: return None, 'yan yana sigmiyor'
    k = 1350 / hc; net = round(k / max(.3, min(1, m['real'])), 2)
    if k > 2: return None, 'kucuk'
    kesik = sum(1 for h in m['faces'] if h['h'] > .5 * en and h['score'] > .75 and (h['x'] < kx < h['x'] + h['w'] or h['x'] < kx + wc < h['x'] + h['w'])); d += iz(im, [f[z] for z in 'xywh'])
    if any(ayni_foto(d, y) for y in yasak): return None, 'daha once kullanildi'
    return dict(im=im, d=d, ar=ar, iki=[[float(h[z]) for z in 'xywh'] for h in (f, g)], en=float(en), yuz=[int(x0), int(y0), int(x1 - x0), int(y1 - y0)], kare=[float(kx), float(ky), float(wc), float(hc)], k=k, net=net, puan=100 + 14 * ((s0 >= TANI) + (s1 >= TANI)) - 12 * len(uc) - 14 * kesik - 18 * max(0, net - .8) - 7 * max(0, ara - 1.5) - 8 * (f['yaw'] + g['yaw']) + 40 * min(.3, en / hc), kim='yes' if min(s0, s1) >= TANI else 'maybe', benzer=[round(s0, 2), round(s1, 2)]), ''

def ortala_cift(a, M):
    """the finished crop: heads WITH their hair, and the bodies, in the middle. The face box alone is not enough: in profile the hair hangs far behind it (Messi and Henry, 27 Dec: 8 % to the left). M = mask of the people. -> what is left, as a part of the width; the crop in a['kare'] is moved, or made closer when the photo ends on one side"""
    H, W = M.shape; kx, ky, wc, hc = a['kare']; U = []
    for x, y, w, h in a['iki']:
        B = M[int(max(0, y - .1 * h)):int(max(1, y + .55 * h))]; dolu = B.mean(0) > .45   # head rows only, the shoulders do not count
        c = int(min(W - 1, max(0, x + w / 2))); s, e = c, c; lim = 1.25 * w
        while s > 0 and c - s < lim and dolu[s - 1]: s -= 1
        while e < W - 1 and e - c < lim and dolu[e + 1]: e += 1
        U.append((min(s, x), max(e, x + w)))
    x0, x1 = min(u[0] for u in U), max(u[1] for u in U); kafa = (x0 + x1) / 2
    G = M[int(min(H - 1, max(y + h for _, y, _, h in a['iki']))):int(ky + hc), int(kx):int(kx + wc)].sum(0).astype('f8'); govde = kx + float((G * np.arange(len(G))).sum() / G.sum()) if G.size and G.sum() > .05 * wc * hc else kafa
    cx = kafa + max(-.06 * wc, min(.06 * wc, .4 * (govde - kafa)))
    en_cok = 2 * min(cx, W - cx)
    if wc > en_cok: orta = ky + .08 * hc; wc = en_cok; hc = wc / a.get('ar', .8); ky = min(max(0, orta - .08 * hc), H - hc)
    kx = min(max(0, cx - wc / 2), W - wc); y0, yb = min(y - .4 * h for _, y, _, h in a['iki']), max(y + 1.15 * h for _, y, _, h in a['iki'])
    if x0 < kx or x1 > kx + wc or yb > ky + hc or y0 < ky - .1 * a['en'] or 1350 / hc > 2.05: return 1.
    a['kare'] = [float(kx), float(ky), float(wc), float(hc)]; a['k'] = 1350 / hc; return round(abs(cx - kx - wc / 2) / wc, 3)

def kanit(J, klasor):
    """one post, two proof photos (Maldini with Maradona, Maldini with Ronaldo): nothing is drawn, nothing is written on them, no logo: only the right crop of two real photos"""
    neden = {}; tur = J.get('tur', 1); A = []
    with Saat('kimlik'): kim = Kimlik(J['kisi'])
    say('yuzler', [len(b) for b in kim.ben])
    for i, L in enumerate(J['foto']):
        with Saat('indir'): B = hepsini_indir([p['u'] for p in L[:48]], tur > 1)
        iyi = []; n0 = {}
        with Saat('olcum'): R = [olc_kanit(b, J['kanit'][i], kim, J.get('yasak') or []) if b else (None, 'inmedi') for b in B]
        for (a, n), p in sorted(((r, p) for r, p in zip(R, L)), key=lambda x: -(x[0][0]['puan'] if x[0][0] else -999)):
            if not a: n0[n] = n0.get(n, 0) + 1; continue
            if a['net'] > 1.4: n0['yumusak'] = n0.get('yumusak', 0) + 1; continue
            if any(ayni_foto(a['d'], b['d'], 8) for b in iyi): n0['ayni foto'] = n0.get('ayni foto', 0) + 1; continue
            a['p'] = p; iyi.append(a)
        A.append(iyi); neden[f'foto{i + 1}'] = n0; say(f'foto {i + 1}: {len(L)} adres, {sum(b is not None for b in B)} indi, {len(iyi)} uygun', json.dumps(n0, ensure_ascii=False))
    if len(A) < 2 or not A[0] or not A[1]: return dict(ok=False, neden='kanit fotosu eksik', elenen=neden)
    if J.get('bakis') and J.get('donus'):
        P = []
        for i, L in enumerate(A): y = f'{klasor}/pafta{i}.jpg'; n = pafta(L, y); P.append(dict(kisi=i, n=n, jpg=base64.b64encode(open(y, 'rb').read()).decode(), bilgi=[dict(no=j + 1, baslik=(a['p'].get('b') or '')[:110], kim=a['kim'], d=a['d'], u=a['p']['u'], net=a.get('net')) for j, a in enumerate(L[:n])]))
        with Saat('bakis'): c = yolla(J['donus'], dict(asama='secim', no=J.get('no'), paftalar=P), 125)
        if not c or 'sira' not in c: return dict(ok=False, neden='secim cevabi yok', elenen=neden)
        A = [[L[n - 1] for n in (c['sira'][i] if i < len(c['sira']) else []) if 0 < n <= len(L)] for i, L in enumerate(A)]; say('secim', [len(x) for x in A])
        if not A[0] or not A[1]: return dict(ok=False, neden='bakis kanit fotosunu begenmedi', elenen=neden)
    from kesim import Kesici
    kes = Kesici(MODEL, S)
    def ortali(L, atla=None):
        for x in L[:4]:
            if atla is not None and ayni_foto(atla['d'], x['d'], 8): continue
            with Saat('kesim'): kay = ortala_cift(x, kes.alfa(cv2.cvtColor(x['im'], cv2.COLOR_BGR2RGB).astype('f4') / 255) > .5)
            say('ortalama', kay, x['kare'])
            if kay <= .03: x['kayik'] = kay; return x
    a = ortali(A[0]); b = ortali(A[1], a) if a else None
    if not a or not b: return dict(ok=False, neden='iki adam ortalanamadi ya da iki foto ayni', elenen=neden)
    def kes_(x, ad):
        kx, ky, wc, hc = x['kare']; k = 1080 / wc; im = x['im'][int(ky):int(np.ceil(ky + hc)), int(kx):int(np.ceil(kx + wc))]; im = cv2.resize(im, (1080, 1350), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LANCZOS4); y = f'{klasor}/{ad}.jpg'; cv2.imwrite(y, im, [1, 94]); return y, im
    (y1, i1), (y2, i2) = kes_(a, 'kanit-1'), kes_(b, 'kanit-2'); i1, i2 = [i if i.shape[0] == 1350 else cv2.copyMakeBorder(i, 75, 75, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in (i1, i2)]; bak = f'{klasor}/kanit-bak.jpg'; cv2.imwrite(bak, cv2.resize(np.hstack([i1, np.full((1350, 24, 3), 255, 'u1'), i2]), None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA), [1, 88])
    return dict(ok=True, neden='', kart=[dict(sira=0, t='kanit', jpg=y1, jpg2=y2, bak=bak, spec=J['kart'][0], foto=[dict(u=x['p']['u'], b=x['p'].get('b'), d=x['d'], kim=x['kim'], net=x['net'], benzer=x['benzer'], kayik=x['kayik']) for x in (a, b)])], elenen=neden)

def meydan(J, klasor):
    """the challenge the desk made by itself: asks for the portraits, draws, one warning = no card"""
    k = J['meydan']; P = J.get('portre') or (yolla(J['donus'], dict(asama='portre', no=J.get('no')), 90) or {}).get('portre') or {}
    if any(a not in P for a in k['portre']): return dict(ok=False, neden='portre gelmedi')
    kok = f'{klasor}/portre'
    for a in k['portre']:
        if not re.fullmatch(r'[a-z0-9-]+/[a-z0-9-]+', a): return dict(ok=False, neden='portre adi')
        os.makedirs(f'{kok}/{a.split("/")[0]}', exist_ok=True); open(f'{kok}/{a}.png', 'wb').write(base64.b64decode(P[a]))
    json.dump(k, open(f'{klasor}/meydan.json', 'w')); d = os.path.dirname(os.path.abspath(__file__)) + '/kart/meydan-ciz.mjs'
    with Saat('ciz'): r = subprocess.run(['node', d, f'{klasor}/meydan.json', klasor], capture_output=True, text=True, timeout=90, env={**os.environ, 'PORTRE': kok})
    try: u = json.loads(r.stdout.strip().split('\n')[-1])['uyari']
    except Exception: u = 'CIZILMEDI'
    if u: return dict(ok=False, neden=('cizim: ' + u)[:200])
    im = cv2.resize(cv2.imread(f'{klasor}/meydan.png'), (1080, 1350), interpolation=cv2.INTER_AREA); y = f'{klasor}/meydan.jpg'; cv2.imwrite(y, im, [1, 94]); return dict(ok=True, neden='', kart=[dict(sira=0, t='meydan', jpg=y)])

def main():
    if len(sys.argv) > 1: J = json.load(open(sys.argv[1]))
    else: J = json.loads(json.load(open(os.environ['GITHUB_EVENT_PATH']))['inputs']['is'])
    klasor = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(); os.makedirs(klasor, exist_ok=True); klasor = os.path.abspath(klasor)
    try: r = meydan(J, klasor) if J.get('meydan') else kanit(J, klasor) if J.get('kanit') else calis(J, klasor)
    except Exception as e: r = dict(ok=False, neden='kutu hatasi ' + type(e).__name__); print(re.sub(r'https?://\S+', '[adres]', traceback.format_exc()))
    r.update(asama='bitti', no=J.get('no'), sure={**sure, 'toplam': round(time.time() - T0, 1)}); say('bitti', r['ok'], r['neden'], json.dumps(r['sure']))
    if J.get('donus'):
        for k in r.get('kart') or []: k.update({a: base64.b64encode(open(k[a], 'rb').read()).decode() for a in ('jpg', 'jpg2', 'bak') if k.get(a)})
        tamam = yolla(J['donus'], r) is not None; sys.stdout.flush(); os._exit(0 if tamam else 1)
    else: json.dump(r, open(klasor + '/sonuc.json', 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__': main()
