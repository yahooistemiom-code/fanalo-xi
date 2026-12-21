# Two stacked photos for the Fanalo "duel" card (runs on the GitHub runner beside circle.py, nothing is stored).
# job: { kind: 'pair', a: {src, sw, cx, top, hh}, b: {src, sw, cx, top, hh}, resume }
#   src = photo url, sw = the width n8n saw, cx / top / hh = head centre x, head top y, head height in that photo's pixels
# answer: { ok: true, jpg: base64 JPEG 2160x2700, notes } or { ok: false, why }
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
A_HEAD, A_CX, A_TOP = 0.40 * HH, 0.30 * W, 0.14 * HH
B_HEAD, B_CX, B_TOP = 0.34 * HH, 0.70 * W, -0.08 * HH
MAXS = 2.6                # never enlarge a photo more than this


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
                if best is None or S > best[2]: best = (X + S / 2, float(min(t, Y + 0.1 * S)), S, Y + S * low)
        if not best: notes.append(tag + ': no face found, head position as given'); return hd
        ncx, ntop, S, bot = best; nhh = max(0.8 * S, bot - ntop)
        if abs(ncx - cx) > 0.25 * hh or abs(nhh - hh) > 0.2 * hh: notes.append('%s: head moved to the face found (%d px aside, size x%.2f)' % (tag, round(ncx - cx), nhh / hh))
        return ncx, ntop, nhh
    except Exception as e:
        notes.append(tag + ': face check failed (' + str(e)[:60] + ')'); return hd


def placed(im, hd, t_head, t_cx, t_top, notes, tag):
    """scale and offset that put the head on its spot; the photo is nudged a little if that makes it cover the half"""
    cx, top, hh = hd; s = t_head / hh
    if s > MAXS: notes.append('%s: small photo, head drawn smaller (x%.1f wanted)' % (tag, s)); s = MAXS
    s = max(s, HH / im.height * 0.72)                         # never a thin strip
    w, h = im.width * s, im.height * s; ox, oy = t_cx - cx * s, t_top - top * s
    nx = min(0.0, max(W - w, ox)) if w >= W else ox
    if abs(nx - ox) <= 0.10 * W: ox = nx
    return s, ox, oy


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
    if m.getextrema()[0] < 255: m = m.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(70)).point(lambda v: max(0, min(255, (v - 128) * 2)))
    out.paste(layer(im, s, ox, oy, 0, HH), (0, 0), m); return out


def side(img, right):
    """darken the side that carries the number (clear until 38% of the width, 82% dark at the edge)"""
    x = np.linspace(0, 1, W); x = x if right else x[::-1]
    a = np.clip((x - 0.38) / 0.62, 0, 1) * 0.82
    arr = np.asarray(img).astype(np.float32); d = np.array(DARK, np.float32)
    arr = arr * (1 - a[None, :, None]) + d[None, None, :] * a[None, :, None]
    return Image.fromarray(arr.astype(np.uint8))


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


def build(job):
    notes = []
    A, B = load(job['a']['src']), load(job['b']['src'])
    mb = mask_of(B)
    ha, hb = refine(A, mask_of(A), head(job['a'], A), notes, 'top'), refine(B, mb, head(job['b'], B), notes, 'bottom')
    card = Image.new('RGB', (W, H), DARK)
    # ---- top half
    s, ox, oy = placed(A, ha, A_HEAD, A_CX, A_TOP, notes, 'top')
    card.paste(side(half(A, s, ox, oy), True), (0, 0))
    # ---- bottom half: blurred and darker, the number on the left
    s, ox, oy = placed(B, hb, B_HEAD, B_CX, B_TOP, notes, 'bottom')
    back = ImageEnhance.Brightness(half(B, s, ox, oy).filter(ImageFilter.GaussianBlur(15))).enhance(0.60)
    card.paste(side(back, False), (0, HH))
    # ---- a little shade at the very top (Fanalo mark) and bottom
    arr = np.asarray(card).astype(np.float32); y = np.linspace(0, 1, H)
    a = np.where(y < 0.08, 0.30 * (1 - y / 0.08), np.where(y > 0.90, 0.5 * (y - 0.90) / 0.10, 0))[:, None, None]
    card = Image.fromarray((arr * (1 - a) + np.array(DARK, np.float32) * a).astype(np.uint8))
    ImageDraw.Draw(card).rectangle((0, HH - LINE // 2, W, HH + LINE // 2 - 1), fill=(255, 255, 255))
    # ---- the lower player, cut out: sharp, in front of the line
    mk = him(mb, *hb)
    if mk is None: return dict(ok=False, why='the cut-out missed the lower player', notes=notes)
    top = HH - OVER; hgt = H - top
    al = layer(mk, s, ox, oy + HH, top, hgt, 'L'); px = layer(B, s, ox, oy + HH, top, hgt)
    fade = np.ones((hgt, 1), np.float32); fade[:40, 0] = np.linspace(0, 1, 40)        # nothing is chopped hard at the upper limit
    al = Image.fromarray((np.asarray(al).astype(np.float32) * fade).astype(np.uint8))
    m = np.asarray(al) > 128; over = m[:OVER].sum() / float(W * OVER); body = m[OVER:].mean()
    if body < 0.10: return dict(ok=False, why='the lower player is too small in his photo', notes=notes)
    if over > 0.22: return dict(ok=False, why='too much of the lower photo crosses the line', notes=notes)
    card.paste(px, (0, top), al)
    notes.append('lower player: %.0f%% of his half, %.1f%% above the line' % (body * 100, over * 100))
    buf = io.BytesIO(); card.save(buf, 'JPEG', quality=90, optimize=True)
    return dict(ok=True, jpg=base64.b64encode(buf.getvalue()).decode(), notes=notes)


if __name__ == '__main__':
    import sys, json
    res = build(json.load(open(sys.argv[1])))
    print({k: v for k, v in res.items() if k != 'jpg'})
    if res.get('ok'): open(sys.argv[2], 'wb').write(base64.b64decode(res['jpg']))
