# Quote posts (owner, 24 Dec 2026): the speaker on one side, his club's crest large and free beside his head, like the big football accounts. No circle, no box.
# job: { kind: 'crest', photo, pw, crop, head: [ymin, xmin, ymax, xmax] 0-1000 of the photo or null, crest: url, alts: [{photo, pw, crop, head}], resume }
# answer: as circle.py: { ok, x, y, w, h, png (card space 2160x2700, laid over the photo), crop, pick } or { ok: false, why }
import io, base64, re
import numpy as np
from PIL import Image, ImageFilter, ImageChops
import circle as C
W, H = C.W, C.H
BIG, SMALL = 1.0, 0.72                 # the crest's size, as a share of the full size

def full(cr):
    """full size on the card: the same visual weight for a tall crest (Spurs) and a round one (Chelsea)"""
    r = cr.width / cr.height; area = 860 * 860; h = (area / r) ** 0.5; w = h * r
    k = min(1, 940 / w, 1300 / h); return w * k, h * k

def frames(ph, c, hd, M, words=False):
    """frames of 4:5 inside the photo with his head on one side; hd = head box on the photo (x0, y0, x1, y1)"""
    hx, hh = (hd[0] + hd[2]) / 2, hd[3] - hd[1]; out = []; top = min(ph.height, ph.width * 1.25)
    for z in (1.0, 0.92, 0.84, 0.76, 0.68, 0.6, 0.52, 0.45):
        h = top * z; w = h * 0.8
        if w < 860 and z < 1: break
        if not 0.13 <= hh / h <= 0.66: continue
        for side in ('left', 'right'):              # the crest's side
            for t in (0.60, 0.64, 0.68, 0.72, 0.76, 0.56):
                x = hx - (t if side == 'left' else 1 - t) * w
                if x < 0 or x + w > ph.width or hd[0] < x + 0.012 * w or hd[2] > x + 0.988 * w: continue     # his head stays whole
                for up in (0.10, 0.06, 0.15):
                    y = min(max(0, hd[1] - up * h), ph.height - h)
                    if words and (hd[3] - y) / h > 0.635: continue      # the words begin below his chin
                    out.append((side, t, (x, y, x + w, y + h)))
    return out

def spot(m, cr_a, side, head, k, low=0.74):
    """the best place for a crest of this size: beside his head, hardly behind him, never on his face. m: his cut-out, everything in 1/12 card pixels"""
    q = 12; w, h = k[0] / q, k[1] / q; a = np.asarray(cr_a.resize((max(8, round(w)), max(8, round(h))))) > 100; n = a.sum(); sh, sw = m.shape; best = None
    import cv2
    hcy = (head[1] + head[3]) / 2 / q; edge = 95 / q; ah, aw = a.shape
    ys = np.arange(int(edge), int(low * sh - ah), 3); xs = np.arange(int(edge), int(sw - edge - aw), 3)
    if not len(ys) or not len(xs): return None
    F = cv2.matchTemplate(m.astype(np.float32), a.astype(np.float32), cv2.TM_CCORR) / n      # how much of the crest he covers, for every place at once
    ok = (ys + ah <= sh) ; ys = ys[ok]; ok = xs + aw <= sw; xs = xs[ok]
    if not len(ys) or not len(xs): return None
    f = F[np.ix_(ys, xs)]; y, x = ys[:, None], xs[None, :]; cx, cy = x + aw / 2, y + ah / 2
    bad = (f > 0.26) | ((side == 'left') != (cx < sw / 2)) | ((x < C.MARK[2] / q) & (y < (C.MARK[3] + 30) / q))      # owner, 24 Dec 2026: a crest that does not fit goes BEHIND him, it is not made small
    gap = (head[0] / q - x - aw) if side == 'left' else (x - head[2] / q); free = x if side == 'left' else sw - x - aw
    cost = np.maximum(0, f - 0.10) * 6 + f * 1.5 + np.abs(cy - hcy - 0.03 * sh) / sh * 3 + np.maximum(0, np.abs(gap - free) / sw - 0.04) * 0.8
    cost = np.where(bad, 99.0, cost); i = np.unravel_index(int(cost.argmin()), cost.shape)
    return None if cost[i] >= 99 else (float(cost[i]), int(xs[i[1]] * q), int(ys[i[0]] * q), float(f[i]))

