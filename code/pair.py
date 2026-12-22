# Two stacked photos for the Fanalo "duel" card (runs on the GitHub runner beside circle.py, nothing is stored).
# job: { kind: 'pair', a: {src, sw, cx, top, hh}, b: {src, sw, cx, top, hh}, resume }
#   src = photo url, sw = the width n8n saw, cx / top / hh = head centre x, head top y, head height in that photo's pixels
# answer: { ok: true, jpg: base64 JPEG 2160x2700, sides: [number side of the top half, of the bottom half], notes } or { ok: false, why }
# Rules (a card that breaks one is not made): both photos large enough (never enlarged more than 2.6x), each photo covers its half,
# the number never sits on the player, the lower player's head crosses the line but not his arms, and the head must be sharp.
# Top half: player A sharp, head on the left, a dark side on the right for his number.
# Bottom half: player B cut out and sharp on the right in front of his own blurred photo; his head crosses the white line.
import io, base64
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from circle import load, cut

W, H, HH = 2160, 2700, 1350
DARK = (9, 10, 20)
LINE = 12                 # white line between the halves
OVER = 240                # how far above the line the lower player may reach
A_HEAD, A_TOP = 0.40 * HH, 0.14 * HH
B_HEAD, B_TOP = 0.34 * HH, -0.08 * HH
CX = {'right': 0.30 * W, 'left': 0.70 * W}     # where the head goes when the number is on that side
MAXS = 2.6                # never enlarge a photo more than this
SHARP = 140               # head sharpness below this is a soft photo (press photos measure 800+, a soft or tiny head under 150)
NUM = {'right': (0.56, 0.95), 'left': (0.05, 0.44)}   # the number block, as shares of the width


def head(p, im):
    k = im.width / float(p.get('sw') or im.width)
    return float(p['cx']) * k, float(p['top']) * k, max(20.0, float(p['hh']) * k)


def mask_of(im):
    k = min(1.0, 1800.0 / max(im.size)); small = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS) if k < 1 else im
    return cut(small).resize(im.size, Image.BILINEAR)


def refine(im, mk, hd, notes, tag):
    """The head position n8n sends comes from a vision model and can sit beside the real head. Look for the face near it
    (frontal and both profiles) and keep only a face that has nothing but hair above it in the cut-out: that is a head, not a badge."""
    try: import cv2
    except Exception: return hd
    try:
        cx, top, hh = hd; R = 2.6 * hh; cy = top + hh / 2
        x0, y0, x1, y1 = int(max(0, cx - R)), int(max(0, cy - R)), int(min(im.width, cx + R)), int(min(im.height, cy + R))
        f = 150.0 / hh; reg = im.crop((x0, y0, x1, y1)); reg = reg.resize((max(1, round(reg.width * f)), max(1, round(reg.height * f))), Image.BILINEAR)
        g = cv2.equalizeHist(np.asarray(reg.convert('L'))); m = np.asarray(mk) > 128; best = None
        for name, flip, low in (('haarcascade_frontalface_alt2.xml', 0, 1.05), ('haarcascade_frontalface_default.xml', 0, 1.05), ('haarcascade_profileface.xml', 0, 0.95), ('haarcascade_profileface.xml', 1, 0.95)):
            gg = np.ascontiguousarray(g[:, ::-1]) if flip else g
            for (x, y, w, h) in cv2.CascadeClassifier(cv2.data.haarcascades + name).detectMultiScale(gg, 1.08, 4, minSize=(50, 50)):
                if flip: x = g.shape[1] - x - w
                X, Y, S = x0 + x / f, y0 + y / f, w / f
                if not (0.4 * hh <= S <= 2.2 * hh): continue
                a, b = int(X + 0.3 * S), int(X + 0.7 * S); col = m[:, a:b].any(1)
                if not m[int(Y + 0.5 * S), int(X + 0.5 * S)]: continue
                t = int(Y + 0.3 * S)
                while t > 0 and col[t - 1]: t -= 1                      # up through the hair to the first empty row
                if Y - t > 0.45 * S: continue                           # too much of him above it: not his head
                # owner, 21 Dec 2026 (Bellingham taken for Mbappe): the vision model knows WHO he is; a face further away belongs to somebody else
                d = np.hypot(X + S / 2 - cx, Y + S / 2 - cy) / hh
                if d > 0.75: continue
                q = S / hh - 1.5 * d
                if best is None or q > best[5]: best = (X + S / 2, float(min(t, Y + 0.1 * S)), S, Y + S * low, 'frontal' in name, q)
        if not best: notes.append(tag + ': no face found, head position as given'); return hd
        ncx, ntop, S, bot, front, _ = best; nhh = max(0.8 * S, bot - ntop)
        nhh = min((1.9 if front else 1.25) * hh, max(0.8 * hh, nhh))                     # the face gives the place; the size stays near the one measured twice by the vision model
        if abs(ncx - cx) > 0.25 * hh or abs(nhh - hh) > 0.2 * hh: notes.append('%s: head moved to the face found (%d px aside, size x%.2f)' % (tag, round(ncx - cx), nhh / hh))
        return ncx, ntop, nhh
    except Exception as e:
        notes.append(tag + ': face check failed (' + str(e)[:60] + ')'); return hd


