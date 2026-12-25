"""FANALO FC kutu: one card job, start to finish, on a GitHub runner (or this Mac).
   photos -> free filter -> face check -> ONE cheap look (n8n asks Gemini which photo) -> cut -> draw -> layout gate -> finished card back to n8n
   usage: python kutu.py job.json [out folder]      on GitHub the job comes from the event file, never from an env line (public log)
job: { donus: resume url | null, kisi: [{ad, v:[b64 int8 vectors], ref:[picture urls]}], foto: [[{u,b,s}], ...per person], yasak: [dhash], bakis: bool, adet: 2,
       kart: [ {t, man:0, two:1, crest:'arsenal', ...template fields} ... best first ] }
The log holds only counts, template names and reasons: no url, no name (public repo)."""
import base64, concurrent.futures as cf, json, os, re, subprocess, sys, tempfile, time, traceback, urllib.request
import numpy as np, cv2
KOK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, KOK)
MODEL = os.environ.setdefault('FC_MODEL', KOK + '/model'); T0 = time.time(); UA = {'User-Agent': 'FanaloMatchDesk/1.0', 'Accept': 'image/jpeg,image/png,image/webp,*/*'}
SURE, YES, GAP, OTHER, LOW = .50, .42, .05, .50, .30           # face likeness: arsiv/arastirma/foto-yuz (61,621 wrong pairs, none over SURE)
DAIRE = 212                                                    # radius of the circle on the 1080 card
BUYUT = 1.62                                                   # a photo is enlarged at most this much on the 1080 card
KESIK_MAN = {'kiyas', 'duello', 'haber', 'arma', 'kelimeArka', 'rekor', 'ikiAn'}   # templates where something stands behind him
TAM = {'kiyas', 'arma', 'kelimeArka', 'rekor'}                 # ... and the photo behind him is darker or tinted: the whole body is cut
YER = {'kiyas': (540, 325, 232, 0), 'duello': (385, 125, 238, 190), 'haber': (385, 125, 238, 190), 'ikiAn': (385, 125, 238, 190), 'arma': (385, 165, 245, 235), 'kelimeArka': (540, 285, 200, 0), 'rekor': (550, 110, 225, 235), 'liste': (540, 95, 200, 235)}
S = dict(model='birefnet-lite-1024.onnx', ikinci='modnet.onnx', genis_sac_payi=1.3, kapi=dict(gecer_en_cok=.005, ret_en_az=.06, kutu_kat=[.85, 1.17], orta_ret=.03, tek_kutu_ret=.025, top_en_cok=.08), kesimsiz_kafa_ustu=dict(pay=.05))
sure, gunluk = {}, []
def say(*a): gunluk.append(' '.join(map(str, a))); print('%5.1f' % (time.time() - T0), *a, flush=True)
class Saat:
    def __init__(s, ad): s.ad = ad
    def __enter__(s): s.t = time.time()
    def __exit__(s, *a): sure[s.ad] = round(sure.get(s.ad, 0) + time.time() - s.t, 1)

inmeyen = {}                                                   # why pictures did not come: {'403': 2, 'buyuk': 1}
def indir(u, en_cok=22e6, sn=9):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=sn) as r:
            b = r.read(int(en_cok) + 1); n = '' if 9000 < len(b) <= en_cok else 'buyuk' if len(b) > en_cok else 'kucuk'
            if n: inmeyen[n] = inmeyen.get(n, 0) + 1; return None
            return b
    except Exception as e: n = str(getattr(e, 'code', '') or type(e).__name__); inmeyen[n] = inmeyen.get(n, 0) + 1; return None
def hepsini_indir(U):
    """all at once; after 6 s ten pictures are enough, after 13 s we go on with what is here"""
    ex = cf.ThreadPoolExecutor(36); F = [ex.submit(indir, u) for u in U]; t = time.time(); al = lambda f: f.result() if f.done() else None
    while not all(f.done() for f in F) and time.time() - t < 13 and not (time.time() - t > 6 and sum(al(f) is not None for f in F) >= 10): time.sleep(.1)
    ex.shutdown(wait=False, cancel_futures=True); return [al(f) for f in F]
def dhash(im):
    g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (9, 8), interpolation=cv2.INTER_AREA).astype(int); return '%016x' % int(''.join('1' if x else '0' for x in (g[:, 1:] > g[:, :-1]).flatten()), 2)
