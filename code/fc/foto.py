"""Free photo pre-filter. No network, no AI cost: OpenCV only (YuNet face finder, SFace face vector, plain image maths).
   measure(bytes_or_path) -> dict of numbers;  judge(measures, slot, person) -> (keep, score, reasons)
   It only throws away what can be measured. What it cannot know (mood, kit of this season, story) stays for the paid look.
"""
import os, sys
import numpy as np, cv2
KOK = os.path.dirname(os.path.abspath(__file__))
M = os.environ.get('FC_MODEL', KOK + '/model') + '/'
_det = cv2.FaceDetectorYN.create(M + 'face_detection_yunet_2023mar.onnx', '', (320, 320), .6, .3, 50)
_rec = cv2.FaceRecognizerSF.create(M + 'face_recognition_sface_2021dec.onnx', '')

def open_image(x):
    b = np.frombuffer(x, 'u1') if isinstance(x, (bytes, bytearray)) else np.fromfile(x, 'u1')
    a = cv2.imdecode(b, cv2.IMREAD_UNCHANGED)
    if a is None: return None
    if a.dtype != np.uint8: a = (a / 257).astype('u1')
    if a.ndim == 2: a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGR)
    if a.shape[2] == 4: k = a[..., 3:].astype('f4') / 255; a = (a[..., :3] * k + 200 * (1 - k)).astype('u1')
    return a[..., :3]

def find_faces(im, side=1600, vec=True):
    """[{x,y,w,h, score, yaw, vec}] biggest first. yaw: 0 = looks at the camera, about 1 = full profile (nose against the eyes)."""
    h, w = im.shape[:2]; s = min(1, side / max(h, w)); a = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else im
    _det.setInputSize((a.shape[1], a.shape[0])); _, F = _det.detect(a); o = []
    for f in F if F is not None else []:
        e1, e2, no = f[4:6], f[6:8], f[8:10]; mid = (e1 + e2) / 2; d = np.linalg.norm(e2 - e1); ax = (e2 - e1) / (d + 1e-6)
        yaw = abs(float(np.dot(no - mid, ax))) / max(d / 2, f[3] * .12)
        r = dict(x=float(f[0] / s), y=float(f[1] / s), w=float(f[2] / s), h=float(f[3] / s), score=float(f[14]), yaw=round(min(yaw, 2), 2), goz=[[float(v / s) for v in e1], [float(v / s) for v in e2]])
        if vec and f[3] >= 28: v = _rec.feature(_rec.alignCrop(a, f)).flatten().astype('f4'); r['vec'] = v / np.linalg.norm(v)
        o.append(r)
    return sorted(o, key=lambda r: -r['h'])

_goz = None
def gozler(im, f):
    """(more closed eye, more open eye), 0 = shut, 1 = open. Model: open-closed-eye-0001, Intel Open Model Zoo, 46 KB, Apache 2.0. None: model not here"""
    global _goz
    p = M + 'open-closed-eye.onnx'
    if not os.path.exists(p) or 'goz' not in f: return None
    if _goz is None: import onnxruntime as ort; _goz = ort.InferenceSession(p, providers=['CPUExecutionProvider'])
    a, b = f['goz']; r = max(.32 * float(np.hypot(a[0] - b[0], a[1] - b[1])), .13 * f['h']); o = []
    for e in (a, b):
        c = cv2.resize(cv2.getRectSubPix(im, (max(4, int(2 * r)),) * 2, tuple(e)), (32, 32), interpolation=cv2.INTER_AREA); o.append(float(np.ravel(_goz.run(None, {_goz.get_inputs()[0].name: ((c.astype('f4') - 127) / 255).transpose(2, 0, 1)[None]})[0])[1]))
    return min(o), max(o)

def head_of(f):   # hair above the face box: median 0.24 of its height, 75% 0.29, 95% 0.38; sides 0.15 of its width (517 portraits, head_test.py)
    return dict(x0=f['x'] - .15 * f['w'], x1=f['x'] + 1.15 * f['w'], y0=f['y'] - .29 * f['h'], y1=f['y'] + f['h'])

def main_face(m):   # the named man when the face check found him, else the biggest SHARP face that is well inside the photo (a blurred fan is not the subject)
    def v(f):
        cut = max(0, -f['x']) + max(0, f['x'] + f['w'] - m['w']) + max(0, -f['y']); return f['h'] * f['score'] ** 4 * min(1, f.get('sharp', 0) / .3) * (1 - min(.9, 3 * cut / f['w']))
    return max(range(len(m['faces'])), key=lambda i: v(m['faces'][i])) if m['faces'] else None

def crop(im, x0, y0, x1, y1):
    H, W = im.shape[:2]; return im[int(max(0, y0)):int(min(H, y1)), int(max(0, x0)):int(min(W, x1))]

def lap(g): return float(cv2.Laplacian(g, cv2.CV_32F, ksize=3).var())