class Small(Exception): pass


def gap(im, s, ox, oy):
    """share of a half that the photo does not reach"""
    x0, y0, x1, y1 = max(0, ox), max(0, oy), min(W, ox + im.width * s), min(HH, oy + im.height * s)
    return 1 - max(0, x1 - x0) * max(0, y1 - y0) / float(W * HH)


def hole(im, mk, s, ox, oy, sd):
    """like gap(), but an empty strip on the dark number side alone counts little: the background is carried on there, soft and dark.
    Not when he himself touches that edge of his photo: an arm chopped off in mid-air would show"""
    g = gap(im, s, ox, oy)
    if g <= 0.02 or mk is None: return g
    x0, x1, y0, y1 = ox, ox + im.width * s, oy, oy + im.height * s
    if y0 > 0.02 * HH or y1 < 0.98 * HH or (x0 > 0.02 * W if sd == 'right' else x1 < 0.98 * W): return g
    m = np.asarray(mk); e = m[:, -max(2, im.width // 200):] if sd == 'right' else m[:, :max(2, im.width // 200)]
    a, b = int(max(0, -oy / s)), int(min(im.height, (HH - oy) / s))
    if (e[a:b] > 100).any(1).mean() > 0.02: return g
    return g * 0.28


def busy(mk, s, ox, oy, side, rows):
    """share of the number block that the player himself fills"""
    q = 8.0; r = mk.resize((max(1, round(mk.width * s / q)), max(1, round(mk.height * s / q))), Image.BILINEAR)     # an eighth of the size is enough to measure
    o = Image.new('L', (int(W / q), int(HH / q)), 0); o.paste(r, (round(ox / q), round(oy / q))); m = np.asarray(o) > 128; a, b = NUM[side]
    return float(m[int(rows[0] * HH / q):int(rows[1] * HH / q), int(a * W / q):int(b * W / q)].mean())


def tries(im, mk, hd, base_head, t_top, sd, rows, tag):
    """one half, many layouts: the head a little smaller or larger and a little nearer to or further from the number"""
    out, seen = [], set()
    for f in [v / (base_head / HH) for v in ((0.38, 0.34, 0.30, 0.27, 0.43) if tag == 'top' else (0.34, 0.31, 0.28, 0.255, 0.39))]:   # waist-up is as good as a close head, and small photos stay sharp
        for d in (0.0, 0.04, 0.08, -0.04):                                      # + = away from the number
            cx = CX[sd] + (-d if sd == 'right' else d) * W
            try: p = placed(im, hd, base_head * f, cx, t_top, [], tag)
            except Small: continue
            k = tuple(round(v, 2) for v in p)
            if k in seen: continue
            seen.add(k); b = busy(mk, *p, sd, rows) if mk is not None else 0.0; g = hole(im, mk, *p, sd); h = hd[2] * p[0] / HH
            hx = (hd[0] * p[0] + p[1]) / W; off = max(0.0, 0.13 - min(hx, 1 - hx))   # his head stays well inside the frame
            out.append((3 * b + 2 * g + 0.12 * abs(np.log(f)) + abs(d) + 0.6 * max(0.0, p[0] - 2.0) + (5 if b > 0.24 else 0) + (5 if g > 0.12 else 0) + 40 * off, p, b, g, h))
    return sorted(out, key=lambda o: o[0])[:8]


def sharp(im, hd):
    """how crisp the head is in the file itself (variance of the Laplacian on a 160 px copy of the head)"""
    try:
        import cv2
        cx, top, hh = hd; g = im.crop((int(cx - hh * 0.45), int(top), int(cx + hh * 0.45), int(top + hh))).convert('L').resize((144, 160), Image.BILINEAR)
        return float(cv2.Laplacian(np.asarray(g), cv2.CV_64F).var())
    except Exception: return None


def placed(im, hd, t_head, t_cx, t_top, notes, tag):
    """scale and offset that put the head on its spot; the photo is nudged a little if that makes it cover the half"""
    cx, top, hh = hd; s = t_head / hh
    if s > MAXS * 1.35: raise Small('%s photo too small (it would be enlarged x%.1f)' % (tag, s))
    if s > MAXS: notes.append('%s: small photo, player drawn at %.0f%% size to stay sharp' % (tag, MAXS / s * 100)); s = MAXS
    s = max(s, HH / im.height * 0.72)                         # never a thin strip
    def at(s):
        w, h = im.width * s, im.height * s; ox, oy = t_cx - cx * s, t_top - top * s
        nx = min(0.0, max(W - w, ox)) if w >= W else ox
        if abs(nx - ox) <= 0.10 * W: ox = nx
        return s, ox, oy
    r = at(s)
    if gap(im, *r) > 0.10:                                    # a close photo: draw it a little larger so it fills its half
        for k in (1.1, 1.2, 1.3):
            if s * k > MAXS: break
            r2 = at(s * k)
            if gap(im, *r2) <= 0.10: notes.append('%s: drawn %d%% larger to fill its half' % (tag, round((k - 1) * 100))); return r2
    return r


def layer(im, s, ox, oy, top, height, mode='RGB'):
    """the photo drawn into a W x height window whose top is at card row `top`"""
    sz = (max(1, round(im.width * s)), max(1, round(im.height * s)))
    r = im.resize(sz, Image.LANCZOS); out = Image.new(mode, (W, height), 0); out.paste(r, (round(ox), round(oy - top))); return out


def base(im):
    """a soft dark fill for any part of a half that the photo does not reach"""
    k = max(W / im.width, HH / im.height); r = im.resize((round(im.width * k) + 1, round(im.height * k) + 1), Image.BILINEAR)
    x, y = (r.width - W) // 2, (r.height - HH) // 2
    return ImageEnhance.Brightness(r.crop((x, y, x + W, y + HH)).filter(ImageFilter.GaussianBlur(60))).enhance(0.45)


def half(im, s, ox, oy):
    """one half: the photo on its soft fill, with feathered edges where it does not reach the frame"""
    cover = Image.new('L', (im.width, im.height), 255); m = layer(cover, s, ox, oy, 0, HH, 'L')
    out = base(im)
    try:                                                      # the photo's own edge colours carried on, soft: no visible seam
        import cv2
        q = 8; l, t = max(0, round(ox / q)), max(0, round(oy / q)); rr, bb = max(0, round((W - ox - im.width * s) / q)), max(0, round((HH - oy - im.height * s) / q))
        if l or t or rr or bb:
            sm = np.asarray(im.resize((max(1, round(im.width * s / q)), max(1, round(im.height * s / q))), Image.LANCZOS)); a0, b0 = max(0, round(-ox / q)), max(0, round(-oy / q))
            sm = cv2.copyMakeBorder(sm[b0:, a0:], t, bb, l, rr, cv2.BORDER_REPLICATE); sm = cv2.GaussianBlur(sm, (0, 0), 14)[:HH // q + 1, :W // q + 1]
            out = Image.fromarray(sm).resize((W, HH), Image.BICUBIC)
    except Exception: pass
    if m.getextrema()[0] < 255: m = m.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(70)).point(lambda v: max(0, min(255, (v - 128) * 2)))
    out.paste(layer(im, s, ox, oy, 0, HH), (0, 0), m); return out


def side(img, right):
    """darken the side that carries the number (clear until 38% of the width, 82% dark at the edge)"""
    x = np.linspace(0, 1, W); x = x if right else x[::-1]
    a = np.clip((x - 0.38) / 0.62, 0, 1) * 0.82
    arr = np.asarray(img).astype(np.float32); d = np.array(DARK, np.float32)
    arr = arr * (1 - a[None, :, None]) + d[None, None, :] * a[None, :, None]
    return Image.fromarray(arr.astype(np.uint8))


def calm(img, sd, keep=None):
    """a bright board or lamp behind the number: darken only that side, as much as it needs, and never the player himself (keep = his mask)"""
    arr = np.asarray(img).astype(np.float32); a, b = NUM[sd]; q = arr[int(0.10 * HH):int(0.78 * HH), int(a * W):int(b * W)]
    lum = float(np.percentile(q @ np.array([0.299, 0.587, 0.114], np.float32), 92))
    if lum <= 62: return img
    x = np.linspace(0, 1, W); x = x if sd == 'right' else x[::-1]
    g = np.clip((x - 0.36) / 0.24, 0, 1); g = g * g * (3 - 2 * g) * (1 - 50.0 / lum)
    d = np.repeat(g[None, :], arr.shape[0], 0)
    if keep is not None: d = d * (1 - np.asarray(keep.filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255)
    d = d[..., None]; return Image.fromarray((arr * (1 - d) + np.array(DARK, np.float32) * d).astype(np.uint8))


def without(img, m, rad):
    """blur of a half without the player in it: otherwise his white shirt glows around the sharp cut-out"""
    q = 4; sm = (W // q, HH // q); m = m.filter(ImageFilter.MaxFilter(9)).resize(sm, Image.BILINEAR); a = np.asarray(img.resize(sm, Image.BILINEAR)).astype(np.float32); w = 1 - np.asarray(m).astype(np.float32) / 255
    w = np.where(w > 0.97, 1.0, 0.0).astype(np.float32); out = None
    for s in (rad / q, 3 * rad / q, 12 * rad / q, 45 * rad / q):                       # near him: from the nearest background there is
        ww = _gb(w, s); c = np.stack([_gb(a[..., i] * w, s) for i in range(3)], -1) / np.maximum(ww, 1e-4)[..., None]
        if out is None: out, have = c, np.clip(ww / 0.25, 0, 1)[..., None]
        else: out = out * have + c * (1 - have); have = np.maximum(have, np.clip(ww / 0.25, 0, 1)[..., None])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W, HH), Image.BICUBIC)


def _gb(z, s):
    import cv2
    return cv2.GaussianBlur(z, (0, 0), s)


def him(mask, cx, top, hh):
    """keep only the person whose head is at the given spot (mask pixels joined to his face)"""
    k = 480.0 / mask.width; small = mask.resize((480, max(1, round(mask.height * k))), Image.BILINEAR).point(lambda v: 255 if v > 110 else 0)
    seed = None
    for fy in (0.55, 0.4, 0.7, 0.85):
        for fx in (0, -0.15, 0.15):
            p = (int((cx + fx * hh) * k), int((top + fy * hh) * k))
            if 0 <= p[0] < small.width and 0 <= p[1] < small.height and small.getpixel(p) == 255: seed = p; break
        if seed: break
    if not seed: return None
    ImageDraw.floodfill(small, seed, 128)
    keep = small.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(5)).resize(mask.size, Image.BILINEAR)
    return Image.fromarray((np.asarray(mask).astype(np.float32) * (np.asarray(keep) / 255.0)).astype(np.uint8))




_img, _mk = {}, {}
def _load(src):
    if src not in _img: _img[src] = load(src)
    return _img[src]
def _mask(src):
    if src not in _mk: _mk[src] = mask_of(_img[src])
    return _mk[src]


def build(job):
    """n8n sends the best checked photo of each player and up to two checked spares. A site may refuse the download here,
    or a pair may break a rule: then the next pair is tried. 'used' tells n8n which photos made the card."""
    As = [job['a']] + list(job.get('a_alt') or [])[:3]; Bs = [job['b']] + list(job.get('b_alt') or [])[:3]
    log, ok, good = [], {'top': [], 'lower': []}, []
    for tag, L in (('top', As), ('lower', Bs)):
        for i, p in enumerate(L):
            try: _load(p['src']); ok[tag].append(i)
            except Exception as e: log.append('%s photo %d: download refused (%s)' % (tag, i, str(e)[:40]))
    if not ok['top'] or not ok['lower']: return dict(ok=False, why='no %s photo could be downloaded' % ('top' if not ok['top'] else 'lower'), notes=log)
    for ia in ok['top']:
        for ib in ok['lower']:
            if As[ia]['src'] == Bs[ib]['src']: continue   # two moments of one player: never the same photo in both halves
            try: res = _one(As[ia], Bs[ib])
            except Small as e: res = dict(ok=False, why=str(e), notes=[])
            if not res.get('ok'):                                # raised arms, no clean cut-out: he stays inside his own half, like the man above
                try: r2 = _one(As[ia], Bs[ib], False)
                except Small as e: r2 = dict(ok=False, why=str(e), notes=[])
                if r2.get('ok'): r2['score'] += 1.5; r2['notes'].append('not over the line: ' + str(res.get('why'))); res = r2
            if res.get('ok'):
                # owner, 21 Dec 2026: every pair is laid out and the best one wins: clear room for both numbers, two heads of about the same size
                res['used'] = [ia, ib]; res['notes'] = ['top photo %d, lower photo %d, score %.2f' % (ia, ib, res['score'])] + res['notes']; good.append((res.pop('score') + 0.06 * (ia + ib), len(good), res)); continue
            log.append('top %d + lower %d: %s' % (ia, ib, res.get('why')))
    if good: r = min(good)[2]; r['notes'] = log + r['notes']; return r
    return dict(ok=False, why=log[-1][:160], notes=log)


def _one(ja, jb, pop=True):
    notes = []; bt = B_TOP if pop else 0.10 * HH
    A, B = _img[ja['src']], _img[jb['src']]
    mb = _mask(jb['src']); ma0 = _mask(ja['src'])
    ha, hb = refine(A, ma0, head(ja, A), notes, 'top'), refine(B, mb, head(jb, B), notes, 'bottom')
    ma = him(ma0, *ha); mk = him(mb, *hb)
    if mk is None: return dict(ok=False, why='the cut-out missed the lower player', notes=notes)
    try:
        opts = []
        for sa, sb in (('right', 'left'), ('left', 'right')):                 # zig-zag: the two numbers sit on opposite sides
            for ca, pa, ba, ga, xa in tries(A, ma, ha, A_HEAD, A_TOP, sa, (0.10, 0.72), 'top'):
                for cb, pb, bb, gb, xb in tries(B, mk, hb, B_HEAD, bt, sb, (0.14, 0.78), 'lower'):
                    bad = xa > 0.52 or xb > 0.48 or max(xa, xb) / min(xa, xb) > 1.6
                    opts.append((ca + cb + 0.8 * abs(np.log(xa / xb / (A_HEAD / B_HEAD))) + (5 if bad else 0), sa, sb, pa, pb, ba, bb, ga, gb))
        if not opts:
            for tag, im, hd, th, tt in (('top', A, ha, A_HEAD, A_TOP), ('lower', B, hb, B_HEAD, bt)): placed(im, hd, 0.8 * th, CX['right'], tt, [], tag)
            return dict(ok=False, why='no layout fits', notes=notes)
        _, sa, sb, pa, pb, ba, bb, ga, gb = min(opts, key=lambda o: o[0])
    except Small as e: return dict(ok=False, why=str(e), notes=notes)
    da, db = ha[2] * pa[0] / HH, hb[2] * pb[0] / HH                         # the heads as drawn, as shares of a half
    if da > 0.52 or db > 0.48: return dict(ok=False, why='the %s head is too large (%.0f%% of its half)' % ('top' if da > 0.52 else 'lower', (da if da > 0.52 else db) * 100), notes=notes)
    if max(da, db) / min(da, db) > 1.6: return dict(ok=False, why='the two heads differ too much in size (%.0f%% and %.0f%%)' % (da * 100, db * 100), notes=notes)
    if ba > 0.24 or bb > 0.24: return dict(ok=False, why='the number would sit on the %s player (%.0f%% of its space)' % ('top' if ba > bb else 'lower', max(ba, bb) * 100), notes=notes)
    if ga > 0.12 or gb > 0.12: return dict(ok=False, why='the %s photo does not fill its half (%.0f%% empty)' % ('top' if ga > gb else 'lower', max(ga, gb) * 100), notes=notes)
    for tag, im, hd in (('top', A, ha), ('lower', B, hb)):
        v = sharp(im, hd)
        if v is not None and v < SHARP: return dict(ok=False, why='the %s player is not sharp (%.0f)' % (tag, v), notes=notes)
        if v is not None: notes.append('%s sharpness %.0f' % (tag, v))
    card = Image.new('RGB', (W, H), DARK)
    # ---- top half
    s, ox, oy = pa
    card.paste(calm(side(half(A, s, ox, oy), sa == 'right'), sa, layer(ma, s, ox, oy, 0, HH, 'L') if ma is not None else None), (0, 0))
    # ---- bottom half: blurred and darker
    s, ox, oy = pb
    lm = layer(mk, s, ox, oy, 0, HH, 'L') if mk is not None else None
    if pop: back = ImageEnhance.Brightness(without(half(B, s, ox, oy), lm, 15)).enhance(0.60)
    else: back = half(B, s, ox, oy)
    card.paste(calm(side(back, sb == 'right'), sb, None if pop else lm), (0, HH))
    # ---- a little shade at the very top (Fanalo mark) and bottom
    arr = np.asarray(card).astype(np.float32); y = np.linspace(0, 1, H)
    a = np.where(y < 0.08, 0.30 * (1 - y / 0.08), np.where(y > 0.90, 0.5 * (y - 0.90) / 0.10, 0))[:, None, None]
    card = Image.fromarray((arr * (1 - a) + np.array(DARK, np.float32) * a).astype(np.uint8))
    # ---- a bright sleeve or board under one of the two marks in the top corners: a soft shade there, so the mark reads
    arr = np.asarray(card).astype(np.float32); yy, xx = np.mgrid[0:HH // 2, 0:W]
    for mx in (0.075 * W, 0.915 * W):
        my = 0.055 * H; q = arr[int(my - 90):int(my + 90), int(mx - 90):int(mx + 90)]; lum = float(np.percentile(q @ np.array([0.299, 0.587, 0.114], np.float32), 75))
        if lum <= 95: continue
        g = np.exp(-(((xx - mx) / 170.0) ** 2 + ((yy - my) / 170.0) ** 2) ** 1.5)[..., None] * min(0.68, 1 - 60.0 / lum)
        arr[:HH // 2] = arr[:HH // 2] * (1 - g) + np.array(DARK, np.float32) * g
    card = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    ImageDraw.Draw(card).rectangle((0, HH - LINE // 2, W, HH + LINE // 2 - 1), fill=(255, 255, 255))
    body = over = 0.0
    if pop:
        # ---- the lower player, cut out: sharp, in front of the line
        top = HH - OVER; hgt = H - top
        al = layer(mk, s, ox, oy + HH, top, hgt, 'L'); px = layer(B, s, ox, oy + HH, top, hgt)
        fade = np.ones((hgt, 1), np.float32); fade[:40, 0] = np.linspace(0, 1, 40)        # nothing is chopped hard at the upper limit
        al = Image.fromarray((np.asarray(al).astype(np.float32) * fade).astype(np.uint8))
        m = np.asarray(al) > 128; over = m[:OVER].sum() / float(W * OVER); body = m[OVER:].mean()
        if body < 0.12: return dict(ok=False, why='the lower player is too small in his photo', notes=notes)
        if over > 0.14: return dict(ok=False, why='too much of the lower player crosses the line (raised arms)', notes=notes)
        if m[:44].any(): return dict(ok=False, why='the lower player would be chopped at his upper edge', notes=notes)
        hm = np.asarray(mk)[:3, int(max(0, hb[0] - 0.6 * hb[2])):int(hb[0] + 0.6 * hb[2])]
        if hm.size and (hm > 128).any(): return dict(ok=False, why='the head of the lower player is cut by the edge of his photo', notes=notes)
        if over < 0.015: return dict(ok=False, why='the lower player does not reach the line', notes=notes)
        card.paste(side(px, sb == 'right'), (0, top), al)       # an arm that reaches the number's side goes dark, so the number reads
    notes.append('numbers %s / %s, in the way %.0f%% / %.0f%%; lower player %.0f%% of his half, %.1f%% above the line' % (sa, sb, ba * 100, bb * 100, body * 100, over * 100))
    buf = io.BytesIO(); card.save(buf, 'JPEG', quality=90, optimize=True)
    notes.append('heads %.0f%% / %.0f%% of their halves' % (da * 100, db * 100))
    return dict(ok=True, jpg=base64.b64encode(buf.getvalue()).decode(), sides=[sa, sb], notes=notes, score=2 * max(ba, bb) + ba + bb + abs(np.log(da / db / (A_HEAD / B_HEAD))))


if __name__ == '__main__':
    import sys, json
    res = build(json.load(open(sys.argv[1])))
    print({k: v for k, v in res.items() if k != 'jpg'})
    if res.get('ok'): open(sys.argv[2], 'wb').write(base64.b64decode(res['jpg']))