fark = lambda a, b: bin(int(a, 16) ^ int(b, 16)).count('1')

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
            r = [b for j, b in enumerate(s.ben) if j != i and len(b)]; s.baska.append(np.vstack([o] + r) if r else o)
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
        hi = max(min(drop, ht * k), 46) if drop else top; lo = min(top, hi) if drop else top; t = min(hi, max(lo, 1352 - (h - ht) * k))
        if (h - ht) * k + t >= 1352 or k * 1.01 > son: return k, t, (h - ht) * k + t
        k *= 1.01
def olc(b, i, kim, yasak, yer):
    """one downloaded photo -> measured candidate or the reason it fell"""
    import foto
    im = foto.open_image(b)
    if im is None: return None, 'acilmadi'
    if min(im.shape[:2]) < 420: return None, 'kucuk'
    if max(im.shape[:2]) > 2600: k = 2600 / max(im.shape[:2]); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    H, W = im.shape[:2]; d = dhash(im)
    if any(fark(d, y) <= 6 for y in yasak): return None, 'daha once kullanildi'
    m = foto.measure(im)
    if yer in ('an', 'tablo'):                                            # a moment, not one man (the cup being lifted): the main faces together, above the words
        F = [f for f in m['faces'] if f['h'] >= .5 * max(g['h'] for g in m['faces'])] if m['faces'] else []; k = max(1080 / W, 1350 / H)
        if not F: return None, 'yuz yok'
        if m['text'] or m['seam'][0] > .62: return None, 'ustunde yazi'
        if k > 1.8: return None, 'kucuk'                       # an old scan may be a little softer than a photo of today
        s, best = 1080 / k, None                               # s = how much width the card shows: slide the frame to where the most main faces are whole and none is cut by the edge
        for q in np.linspace(0, max(0, W - s), 49):
            ic = [f for f in F if q + .2 * f['w'] <= f['x'] and f['x'] + 1.2 * f['w'] <= q + s]; kes_ = [f for f in F if f not in ic and f['x'] + f['w'] > q and f['x'] < q + s]
            if ic: g = np.average([f['x'] + f['w'] / 2 for f in ic], weights=[f['h'] for f in ic]); n = sum(f['h'] for f in ic) - 1.3 * sum(f['h'] for f in kes_) - .4 * max(f['h'] for f in ic) * abs(g - q - s / 2) / (s / 2); best = max(best or (-1e9,), (n, float(q), len(kes_)), key=lambda z: z[0])
        if not best: return None, 'yuzler kenarda'
        q, kesik_ = best[1], best[2]; F = [f for f in F if q <= f['x'] and f['x'] + f['w'] <= q + s]; y0, y1 = min(f['y'] for f in F), max(f['y'] + f['h'] for f in F); x0, x1 = min(f['x'] for f in F), max(f['x'] + f['w'] for f in F); orta = q + s / 2
        if y1 * k - (H * k - 1350) > 940: return None, 'yuzler yazinin altinda'
        l, t = min(0, max(1080 - W * k, 540 - orta * k)), min(0, max(1350 - H * k, (350 if yer == 'tablo' else 470) - (y0 + y1) / 2 * k))   # same sum as yer in sablon.mjs
        if any(l + (f['x'] - .15 * f['w']) * k < 158 and l + (f['x'] + 1.15 * f['w']) * k > 48 and t + (f['y'] - .5 * f['h']) * k < 156 and t + (f['y'] + f['h']) * k > 46 for f in m['faces']): return None, 'logonun altinda kafa'
        if yer == 'tablo' and all(any(l + (f['x'] + f['w']) * k > a and l + f['x'] * k < a + 500 and t + (f['y'] + f['h']) * k > 590 for f in F) for a in (40, 540)): return None, 'tablonun altinda yuz'   # left and right both taken; the page itself picks the better side
        return dict(im=im, d=d, yuzler=[[int(f[q]) for q in 'xywh'] for f in F], yuz=[int(x0), int(y0), int(x1 - x0), int(y1 - y0)], orta=round(orta, 1), puan=60 + 6 * min(6, len(F)) + 10 * min(1, W / 2000) - 20 * kesik_, k=k, kim='yer'), ''
    if yer is None:                                            # a place, not a man: a wide clean picture
        if any(f['h'] > .16 * H for f in m['faces']) or m['text'] or m['seam'][0] > .62 or m['flat'] > .5: return None, 'yer fotosu degil'
        k = max(1080 / W, 1350 / H); return (None, 'kucuk') if k > BUYUT else (dict(im=im, d=d, yuz=None, puan=60 + 10 * min(1, W / 2000), k=k, kim='yer'), '')
    if not m['faces']: return None, 'yuz yok'
    kim_ne, j = kim.sor(m['faces'], i)
    if kim_ne == 'wrong': return None, 'baska kisi'
    j = m['main'] if j is None else j; f = m['faces'][j]; yuz = [f['x'], f['y'], f['w'], f['h']]
    if m['seam'][0] > .62: return None, 'kolaj'
    if m['flat'] > .55 and yer != 'daire': return None, 'duz zemin'   # in the circle he is cut out: what stood behind him is not seen
    if m['text']: return None, 'ustunde yazi'
    if f['y'] < .12 * f['h'] or f['x'] < -.04 * f['w'] or f['x'] + f['w'] > W + .04 * f['w']: return None, 'kafa kesik'
    if f.get('sharp', 1) < .10: return None, 'bulanik'
    if yer == 'daire':                                         # same sum as circle() in motor.mjs: head width .62 r, the body must reach the bottom of the ring
        k0 = .62 * DAIRE / yuz[2]; az = 2.33 * DAIRE / max(1, H - (yuz[1] - .35 * yuz[3])); k = max(k0, az); need = k / max(.3, f.get('real', 1) if f['h'] > 90 else m['real'])
        if az > 1.5 * k0: return None, 'altta foto kalmiyor'
        if k > BUYUT: return None, 'kucuk'
        if need > 2.4: return None, 'buyutulmus kucuk foto'
        if any(g is not f and g['h'] > .5 * f['h'] and abs(g['x'] + g['w'] / 2 - yuz[0] - yuz[2] / 2) * k < DAIRE and g['score'] > .75 for g in m['faces']): return None, 'ikinci yuz'
        return dict(im=im, d=d, yuz=yuz, puan=100 - 22 * max(0, need - 1) - 16 * min(1, f['yaw']) + 8 * min(1, f.get('sharp', 0) / .6) + dict(yes=14, maybe=0).get(kim_ne, -8), k=k, t=0, kim=kim_ne), ''
    cx, top, face, drop = yer; k, t, end = dur(W, H, yuz, cx, top, face, drop); need = k / max(.3, f.get('real', 1) if f['h'] > 90 else m['real'])
    if k > BUYUT: return None, 'kucuk'
    if need > 2.4: return None, 'buyutulmus kucuk foto'
    if end < 1000: return None, 'altta foto kalmiyor'
    L, R = -(yuz[0] + yuz[2] / 2) * k + cx, 0; o = [g for g in m['faces'] if g is not f and g['h'] > .55 * f['h'] and 0 < (g['x'] + g['w'] / 2) * k + L < 1080 and g['score'] > .75 and g.get('sharp', 0) > .1]
    if o: return None, 'ikinci yuz'
    p = 100 - 45 * max(0, k * f['w'] / face - 1) - 22 * max(0, need - 1) - 16 * min(1, f['yaw']) + 8 * min(1, f.get('sharp', 0) / .6) - max(0, 1352 - end) * .06 + dict(yes=14, maybe=0).get(kim_ne, -8)
    return dict(im=im, d=d, yuz=yuz, puan=p, k=k, t=t, kim=kim_ne), ''

