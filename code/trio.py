# Three photos for the Fanalo "one player against two stars" card (runs on the GitHub runner beside pair.py, nothing is stored).
# job: { kind: 'trio', a, b, c: {src, sw, cx, top, hh}, a_alt, b_alt, c_alt: checked spares, resume }   (the same head fields as pair.py)
# answer: { ok: true, jpg: base64 JPEG 2160x2700, sides: [number side of the top half], used: [photo of a, of b, of c], notes } or { ok: false, why }
# Top half: player A with room for his number on one side. Below: B left and C right, head and shoulders, each fills its tile; their numbers come under the chin.
import io, base64
import numpy as np
from PIL import Image, ImageDraw
from pair import W, H, HH, DARK, LINE, MAXS, SHARP, _load, _mask, _img, head, refine, him, placed, hole, Small, sharp, half, side, calm, layer

TW = W // 2                       # a tile below is 1080 x 1350


def beside(mk, s, ox, oy, sd):
    """share of the number's side (all of it, down to the line) that he himself fills: an arm there floats in the dark or lies under the name"""
    q = 8.0; r = mk.resize((max(1, round(mk.width * s / q)), max(1, round(mk.height * s / q))), Image.BILINEAR)
    o = Image.new('L', (int(W / q), int(HH / q)), 0); o.paste(r, (round(ox / q), round(oy / q))); m = np.asarray(o) > 128; k = int(0.585 * W / q)
    return float((m[:, k:] if sd == 'right' else m[:, :m.shape[1] - k]).mean())


def top_half(p, notes):
    im = _img[p['src']]; mk0 = _mask(p['src']); hd = refine(im, mk0, head(p, im), notes, 'top'); mk = him(mk0, *hd); best = None
    v = sharp(im, hd)
    if v is not None and v < SHARP: return None, 'the top player is not sharp (%.0f)' % v
    for sd in ('right', 'left'):
        for share in (0.31, 0.28, 0.34, 0.37, 0.25):                                  # waist-up, as on the approved sample: a close head cuts a raised fist off at the wrist
            for cx in (0.25, 0.21, 0.29, 0.18):
                try: pl = placed(im, hd, share * HH, (cx if sd == 'right' else 1 - cx) * W, 0.185 * HH, [], 'top')
                except Small: continue
                b = beside(mk, *pl, sd) if mk is not None else 0.0; g = hole(im, mk, *pl, sd); h = hd[2] * pl[0] / HH; x = (hd[0] * pl[0] + pl[1]) / W; x = x if sd == 'right' else 1 - x
                if not 0.12 <= x <= 0.36 or (hd[1] * pl[0] + pl[2]) / HH < 0.03: continue
                q = 6 * b + 2 * g + 0.8 * abs(np.log(h / 0.31)) + abs(x - 0.25) + 0.6 * max(0.0, pl[0] - 2.0) + (5 if g > 0.12 else 0)
                if best is None or q < best[0]: best = (q, pl, b, g, h, sd)
    if not best: return None, 'the top photo is too small'
    c, pl, b, g, h, sd = best
    if b > 0.24: return None, 'the number would sit on the top player (%.0f%% of its space)' % (b * 100)
    if g > 0.12: return None, 'the top photo does not fill its half (%.0f%% empty)' % (g * 100)
    if h > 0.52: return None, 'the top head is too large'
    notes.append('top: number %s, in the way %.0f%%, head %.0f%%' % (sd, b * 100, h * 100))
    return (c, calm(side(half(im, *pl), sd == 'right'), sd, layer(mk, *pl, 0, HH, 'L') if mk is not None else None), sd), ''