def true_scale(g):
    """How much of the picture's size is real? Shrink, blow up again, see what is lost against the picture's own contrast.
       Returns the smallest share (0.3..1) that keeps the picture: 0.5 = an enlarged picture, half the size says the same."""
    g = g.astype('f4'); sd = g.std() + 1e-3; h, w = g.shape; last = 1.
    for k in (.85, .7, .6, .5, .4, .3):
        b = cv2.resize(cv2.resize(g, (max(8, int(w * k)), max(8, int(h * k))), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_CUBIC)
        if float(np.sqrt(((g - b) ** 2).mean())) / sd > .035: return last
        last = k
    return last

def seams(im):
    """A straight cut through the whole picture (two photos side by side, a band or a frame): share of the line that jumps."""
    s = 640 / max(im.shape[:2]); a = cv2.GaussianBlur(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), (3, 3), 0).astype('i2'); best = 0, '', 0
    for ax, nm in ((1, 'vertical'), (0, 'horizontal')):
        n = a.shape[ax]; d = np.abs(np.take(a, range(2, n), ax) - np.take(a, range(0, n - 2), ax)).max(2)        # jump over two pixels
        r = (d > 26).mean(1 - ax)
        lo, hi = int(.03 * n), int(.97 * n); k = lo + int(np.argmax(r[lo:hi])); near = np.median(r[max(0, k - 12):k + 13])
        if r[k] - near > best[0]: best = float(r[k] - near), nm, k / n
    return best

def flat_edges(im):
    """Share of the picture's border that is one flat colour (a frame, a bar, a studio card, a cut-out on white)."""
    s = 480 / max(im.shape[:2]); a = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype('f4'); h, w = a.shape[:2]; m = max(4, int(.03 * min(h, w))); t = 0; n = 0
    for st in (a[:m], a[-m:], a[:, :m].swapaxes(0, 1), a[:, -m:].swapaxes(0, 1)):
        L = st.shape[1]; q = 24
        for i in range(0, L - q, q): t += float(st[:, i:i + q].std((0, 1)).max()) < 1.6; n += 1
    return t / max(1, n)

_txt = None
def texts(im, main=None):
    """Letters laid over the picture afterwards (titles, watermarks). Text on shirts and boards is found as well; only flat, crisp letters away from
       the man's chest count. Model: PP-OCRv3 detector from the OpenCV zoo, 2.4 MB, Apache 2.0. Returns [(x0,y0,x1,y1)] in the photo."""
    global _txt
    p = M + 'text_detection_en_ppocrv3_2023may.onnx'
    if not os.path.exists(p): return None
    if _txt is None:
        _txt = cv2.dnn.TextDetectionModel_DB(cv2.dnn.readNet(p)); _txt.setBinaryThreshold(.3).setPolygonThreshold(.6).setMaxCandidates(100).setUnclipRatio(2.0)
        _txt.setInputParams(1 / 255, (736, 736), (122.67891434, 116.66876762, 104.00698793))
    H, W = im.shape[:2]; k = 736 / max(H, W); a = np.zeros((736, 736, 3), 'u1'); b = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); a[:b.shape[0], :b.shape[1]] = b[:736, :736]
    Q, C = _txt.detect(a); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); o = []
    for q in Q:
        x0, y0 = (np.min(q, 0) / k).astype(int); x1, y1 = (np.max(q, 0) / k).astype(int); x0, y0 = max(0, x0), max(0, y0); p = g[y0:y1, x0:x1]
        if min(p.shape) < 10 or (x1 - x0) < 1.2 * (y1 - y0): continue
        if main is not None:                                   # the man's own shirt
            f = main; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if abs(cx - f['x'] - f['w'] / 2) < 1.9 * f['w'] and cy > f['y'] + f['h'] * .9: continue
        t, bw = cv2.threshold(p, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU); fl = 99
        for mk in (bw, 255 - bw):
            e = cv2.erode(mk, np.ones((3, 3), 'u1')); n = int((e > 0).sum()); share = n / e.size
            if .03 < share < .6: fl = min(fl, float(np.percentile(p[e > 0], 80) - np.percentile(p[e > 0], 20)))
        if fl <= 5: o.append((int(x0), int(y0), int(x1), int(y1)))
    return o