# ---- one picture with numbered choices: one cheap look instead of fifteen
def pafta(A, yol):
    n = min(8, len(A)); hu = []
    for i, a in enumerate(A[:n]):
        im, H, W = a['im'], *a['im'].shape[:2]
        if a['yuz']: k = 384 / 1080 * a['k']; hx = a['yuz'][0] + a['yuz'][2] / 2; x0 = min(max(0, hx - 192 / k), max(0, W - 384 / k)); y0 = min(max(0, a['yuz'][1] - .6 * a['yuz'][3]), max(0, H - 480 / k))
        else: k = max(384 / W, 480 / H); x0, y0 = (W - 384 / k) / 2, (H - 480 / k) / 2
        c = cv2.warpAffine(im, np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]]), (384, 480), flags=cv2.INTER_AREA); cv2.rectangle(c, (0, 0), (58, 50), (0, 0, 0), -1); cv2.putText(c, str(i + 1), (12, 38), 0, 1.2, (0, 255, 255), 3); hu.append(c)
    while len(hu) % 4: hu.append(np.zeros((480, 384, 3), 'u1'))
    g = np.vstack([np.hstack(hu[i:i + 4]) for i in range(0, len(hu), 4)]); cv2.imwrite(yol, g, [1, 84]); return n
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
    if a.get('yuzler'): f['yuzler'] = a['yuzler']; f['orta'] = a['orta']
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
            if ok.mean() > .08 and len(P) > 1: h = np.bincount(H[ok, 0], weights=H[ok, 1] * H[ok, 2] / 255., minlength=180); h = np.convolve(np.r_[h[-4:], h, h[:4]], np.ones(9), 'valid'); q = np.uint8([[[int(h.argmax()), 225, 132]]]); b, g, r = map(int, cv2.cvtColor(q, cv2.COLOR_HSV2BGR)[0, 0]); _RENK[slug] = '#%02x%02x%02x' % (r, g, b); near = np.abs((H[:, 0] - int(h.argmax()) + 90) % 180 - 90) < 12; _RENK[slug] = '#1c1c2c' if (near & ok).mean() > .72 else _RENK[slug]   # a crest of one colour would drown in its own colour (Liverpool): the photo goes grey-blue instead
    return _RENK[slug]
