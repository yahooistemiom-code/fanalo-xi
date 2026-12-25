"""Cut one man's head and shoulders out of a photo, with hair, and say whether the cut is clean.

    from kesim import Cutter
    c = Cutter('model')                     # folder with the four model files, see modeller.json
    r = c.cut(cv2.imread('photo.jpg'), face=(x, y, w, h))   # face box in photo pixels; None = biggest face
    if r.ok: r.rgba, r.box, r.scale         # r.rgba covers photo area r.box, enlarged r.scale times
    else:    r.why                          # list of reasons: try the next photo

    best, tried = c.first_clean([(photo1, face1), (photo2, face2), ...])

Needs only onnxruntime, opencv-python-headless and numpy. No rembg, no pymatting, no numba, no network.
Main model  : BiRefNet_lite (MIT), own ONNX export with the native DeformConv operator.
Second look : MODNet (Apache-2.0), a different network; where the two disagree near the head the cut is not trusted.
Faces       : YuNet (MIT), finds a second face inside his cut-out.
People      : YOLOX-tiny (Apache-2.0), finds a second man whose face does not show.
Limits were chosen on 50 hand-checked photos and tried on other photos afterwards (see arastirma/kesim-model.md)."""
import os, time
from dataclasses import dataclass, field
import cv2, numpy as np, onnxruntime as ort

MAIN, SECOND, FACES, PEOPLE = 'birefnet-lite-1024.onnx', 'modnet.onnx', 'face_detection_yunet_2023mar.onnx', 'yolox_tiny.onnx'
LIMIT = dict(disagree=.028, face_hole=.12, top=.12, side=.25, second_face=.80, second_body=.03)
MEAN, STD = np.float32([.485, .456, .406]), np.float32([.229, .224, .225])


@dataclass
class Cut:
    rgba: np.ndarray; box: tuple; scale: float; head: tuple; ok: bool = False
    why: list = field(default_factory=list); num: dict = field(default_factory=dict)


def _session(path, threads):
    o = ort.SessionOptions(); o.intra_op_num_threads = threads
    o.enable_cpu_mem_arena = False; o.enable_mem_pattern = False      # gives the memory back after every photo
    return ort.InferenceSession(path, o, providers=['CPUExecutionProvider'])


def head_box(face):
    """face box -> (middle x, top of the hair, height of the whole head)"""
    x, y, w, h = face
    return x + w / 2, y - .40 * h, 1.42 * h


def edge_colours(rgb, a, r=90):
    """the man's own colours along the soft edge, so no light or dark rim is left on a new background
    (blur fusion, Forte 2021: two passes; replaces pymatting's estimate_foreground_ml)"""
    a3 = a[..., None]
    def one(F, B, r):
        k = (r, r); ba = cv2.blur(a, k)[..., None]; bF = cv2.blur(F * a3, k) / (ba + 1e-5); bB = cv2.blur(B * (1 - a3), k) / ((1 - ba) + 1e-5)
        return np.clip(bF + a3 * (rgb - a3 * bF - (1 - a3) * bB), 0, 1), np.clip(bB, 0, 1)
    F, B = one(rgb, rgb, r)
    return one(F, B, 6)[0]


def _core(shape, head):
    hx, top, hh = head; yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    return ((xx - hx) / (.22 * hh)) ** 2 + ((yy - top - .55 * hh) / (.32 * hh)) ** 2 < 1