def measure(x, vec=True):
    im = open_image(x) if not isinstance(x, np.ndarray) else x
    if im is None: return dict(ok=False, why='not a picture')
    H, W = im.shape[:2]; F = find_faces(im, vec=vec); m = dict(ok=True, w=W, h=H, faces=F, seam=seams(im), flat=round(flat_edges(im), 3))
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); c = g[int(.1 * H):int(.9 * H), int(.1 * W):int(.9 * W)]
    m['real'] = true_scale(c if max(c.shape) < 1400 else c[c.shape[0] // 2 - 500:c.shape[0] // 2 + 500, c.shape[1] // 2 - 600:c.shape[1] // 2 + 600])
    for f in F[:6]:
        p = crop(g, f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h'])
        if min(p.shape) < 20: f['sharp'] = 0; f['real'] = 0; continue
        f['real'] = true_scale(p); q = cv2.resize(p, (112, 144), interpolation=cv2.INTER_AREA if p.shape[0] > 144 else cv2.INTER_CUBIC); f['sharp'] = round(lap(q) / (q.std() ** 2 + 60), 3); f['light'] = round(float(p.mean()), 0); f['parlak'] = round(float(np.percentile(p, 92)), 0); a, b = float(p[:, :p.shape[1] // 2].mean()), float(p[:, p.shape[1] // 2:].mean()); f['denge'] = round(min(a, b) / max(a, b, 1), 2)
    m['main'] = main_face(m); m['text'] = texts(im, F[m['main']] if m['main'] is not None else None)
    return m

SLOTS = {   # w, h of the picture's place on the card; head = share of the slot height the head should have (min, best, max); solo = one man only
    'full':   dict(w=1080, h=1350, head=(.13, .24, .42), solo=True),      # stat, quote, milestone card: one photo fills the card
    'half':   dict(w=1080, h=1350, head=(.13, .26, .45), solo=True),      # two pictures side by side, each 4:5
    'band':   dict(w=1080, h=675,  head=(.24, .42, .62), solo=True),      # two photos one above the other
    'circle': dict(w=460,  h=460,  head=(.34, .55, .80), solo=True),      # round picture, head comes out at the top
    'scene':  dict(w=1080, h=1350, head=(.05, .15, .42), solo=False)}     # a moment with several people

def fit(m, f, slot):
    """The best window of the slot's shape around this head: how big the head gets, how much the photo must be enlarged, what is cut."""
    s = SLOTS[slot]; h = head_of(f); hh = h['y1'] - h['y0']; ar = s['w'] / s['h']; W, H = m['w'], m['h']
    ch = min(H, W / ar, hh / s['head'][1]); ch = max(ch, min(H, W / ar, hh / s['head'][2])); cw = ch * ar           # crop height for the best head size, never outside the photo
    cx = (h['x0'] + h['x1']) / 2; x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, h['y0'] - .12 * ch), H - ch)
    return dict(crop=[round(x0), round(y0), round(x0 + cw), round(y0 + ch)], head=round(hh / ch, 3), up=round(s['w'] / cw, 2),
                off=round(abs(cx - (x0 + cw / 2)) / cw, 3), top=round((h['y0'] - y0) / ch, 3))

def judge(m, slot='full', main=None):
    """main = index of the face that is the named man (face check), else the biggest one. -> keep, score 0..100, reasons"""
    if not m.get('ok'): return False, 0, ['not a picture']
    s, R = SLOTS[slot], []
    if not m['faces']: return False, 0, ['no face']
    f = m['faces'][m['main'] if main is None else main]; k = fit(m, f, slot); need = k['up'] / max(.3, f.get('real', 1) if f['h'] > 90 else m['real'])   # an enlarged small picture counts with its true size
    if m['seam'][0] > .62: R.append('collage or band: %s cut at %.2f' % (m['seam'][1], m['seam'][2]))
    if m['flat'] > .55: R.append('flat frame or cut-out')
    if k['up'] > 1.6: R.append('too small: x%.2f' % k['up'])
    elif need > 2.4: R.append('blown-up small picture: x%.2f' % need)
    if k['head'] < s['head'][0]: R.append('head too small: %.2f' % k['head'])
    if k['head'] > s['head'][2] * 1.12: R.append('head too big: %.2f' % k['head'])
    if head_of(f)['y0'] < -.10 * f['h']: R.append('head cut at the top')
    if f['x'] < -.04 * f['w'] or f['x'] + f['w'] > m['w'] + .04 * f['w']: R.append('head cut at the side')
    if k['off'] > .27: R.append('head at the edge')
    if f.get('sharp', 1) < .10: R.append('soft face: %.2f' % f['sharp'])
    if s['solo']:
        x0, y0, x1, y1 = k['crop']; o = [g for g in m['faces'] if g is not f and g['h'] > .55 * f['h'] and x0 < g['x'] + g['w'] / 2 < x1 and y0 < g['y'] + g['h'] / 2 < y1 and g['score'] > .75 and g.get('sharp', 0) > .1]
        if o: R.append('%d more big face(s) in the frame' % len(o))
    if m.get('text'): R.append('text laid over: %d' % len(m['text']))
    best = s['head'][1]; score = 100 - 60 * min(1, abs(k['head'] - best) / best) - 25 * max(0, need - 1) - 18 * min(1, f['yaw']) - 40 * k['off'] + 10 * min(1, f.get('sharp', 0) / .6) - 15 * len(R)
    return not R, round(max(0, min(100, score)), 1), R

if __name__ == '__main__':
    slot = sys.argv[1]
    for p in sys.argv[2:]:
        m = measure(p, False); ok, sc, why = judge(m, slot)
        f = m['faces'][m['main']] if m.get('faces') else None
        print('%-4s %5.1f %-46s %sx%s real %.2f faces %d' % ('KEEP' if ok else 'drop', sc, '/'.join(p.split('/')[-2:])[-46:], m.get('w'), m.get('h'), m.get('real', 0), len(m.get('faces', []))), ('face %d px sharp %.2f real %.2f yaw %.2f' % (f['h'], f.get('sharp', 0), f.get('real', 0), f['yaw']) if f else ''), 'seam %.2f flat %.2f' % (m['seam'][0], m['flat']), why)