def ciz(isler, klasor):
    """[(name, spec)] -> {name: warnings}; html by node, picture by one Chrome"""
    json.dump(dict(isler), open(klasor + '/isler.json', 'w'))
    with Saat('cizim'): r = subprocess.run(['node', KOK + '/kart/kutu.mjs', klasor + '/isler.json', klasor], capture_output=True, text=True, timeout=90)
    out = {}
    for l in r.stdout.splitlines():
        if l.startswith('{'): j = json.loads(l); out[j['ad']] = j['uyari']
    if not out: say('cizim hatasi', re.sub(r'\S*/\S*', '[yol]', r.stderr[-300:]))
    return out

def calis(J, klasor):
    import foto; kisi, neden, kim = J.get('kisi') or [], {}, None
    with Saat('kimlik'): kim = Kimlik(kisi)
    K = J['kart']; ilk = K[0]; A = []
    for i, L in enumerate(J['foto']):
        with Saat('indir'): B = hepsini_indir([p['u'] for p in L[:36]])
        yer = 'tablo' if ilk.get('an') and ilk.get('tablo') else 'an' if ilk.get('an') else None if ilk['t'] == 'yer' else (385, 130, 238, 190) if ilk['t'] == 'soz' and (ilk.get('two') is not None or ilk.get('crest')) else YER.get(ilk['t'], (540, 120, 215, 235)); say(f'kisi {i}: {len(L)} adres, {sum(b is not None for b in B)} indi', json.dumps(inmeyen))
        with Saat('olcum'): R = [olc(b, i, kim, J.get('yasak') or [], 'daire' if i else yer) if b else (None, 'inmedi') for b in B]
        iyi = []
        for (a, n), p in sorted(((r, p) for r, p in zip(R, L)), key=lambda x: -(x[0][0]['puan'] if x[0][0] else -999)):
            if not a: neden[n] = neden.get(n, 0) + 1; continue
            if any(fark(a['d'], b['d']) <= 8 for b in iyi): neden['ayni foto'] = neden.get('ayni foto', 0) + 1; continue
            a['p'] = p; iyi.append(a)
        iyi.sort(key=lambda a: -a['p'].get('on', 0))                # stable: the wished-for kind first, then by quality
        A.append(iyi); say(f'kisi {i}: {len(iyi)} uygun', json.dumps(neden, ensure_ascii=False))
    if not A or not A[0]: return dict(ok=False, neden='uygun foto yok', elenen=neden)
    if J.get('bakis') and J.get('donus'):                      # which photo: kit, mood, watermark, season. One picture per person
        P = [];
        for i, L in enumerate(A):
            if L: y = f'{klasor}/pafta{i}.jpg'; n = pafta(L, y); P.append(dict(kisi=i, n=n, jpg=base64.b64encode(open(y, 'rb').read()).decode(), bilgi=[dict(no=j + 1, baslik=(a['p'].get('b') or '')[:110], kim=a['kim'], d=a['d']) for j, a in enumerate(L[:n])]))
        with Saat('bakis'): c = yolla(J['donus'], dict(asama='secim', no=J.get('no'), paftalar=P))
        if not c or 'sira' not in c: return dict(ok=False, neden='secim cevabi yok', elenen=neden)
        A = [[L[n - 1] for n in (c['sira'][i] if i < len(c['sira']) else []) if 0 < n <= len(L)] for i, L in enumerate(A)]; say('secim', [len(x) for x in A])
        if not A[0]: return dict(ok=False, neden='bakis hicbir fotoyu begenmedi', elenen=neden)
    kes, kart, dene = Kes(), [], []
    for si, s in enumerate(K):                                 # best template first; every try is another photo
        if len(kart) >= J.get('adet', 1): break
        iki = s.get('two') is not None
        if iki and (len(A) < 2 or not A[1]): dene.append((s['t'], 'ikinci kisinin fotosu yok')); continue
        for a in A[0][:3]:
            if len(kart) >= J.get('adet', 1) or time.time() - T0 > J.get('sure', 150): break
            q = {**s}; a_ = s.get('crest') or (s.get('lose') or {}).get('crest'); q.setdefault('tint', renk(a_) if a_ and s['t'] != 'yer' else '#3a0a18' if s['t'] == 'kelimeArka' else None); tam = s['t'] in TAM or (s['t'] == 'soz' and bool(s.get('crest'))); kesik = None; tepe = None
            if s['t'] == 'yer': pass
            elif s['t'] in KESIK_MAN or iki or tam:
                kesik, n = kes(a, tam, klasor)
                if not kesik: dene.append((s['t'], 'kesim ' + ' '.join(n))); continue
            else:
                t = kes.tepe(a); tepe = t['kafa_ustu']
                if t['kesik']: dene.append((s['t'], 'kafa ustten kesik')); continue
            q['man'] = foto_yaz(a, klasor, kesik, tepe); ikinci = None
            if iki:
                for b in A[1][:3]:
                    kb, n = kes(b, False, klasor)
                    if kb: ikinci = b; q['two'] = foto_yaz(b, klasor, kb); break
                    dene.append((s['t'], 'yuvarlak kesim ' + ' '.join(n)))
                if not ikinci: break
            if not q.get('tint'): q.pop('tint', None)
            ad = f'kart{len(dene)}-{len(kart)}-{si}'; u = ciz([(ad, q)], klasor).get(ad, 'CIZILMEDI')
            if u: dene.append((s['t'], u[:160])); say(s['t'], 'kapi:', re.sub(r'[^\w .:,-]', '', u)[:80]); continue
            im = cv2.imread(f'{klasor}/{ad}.png'); im = cv2.resize(im, (1080, 1350), interpolation=cv2.INTER_AREA) if im.shape[1] != 1080 else im; y = f'{klasor}/{ad}.jpg'; cv2.imwrite(y, im, [1, 93]); say(s['t'], 'cizildi')
            kart.append(dict(sira=si, t=s['t'], jpg=y, spec=s, foto=[dict(u=x['p']['u'], b=x['p'].get('b'), d=x['d'], kim=x['kim']) for x in (a, ikinci) if x]))
    return dict(ok=bool(kart), neden='' if kart else 'hicbir kart kapidan gecmedi', kart=kart, dene=dene, elenen=neden)

def main():
    if len(sys.argv) > 1: J = json.load(open(sys.argv[1]))
    else: J = json.loads(json.load(open(os.environ['GITHUB_EVENT_PATH']))['inputs']['is'])
    klasor = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(); os.makedirs(klasor, exist_ok=True); klasor = os.path.abspath(klasor)
    try: r = calis(J, klasor)
    except Exception as e: r = dict(ok=False, neden='kutu hatasi ' + type(e).__name__); print(re.sub(r'https?://\S+', '[adres]', traceback.format_exc()))
    r.update(asama='bitti', no=J.get('no'), sure={**sure, 'toplam': round(time.time() - T0, 1)}); say('bitti', r['ok'], r['neden'], json.dumps(r['sure']))
    if J.get('donus'):
        for k in r.get('kart') or []: k['jpg'] = base64.b64encode(open(k['jpg'], 'rb').read()).decode()
        tamam = yolla(J['donus'], r) is not None; sys.stdout.flush(); os._exit(0 if tamam else 1)
    else: json.dump(r, open(klasor + '/sonuc.json', 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__': main()