def only_him(a, head):
    """drop everything that does not hang on this face. Above the chin the link must be above the chin too:
    another man touching his shoulder does not count as his hair."""
    hx, top, hh = head; k = 240 / hh; s = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); H = (hx * k, top * k, 240.)
    m = cv2.morphologyEx((s > .5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); core = _core(m.shape, H); chin = int(np.clip(H[1] + .98 * 240, 1, m.shape[0]))
    def his(mm, core):
        n, lb = cv2.connectedComponents(mm); ids = np.bincount(lb[core], minlength=n); ids[0] = 0
        return lb == ids.argmax() if ids.any() else np.zeros(mm.shape, bool)
    keep = his(m, core); up = his(m[:chin], core[:chin]); keep[:chin] = up
    drop = m.astype(bool) & ~keep                                         # solid things that are not him
    if not drop.any(): return a, 0.
    near = cv2.dilate(keep.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))); far = cv2.dilate(drop.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    dk, dd = cv2.distanceTransform(1 - keep.astype(np.uint8), cv2.DIST_L2, 3), cv2.distanceTransform(1 - drop.astype(np.uint8), cv2.DIST_L2, 3)
    w = np.where((near > 0) & (dk <= dd), 1., np.where(far > 0, 0., 1.)).astype(np.float32); w = cv2.GaussianBlur(w, (0, 0), 1.2)
    w[drop] = np.minimum(w[drop], .0)
    return a * np.clip(cv2.resize(w, a.shape[1::-1], interpolation=cv2.INTER_LINEAR), 0, 1), float(drop[:chin].sum() / 240 ** 2)


def disagree(a, b, head):
    """share of a head-sized square where two independent cut-outs differ clearly, around head and hair"""
    hx, top, hh = head; k = 240 / hh; a, b = [cv2.resize(v, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for v in (a, b)]; hx, top, hh = hx * k, top * k, 240.
    y0, y1, x0, x1 = [int(max(0, v)) for v in (top - .45 * hh, top + .95 * hh, hx - 1.15 * hh, hx + 1.15 * hh)]
    p, q = [cv2.GaussianBlur(v[y0:y1, x0:x1], (0, 0), 2.9) for v in (a, b)]
    return float((np.abs(p - q) > .35).sum() / hh ** 2)


class Cutter:
    def __init__(self, folder='model', threads=None, main=MAIN):
        f = lambda n: os.path.join(folder, n); th = threads or min(4, os.cpu_count() or 2)
        self.main, self.second = _session(f(main), th), _session(f(SECOND), th); self.size = self.main.get_inputs()[0].shape[-1]
        self.det = cv2.FaceDetectorYN.create(f(FACES), '', (320, 320), .6, .3, 50); self.body = _session(f(PEOPLE), th)

    def faces(self, bgr, side=1280):
        h, w = bgr.shape[:2]; s = min(1, side / max(h, w)); b = cv2.resize(bgr, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else bgr
        self.det.setInputSize(b.shape[1::-1]); F = self.det.detect(b)[1]
        return sorted([([float(v / s) for v in f[:4]], float(f[14])) for f in (F if F is not None else [])], key=lambda f: -f[0][3])

    def people(self, bgr, least=.40):
        """[x, y, w, h, score] of everybody in the picture (YOLOX, plain numpy decoding)"""
        S = self.body.get_inputs()[0]; n = S.shape[-1]; h, w = bgr.shape[:2]; r = min(n / h, n / w); p = np.full((n, n, 3), 114, np.uint8)
        q = cv2.resize(bgr, (int(w * r), int(h * r)), interpolation=cv2.INTER_AREA); p[:q.shape[0], :q.shape[1]] = q
        y = self.body.run(None, {S.name: p.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]; G, E = [], []
        for st in (8, 16, 32):
            m = n // st; xv, yv = np.meshgrid(np.arange(m), np.arange(m)); G.append(np.stack((xv, yv), 2).reshape(-1, 2)); E.append(np.full((m * m, 1), st))
        G, E = np.concatenate(G), np.concatenate(E); wh = np.exp(y[:, 2:4]) * E; sc = y[:, 4] * y[:, 5]; k = sc > least
        b = np.concatenate([(y[:, :2] + G) * E - wh / 2, wh], 1)[k] / r; sc = sc[k]
        return [[*map(float, b[i]), float(sc[i])] for i in np.array(cv2.dnn.NMSBoxes(b.tolist(), sc.tolist(), least, .6)).flatten()] if len(b) else []

    def alpha(self, rgb):
        x = ((cv2.resize(rgb, (self.size,) * 2, interpolation=cv2.INTER_AREA if max(rgb.shape) > self.size else cv2.INTER_CUBIC) - MEAN) / STD).transpose(2, 0, 1)[None]
        return np.clip(cv2.resize(self.main.run(None, {self.main.get_inputs()[0].name: x})[0][0, 0], rgb.shape[1::-1], interpolation=cv2.INTER_CUBIC), 0, 1)

    def alpha2(self, rgb, short=512):
        h, w = rgb.shape[:2]; k = short / min(h, w); s = [max(32, int(round(v * k / 32)) * 32) for v in (w, h)]
        x = (cv2.resize(rgb, s, interpolation=cv2.INTER_AREA) * 2 - 1).transpose(2, 0, 1)[None]
        return cv2.resize(self.second.run(None, {self.second.get_inputs()[0].name: x})[0][0, 0], (w, h), interpolation=cv2.INTER_LINEAR)

    def cut(self, bgr, face=None, room=1.0, longest=1600, colours=True):
        """room > 1 takes a wider crop (big afro, raised arms)."""
        t0 = time.time()
        if face is None:
            F = self.faces(bgr)
            if not F: return Cut(None, None, 1, None, False, ['no_face'])
            face = F[0][0]
        PH, PW = bgr.shape[:2]; hx, top, hh = head_box(face); cy = top + hh / 2
        x0, y0, x1, y1 = [int(v) for v in (max(0, hx - 1.7 * hh * room), max(0, cy - 1.5 * hh * room), min(PW, hx + 1.7 * hh * room), min(PH, cy + 1.9 * hh * room))]
        c = bgr[y0:y1, x0:x1]; s = max(1., 1024 / max(c.shape[:2])); s = min(s, longest / max(c.shape[:2]))
        if s != 1: c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA)
        rgb = c[..., ::-1].astype(np.float32) / 255; head = ((hx - x0) * s, (top - y0) * s, hh * s)
        t1 = time.time(); raw = self.alpha(rgb); t2 = time.time()
        looks = [self.alpha2(rgb), self.alpha2(rgb, 640), self.alpha2(rgb[:, ::-1])[:, ::-1]]; t3 = time.time()   # one look is moody, the mean of three is steady
        a, stray = only_him(raw, head); N = dict(head_px=round(hh), stray=round(stray, 3)); why = []
        N['disagree'] = round(float(np.mean([disagree(a, only_him(b, head)[0], head) for b in looks])), 4); core = _core(a.shape, head); N['face_hole'] = round(float((a[core] < .92).mean()), 3)
        hx, top, hh = head; H, W = a.shape; solid = a > .5; N['second_face'] = N['second_body'] = 0.
        for (fx, fy, fw, fh), sc in self.faces(c, 960):                    # another face inside his own cut-out
            X, Y = fx + fw / 2, fy + fh / 2
            if (abs(X - hx) < .5 * hh and abs(Y - top - .6 * hh) < .6 * hh) or not (0 <= X < W and 0 <= Y < H): continue
            if solid[int(Y), int(X)] and abs(X - hx) < 1.6 * hh: N['second_face'] = max(N['second_face'], round(sc, 2))
        yy, xx = np.mgrid[0:H, 0:W]; around = (((xx - hx) / (.50 * hh)) ** 2 + ((yy - top - .55 * hh) / (.60 * hh)) ** 2 > 1) & (np.abs(xx - hx) < 1.6 * hh) & (yy < top + .98 * hh)
        for x, y, w, h, sc in self.people(c):                             # somebody else beside his head who stayed in the cut-out
            if x < hx < x + w and y < top + .55 * hh < y + h: continue
            z = np.zeros((H, W), bool); z[int(max(0, y)):int(max(0, y + h)), int(max(0, x)):int(max(0, x + w))] = True; z &= around; n = z.sum() / hh ** 2
            if n > .01 and (z & solid).sum() / hh ** 2 / n > .40: N['second_body'] = max(N['second_body'], round(float((z & solid).sum() / hh ** 2), 3))
        band = slice(max(0, int(hx - .7 * hh)), int(hx + .7 * hh))
        N['top'] = round(float(solid[:3, band].any(0).sum() / hh), 3) if y0 == 0 else 0.          # hair sawn off by the top of the photo
        gap = {0: hx if x0 == 0 else 9 * hh, W - 3: W - hx if x1 == PW else 9 * hh}; rows = slice(int(max(0, top)), int(max(1, top + .98 * hh)))
        N['side'] = round(max(float(solid[rows, k:k + 3].any(1).sum() / hh) if g < .6 * hh else 0. for k, g in gap.items()), 3)   # face sawn off by the side of the photo
        if N['disagree'] > LIMIT['disagree']: why.append('models_disagree')
        if N['second_face'] >= LIMIT['second_face'] or N['second_body'] > LIMIT['second_body']: why.append('second_person')
        if N['face_hole'] > LIMIT['face_hole']: why.append('hole_in_face')
        if N['top'] > LIMIT['top']: why.append('head_cut_by_photo_top')
        if N['side'] > LIMIT['side']: why.append('head_cut_by_photo_side')
        t4 = time.time(); col = edge_colours(rgb, a) if colours else rgb
        rgba = np.dstack([col[..., ::-1], a]); rgba = (np.clip(rgba, 0, 1) * 255 + .5).astype(np.uint8); t5 = time.time()
        N['ms'] = dict(faces=round((t1 - t0) * 1e3), main=round((t2 - t1) * 1e3), second=round((t3 - t2) * 1e3), checks=round((t4 - t3) * 1e3), colours=round((t5 - t4) * 1e3))
        return Cut(rgba, (x0, y0, x1, y1), s, head, not why, why, N)

    def first_clean(self, photos, most=4):
        tried = []
        for bgr, face in photos[:most]:
            r = self.cut(bgr, face); tried.append((r.why, r.num))
            if r.ok: return r, tried
        return None, tried


if __name__ == '__main__':
    import sys, json
    c = Cutter(os.environ.get('KESIM_MODEL', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'model')))
    for p in sys.argv[1:]:
        r = c.cut(cv2.imread(p)); print(os.path.basename(p), 'OK' if r.ok else 'NO ' + ','.join(r.why), json.dumps(r.num))
        if r.rgba is not None and os.environ.get('OUT'): cv2.imwrite(os.path.join(os.environ['OUT'], os.path.splitext(os.path.basename(p))[0] + '.png'), r.rgba)