def tile(p, notes, tag):
    im = _img[p['src']]; hd = refine(im, _mask(p['src']), head(p, im), notes, tag); cx, top, hh = hd
    v = sharp(im, hd)
    if v is not None and v < SHARP: return None, 'the %s player is not sharp (%.0f)' % (tag, v)
    # owner, 23 Dec 2026 (Vinicius seen from the side): the man is centred, not his head. Shoulders to the right of the head: the head goes left
    mk = him(_mask(p['src']), cx, top, hh); lean = 0.0
    if mk is not None:
        m = np.asarray(mk)[int(max(0, top)):int(min(im.height, top + 2.1 * hh)), int(max(0, cx - 1.5 * hh)):int(min(im.width, cx + 1.5 * hh))] > 128; cols = m.sum(0)
        if cols.sum() > 0: lean = float((np.arange(cols.size) * cols).sum() / cols.sum()) + int(max(0, cx - 1.5 * hh)) - cx
    best = None
    for share in (0.40, 0.37, 0.34, 0.43, 0.31, 0.46):
        s = share * HH / hh; aim = min(0.62, max(0.38, 0.5 - 0.8 * lean * s / TW))
        if s > MAXS or im.width * s < TW or im.height * s < 0.80 * HH: continue       # it always fills the width; only the dark strip at the bottom may run out of photo
        ox = min(0.0, max(TW - im.width * s, aim * TW - cx * s)); oy = min(0.0, 0.10 * HH - top * s)
        if im.height * s + oy < 0.80 * HH: oy = min(0.0, 0.80 * HH - im.height * s)
        x, y0, y1 = (cx * s + ox) / TW, (top * s + oy) / HH, ((top + hh) * s + oy) / HH
        if not 0.30 <= x <= 0.70 or y0 < 0.02 or y1 > 0.62: continue                  # his number starts at about 62 % of the tile
        q = abs(np.log(share / 0.40)) + 1.5 * abs(x - aim) + abs(y0 - 0.10) + 0.6 * max(0.0, s - 1.6)
        if best is None or q < best[0]: best = (q, s, ox, oy, share)
    if not best: return None, 'the %s photo does not fit its tile' % tag
    q, s, ox, oy, share = best; r = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    out = Image.new('RGB', (TW, HH), DARK); out.paste(r, (round(ox), round(oy))); notes.append('%s: head %.0f%% of the tile, drawn at %.0f%%' % (tag, share * 100, s * 100))
    return (q, out), ''


def build(job):
    log, got, used, seen = [], [], [], set()
    for key, tag, f in (('a', 'top', None), ('b', 'left', tile), ('c', 'right', tile)):
        best = None
        for i, p in enumerate([job[key]] + list(job.get(key + '_alt') or [])[:3]):
            if p['src'] in seen: continue
            try:
                _load(p['src']); n = []; r, why = top_half(p, n) if f is None else f(p, n, tag)
            except Exception as e: r, why, n = None, 'photo refused (%s)' % str(e)[:50], []
            if r is None: log.append('%s photo %d: %s' % (tag, i, why)); continue
            if best is None or r[0] + 0.06 * i < best[0]: best = (r[0] + 0.06 * i, r, i, n, p['src'])
        if best is None: return dict(ok=False, why=(log[-1] if log else 'no %s photo' % tag)[:160], notes=log)
        got.append(best[1]); used.append(best[2]); log += best[3]; seen.add(best[4])
    card = Image.new('RGB', (W, H), DARK); card.paste(got[0][1], (0, 0)); card.paste(got[1][1], (0, HH)); card.paste(got[2][1], (TW, HH))
    arr = np.asarray(card).astype(np.float32); yy, xx = np.mgrid[0:HH // 2, 0:W]; mx, my = 0.075 * W, 0.055 * H       # a bright patch under the Fanalo mark: a soft shade
    lum = float(np.percentile(arr[int(my - 90):int(my + 90), int(mx - 90):int(mx + 90)] @ np.array([0.299, 0.587, 0.114], np.float32), 75))
    if lum > 95:
        g = np.exp(-(((xx - mx) / 170.0) ** 2 + ((yy - my) / 170.0) ** 2) ** 1.5)[..., None] * min(0.68, 1 - 60.0 / lum); arr[:HH // 2] = arr[:HH // 2] * (1 - g) + np.array(DARK, np.float32) * g
    card = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(card)
    d.rectangle((0, HH - LINE // 2, W, HH + LINE // 2 - 1), fill=(255, 255, 255)); d.rectangle((TW - 4, HH, TW + 3, HH + round(0.67 * HH)), fill=(255, 255, 255))
    buf = io.BytesIO(); card.save(buf, 'JPEG', quality=90, optimize=True)
    return dict(ok=True, jpg=base64.b64encode(buf.getvalue()).decode(), sides=[got[0][2]], used=used, notes=log)