def layout(o, cr, notes, words=False):
    ph = C.load(o['photo']); h0 = ph.height; hd = None
    if o.get('long'): ph = C.longer(ph)
    mk = C.cut(ph)
    if isinstance(o.get('head'), list) and len(o['head']) == 4:
        try:
            y0, x0, y1, x1 = [float(v) / 1000 for v in o['head']]; b = (x0 * ph.width, y0 * h0, x1 * ph.width, y1 * h0)
            if b[3] - b[1] > 40 and 0.4 < (b[2] - b[0]) / (b[3] - b[1]) < 1.8 and np.asarray(mk)[int(b[1]):int(b[3]), int(b[0]):int(b[2])].mean() > 90: hd = b
        except (TypeError, ValueError): pass
    if not hd:
        c = o['crop']; k = ph.width / o['pw'] if o.get('pw') else 1; p = C.person(mk, (c['x'] + c['w'] / 2) * k) or C.person(mk)
        if not p: return None, 'no person found'
        f = C.face_box(ph, p)
        if f: x, y, w, h = f; hd = (x - 0.06 * w, y - 0.32 * h, x + 1.06 * w, y + 1.13 * h)
        else: hd = (p['hx'] - 0.38 * p['hh'], p['top'], p['hx'] + 0.38 * p['hh'], p['top'] + p['hh'])
    q = 12; best = None; al = cr.getchannel('A'); fw, fh = full(cr); mask = np.asarray(mk)
    for side, t, b in frames(ph, o['crop'], hd, mk, words):
        s = W / (b[2] - b[0]); head = [(hd[0] - b[0]) * s, (hd[1] - b[1]) * s, (hd[2] - b[0]) * s, (hd[3] - b[1]) * s]
        m = np.asarray(mk.crop(tuple(int(round(v)) for v in b)).resize((W // q, H // q))) > 100
        hh = (head[3] - head[1]) / H
        for k in (1.0, 0.94, 0.88, 0.82, 0.76):
            r = spot(m, al, side, head, (fw * k, fh * k), 0.635 if words else 0.74)
            if not r: continue
            cost = r[0] + (1 - k) * 5 + abs(hh - 0.29) * 2.2 + abs(t - 0.66) * 2 + max(0, 0.03 - head[1] / H) * 8
            if best is None or cost < best[0]: best = (cost, side, b, k, r, head)
            break
    if not best: return None, 'no room beside him for the crest'
    return dict(ph=ph, mk=mk, best=best, size=(fw, fh)), ''

def build(job):
    notes = []; whys = []; L = None
    cr = (Image.open(job['crest']) if not str(job['crest']).startswith('http') else Image.open(io.BytesIO(C.get(job['crest'])))).convert('RGBA'); cr = cr.crop(cr.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox())
    if np.asarray(cr.getchannel('A')).mean() > 250: return dict(ok=False, why='the crest has no transparent ground', notes=notes)
    opts = [job] + [a for a in (job.get('alts') or [])[:3] if isinstance(a, dict) and isinstance(a.get('crop'), dict)]
    if job.get('words') is True: opts += [dict(o, long=True) for o in opts]     # first the photo as it is, then running out into the dark below the words
    for i, o in enumerate(opts):
        try: L, why = layout(o, cr, notes, job.get('words') is True)
        except Exception as e: L, why = None, 'error ' + str(e)[:80]
        if L: pick = i; break
        whys.append('photo %d: %s' % (i, why))
    if not L: return dict(ok=False, why='; '.join(whys)[:200], notes=notes)
    ph = L['ph']; long = opts[pick].get('long'); cost, side, b, k, r, head = L['best']; box = [int(round(v)) for v in b]
    card = ph.crop(tuple(box)).resize((W, H), Image.LANCZOS).convert('RGB'); M = C.cut(card)
    cw, ch = round(L['size'][0] * k), round(L['size'][1] * k); x, y = r[1], r[2]; art = cr.resize((cw, ch), Image.LANCZOS)
    A = Image.new('L', (W, H), 0); A.paste(art.getchannel('A'), (x, y))
    # owner, 24 Dec 2026: "tertemiz logo": never a glow, an outline or a shadow. A one-colour dark crest (Spurs, Juventus) on a dark ground is drawn in white, as the big accounts do
    px = np.asarray(art).astype(float); on = px[..., 3] > 200; mono = np.abs(px[on][:, :3] - np.median(px[on][:, :3], 0)).max(1); ground = np.median(np.asarray(card)[y:y + ch, x:x + cw].reshape(-1, 3).astype(float), 0) @ [0.299, 0.587, 0.114]
    if (mono < 45).mean() > 0.86 and np.median(px[on][:, :3], 0) @ [0.299, 0.587, 0.114] < 90 and ground < 150: white = Image.new('RGBA', art.size, (255, 255, 255, 255)); white.putalpha(art.getchannel('A')); art = white; notes.append('crest in white')
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    top = Image.new('RGBA', (W, H), (0, 0, 0, 0)); top.paste(art, (x, y)); layer = Image.alpha_composite(layer, top)
    # he stays in front of it, hair and all
    D = int((cw ** 2 + ch ** 2) ** 0.5) + 60; MF, CF = C.front(card, M, x + cw / 2, y + ch / 2, D, notes)
    import cv2      # only he himself and the hair right beside him may cover the crest: a sign or lettering behind him never does (it made the crest look see-through)
    wide = cv2.dilate((np.asarray(L['mk'].crop(tuple(box)).resize((W, H))) > 100).astype(np.uint8), np.ones((31, 31), np.uint8))      # the cut-out of the whole photo and the one of this frame must agree that it is him
    solid = ((np.asarray(M) > 200) & (wide > 0)).astype(np.uint8); num, lab, st, _ = cv2.connectedComponentsWithStats(solid); solid = np.isin(lab, [i for i in range(1, num) if st[i, 4] > 0.004 * W * H]).astype(np.uint8)
    far = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5)
    MF = Image.fromarray((np.asarray(MF).astype(np.float32) * np.clip((75 - far) / 40, 0, 1)).astype(np.uint8))
    if CF is None: a = ImageChops.multiply(layer.getchannel('A'), ImageChops.invert(MF))
    else:
        a = ImageChops.multiply(layer.getchannel('A'), MF.point(lambda v: 255 if v < 225 else int(255 * (255 - v) / 30))); layer = Image.composite(CF.convert('RGBA'), layer, MF)
    layer.putalpha(a); bb = a.point(lambda v: 255 if v > 2 else 0).getbbox(); out = layer.crop(bb); buf = io.BytesIO(); out.save(buf, 'PNG', optimize=True)
    o = opts[pick]; kk = o['pw'] / ph.width if o.get('pw') else 1.0; w = int((box[2] - box[0]) * kk); h = int(round(w * 1.25))
    notes.append('photo %d, crest %s, size %.2f, hidden %.2f, head %.2f ' % (pick, side, k, r[3], (head[3] - head[1]) / H))
    if long:
        pick -= len(opts) // 2
        if box[3] > ph.height / 1.45 + 1: return dict(ok=True, full=True, pick=pick, x=0, y=0, w=W, h=H, png=C.finished(card, out, bb[:2]), crop={q: int(round(v)) for q, v in o['crop'].items()}, react='crest ' + side, hidden=round(r[3], 2), notes=notes)
    return dict(ok=True, pick=pick, x=bb[0], y=bb[1], w=bb[2] - bb[0], h=bb[3] - bb[1], png=base64.b64encode(buf.getvalue()).decode(), crop=dict(x=int(box[0] * kk), y=int(box[1] * kk), w=w, h=h), react='crest ' + side, hidden=round(r[3], 2), notes=notes)
