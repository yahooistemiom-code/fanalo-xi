// Fanalo FC card canvas — pure JS (runs inside an n8n Code node). All public coordinates are 1080x1350 design pixels.
function inflate(src) {
  let pos = 2, bb = 0, bc = 0; let out = new Uint8Array(1 << 16), on = 0; const push = v => { if (on === out.length) { const t = new Uint8Array(out.length * 2); t.set(out); out = t; } out[on++] = v; };
  const bit = () => { if (!bc) { bb = src[pos++]; bc = 8; } const b = bb & 1; bb >>= 1; bc--; return b; };
  const bits = n => { let v = 0; for (let i = 0; i < n; i++) v |= bit() << i; return v; };
  const build = lens => { const count = new Array(16).fill(0), offs = new Array(16).fill(0), sym = []; for (const l of lens) count[l]++; count[0] = 0; for (let i = 1; i < 15; i++) offs[i + 1] = offs[i] + count[i]; lens.forEach((l, i) => { if (l) sym[offs[l]++] = i; }); return { count, sym }; };
  const dec = h => { let code = 0, first = 0, index = 0; for (let len = 1; len < 16; len++) { code |= bit(); const c = h.count[len]; if (code - c < first) return h.sym[index + (code - first)]; index += c; first += c; first <<= 1; code <<= 1; } throw new Error('bad huffman code'); };
  const LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258], LE = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
  const DB = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577], DE = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
  let fl = null, fd = null;
  for (;;) {
    const last = bit(), type = bits(2);
    if (type === 0) { bc = 0; const len = src[pos] | (src[pos + 1] << 8); pos += 4; for (let i = 0; i < len; i++) push(src[pos++]); }
    else {
      let hl, hd;
      if (type === 1) { if (!fl) { const l = []; for (let i = 0; i < 288; i++) l.push(i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8); fl = build(l); fd = build(new Array(30).fill(5)); } hl = fl; hd = fd; }
      else if (type === 2) {
        const nl = bits(5) + 257, nd = bits(5) + 1, nc = bits(4) + 4, ord = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15], cl = new Array(19).fill(0);
        for (let i = 0; i < nc; i++) cl[ord[i]] = bits(3);
        const hc = build(cl), lens = [];
        while (lens.length < nl + nd) { const s = dec(hc); if (s < 16) lens.push(s); else { let rep, val = 0; if (s === 16) { val = lens[lens.length - 1]; rep = 3 + bits(2); } else if (s === 17) rep = 3 + bits(3); else rep = 11 + bits(7); while (rep--) lens.push(val); } }
        hl = build(lens.slice(0, nl)); hd = build(lens.slice(nl));
      } else throw new Error('bad block');
      for (;;) { const s = dec(hl); if (s < 256) push(s); else if (s === 256) break; else { const len = LB[s - 257] + bits(LE[s - 257]), ds = dec(hd), dist = DB[ds] + bits(DE[ds]); for (let i = 0; i < len; i++) push(out[on - dist]); } }
    }
    if (last) break;
  }
  return out.subarray(0, on);
}

function decodePNG(buf) { // -> { w, h, rgba } (8-bit grey, RGB, palette, grey+alpha, RGBA)
  if (buf[0] !== 137 || buf[1] !== 80) throw new Error('not a png');
  let p = 8, w = 0, h = 0, depth = 0, ct = 0, pal = null, trns = null; const idat = [];
  const u32 = o => ((buf[o] << 24) | (buf[o + 1] << 16) | (buf[o + 2] << 8) | buf[o + 3]) >>> 0;
  while (p < buf.length) { const len = u32(p), type = String.fromCharCode(buf[p + 4], buf[p + 5], buf[p + 6], buf[p + 7]), d = buf.subarray(p + 8, p + 8 + len);
    if (type === 'IHDR') { w = u32(p + 8); h = u32(p + 12); depth = d[8]; ct = d[9]; if (d[12]) throw new Error('interlaced'); } else if (type === 'PLTE') pal = d; else if (type === 'tRNS') trns = d; else if (type === 'IDAT') idat.push(d); else if (type === 'IEND') break; p += 12 + len; }
  if (depth !== 8) throw new Error('depth ' + depth);
  const ch = { 0: 1, 2: 3, 3: 1, 4: 2, 6: 4 }[ct]; if (!ch) throw new Error('colour type');
  let tot = 0; for (const d of idat) tot += d.length; const z = new Uint8Array(tot); let o2 = 0; for (const d of idat) { z.set(d, o2); o2 += d.length; }
  const raw = inflate(z), stride = w * ch, rgba = new Uint8Array(w * h * 4); let cur = new Uint8Array(stride), prev = new Uint8Array(stride);
  for (let y = 0; y < h; y++) {
    const o = y * (stride + 1), f = raw[o];
    for (let x = 0; x < stride; x++) { const v = raw[o + 1 + x], a = x >= ch ? cur[x - ch] : 0, b = prev[x], c = x >= ch ? prev[x - ch] : 0; let r = v;
      if (f === 1) r = v + a; else if (f === 2) r = v + b; else if (f === 3) r = v + ((a + b) >> 1); else if (f === 4) { const pp = a + b - c, pa = Math.abs(pp - a), pb = Math.abs(pp - b), pc = Math.abs(pp - c); r = v + (pa <= pb && pa <= pc ? a : pb <= pc ? b : c); }
      cur[x] = r & 255; }
    for (let x = 0; x < w; x++) { const q = (y * w + x) * 4; let R, G, B, Al = 255;
      if (ct === 6) { R = cur[x * 4]; G = cur[x * 4 + 1]; B = cur[x * 4 + 2]; Al = cur[x * 4 + 3]; } else if (ct === 2) { R = cur[x * 3]; G = cur[x * 3 + 1]; B = cur[x * 3 + 2]; }
      else if (ct === 3) { const i = cur[x]; R = pal[i * 3]; G = pal[i * 3 + 1]; B = pal[i * 3 + 2]; Al = trns && i < trns.length ? trns[i] : 255; } else if (ct === 4) { R = G = B = cur[x * 2]; Al = cur[x * 2 + 1]; } else R = G = B = cur[x];
      rgba[q] = R; rgba[q + 1] = G; rgba[q + 2] = B; rgba[q + 3] = Al; }
    const t = prev; prev = cur; cur = t;
  }
  return { w, h, rgba };
}
function Canvas(A, S) {
  S = S || 2; const W = 1080 * S, H = 1350 * S;
  const px = new Uint8Array(W * H * 4);
  const WHITE = [255, 255, 255], LAV = [0xB3, 0xA1, 0xF2], DARK = [0x09, 0x0A, 0x14], RED = [0xFF, 0x5A, 0x5F];
  // ---------- pixel helpers ----------
  function blend(i, c, a) { // source-over on a straight-alpha buffer
    if (a <= 0) return;
    const o = i * 4, da = px[o + 3] / 255, oa = a + da * (1 - a);
    px[o] = Math.round((c[0] * a + px[o] * da * (1 - a)) / oa);
    px[o + 1] = Math.round((c[1] * a + px[o + 1] * da * (1 - a)) / oa);
    px[o + 2] = Math.round((c[2] * a + px[o + 2] * da * (1 - a)) / oa);
    px[o + 3] = Math.round(oa * 255);
  }
  function rect(x0, y0, x1, y1, c, a) {
    x0 = Math.max(0, Math.round(x0)); y0 = Math.max(0, Math.round(y0)); x1 = Math.min(W, Math.round(x1)); y1 = Math.min(H, Math.round(y1));
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) blend(y * W + x, c, typeof a === 'function' ? a(x, y) : a);
  }

  // ---------- anti-aliased path fill (signed-area accumulation) ----------
  function Raster(x0, y0, w, h) {
    w = Math.ceil(w) + 4; h = Math.ceil(h) + 2;
    const acc = new Float32Array(w * h + 8);
    let cx = 0, cy = 0, sx = 0, sy = 0;
    function line(ax, ay, bx, by) {
      if (ay === by) return;
      let dir = 1;
      if (ay > by) { dir = -1; let t = ax; ax = bx; bx = t; t = ay; ay = by; by = t; }
      const dxdy = (bx - ax) / (by - ay);
      let x = ax;
      if (ay < 0) x -= ay * dxdy;
      const yEnd = Math.min(h, Math.ceil(by));
      for (let y = Math.max(0, Math.floor(ay)); y < yEnd; y++) {
        const ls = y * w, dy = Math.min(y + 1, by) - Math.max(y, ay), xn = x + dxdy * dy, d = dy * dir;
        let xa = x, xb = xn; if (xa > xb) { const t = xa; xa = xb; xb = t; }
        xa = Math.min(w - 3, Math.max(0, xa)); xb = Math.min(w - 3, Math.max(0, xb));
        const f0 = Math.floor(xa), c1 = Math.ceil(xb);
        if (c1 <= f0 + 1) { const xmf = 0.5 * (xa + xb) - f0; acc[ls + f0] += d - d * xmf; acc[ls + f0 + 1] += d * xmf; }
        else {
          const s = 1 / (xb - xa), x0f = xa - f0, a0 = 0.5 * s * (1 - x0f) * (1 - x0f), x1f = xb - c1 + 1, am = 0.5 * s * x1f * x1f;
          acc[ls + f0] += d * a0;
          if (c1 === f0 + 2) acc[ls + f0 + 1] += d * (1 - a0 - am);
          else { const a1 = s * (1.5 - x0f); acc[ls + f0 + 1] += d * (a1 - a0); for (let xi = f0 + 2; xi < c1 - 1; xi++) acc[ls + xi] += d * s; const a2 = a1 + (c1 - f0 - 3) * s; acc[ls + c1 - 1] += d * (1 - a2 - am); }
          acc[ls + c1] += d * am;
        }
        x = xn;
      }
    }
    const R = {
      M(x, y) { R.Z(); cx = sx = x - x0; cy = sy = y - y0; },
      L(x, y) { x -= x0; y -= y0; line(cx, cy, x, y); cx = x; cy = y; },
      Q(x1, y1, x, y) { x1 -= x0; y1 -= y0; x -= x0; y -= y0; const n = Math.max(2, Math.ceil(Math.sqrt(Math.hypot(cx - 2 * x1 + x, cy - 2 * y1 + y)) * 1.2)); let px0 = cx, py0 = cy; for (let i = 1; i <= n; i++) { const t = i / n, u = 1 - t, nx = u * u * cx + 2 * u * t * x1 + t * t * x, ny = u * u * cy + 2 * u * t * y1 + t * t * y; line(px0, py0, nx, ny); px0 = nx; py0 = ny; } cx = x; cy = y; },
      C(x1, y1, x2, y2, x, y) { x1 -= x0; y1 -= y0; x2 -= x0; y2 -= y0; x -= x0; y -= y0; const n = Math.max(3, Math.ceil(Math.sqrt(Math.hypot(cx - 2 * x1 + x2, cy - 2 * y1 + y2) + Math.hypot(x1 - 2 * x2 + x, y1 - 2 * y2 + y)) * 1.2)); let px0 = cx, py0 = cy; for (let i = 1; i <= n; i++) { const t = i / n, u = 1 - t, nx = u * u * u * cx + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * x, ny = u * u * u * cy + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y; line(px0, py0, nx, ny); px0 = nx; py0 = ny; } cx = x; cy = y; },
      Z() { if (cx !== sx || cy !== sy) line(cx, cy, sx, sy); cx = sx; cy = sy; },
      fill(c, alpha, mask) {
        R.Z();
        const X0 = Math.round(x0), Y0 = Math.round(y0);
        for (let y = 0; y < h; y++) {
          let sum = 0; const yy = Y0 + y; if (yy < 0 || yy >= H) continue;
          for (let x = 0; x < w; x++) {
            sum += acc[y * w + x];
            let cov = Math.min(1, Math.abs(sum)); if (cov < 0.004) continue;
            const xx = X0 + x; if (xx < 0 || xx >= W) continue;
            if (mask) cov *= mask(xx, yy);
            blend(yy * W + xx, c, cov * (alpha === undefined ? 1 : alpha));
          }
        }
      }
    };
    return R;
  }

  // ---------- text ----------
  function measure(font, text, size, track) {
    const F = A[font], sc = size / F.upm; let w = 0; const ch = [...text];
    ch.forEach((c, i) => { const g = F.g[c] || F.g['?'] || F.g[' ']; if (!g) return; w += g[0] * sc; if (i < ch.length - 1) w += ((F.k[c + ch[i + 1]] || 0) * sc) + (track || 0); });
    return w;
  }
  const parsed = {};
  function glyph(font, c) {
    const k = font + c; if (parsed[k]) return parsed[k];
    const F = A[font], g = F.g[c]; if (!g) return (parsed[k] = { adv: (F.g[' '] || [0])[0], cmd: [] });
    const t = g[1] ? g[1].split(' ') : [], cmd = []; let i = 0;
    while (i < t.length) { const op = t[i++]; const n = { M: 2, L: 2, Q: 4, C: 6, Z: 0 }[op]; cmd.push([op, ...t.slice(i, i + n).map(Number)]); i += n; }
    return (parsed[k] = { adv: g[0], cmd });
  }
  // draws text with its left edge at x and baseline at y; returns the width
  function text(font, str, x, y, size, color, track) {
    const F = A[font], sc = size / F.upm, w = measure(font, str, size, track);
    const R = Raster(Math.floor(x) - 2, Math.floor(y - size * 1.25), w + 6, size * 1.7);
    let pen = x; const ch = [...str];
    ch.forEach((c, i) => {
      const g = glyph(font, c);
      for (const m of g.cmd) {
        if (m[0] === 'M') R.M(pen + m[1] * sc, y - m[2] * sc);
        else if (m[0] === 'L') R.L(pen + m[1] * sc, y - m[2] * sc);
        else if (m[0] === 'Q') R.Q(pen + m[1] * sc, y - m[2] * sc, pen + m[3] * sc, y - m[4] * sc);
        else if (m[0] === 'C') R.C(pen + m[1] * sc, y - m[2] * sc, pen + m[3] * sc, y - m[4] * sc, pen + m[5] * sc, y - m[6] * sc);
        else R.Z();
      }
      pen += g.adv * sc; if (i < ch.length - 1) pen += ((F.k[c + ch[i + 1]] || 0) * sc) + (track || 0);
    });
    R.fill(color);
    return w;
  }
  function inkBox(font, c) { const g = glyph(font, c); let a = 1e9, b = -1e9, lo = 1e9, hi = -1e9; for (const m of g.cmd) for (let i = 1; i < m.length; i += 2) { a = Math.min(a, m[i]); b = Math.max(b, m[i]); lo = Math.min(lo, m[i + 1]); hi = Math.max(hi, m[i + 1]); } return { x0: a, x1: b, y0: lo, y1: hi }; }


  // ---------- design-pixel helpers ----------
  const capOf = (font, size) => A[font].cap / A[font].upm * size;
  const width = (font, str, size, track) => measure(font, str, size * S, (track || 0) * size * S) / S;
  // text with an anchor: 'l' left, 'c' centre, 'r' right (x, baseline y); maxW shrinks the size to fit; alpha via colour [r,g,b,a]
  function put(font, str, x, y, size, color, anchor, track, maxW) {
    str = String(str); if (font !== 'inter' && [...str].some(ch => !A[font].g[ch])) font = 'inter';   // a letter the display font lacks: use the text font for the whole word
    str = String(str); let w = width(font, str, size, track); if (maxW && w > maxW) { size = size * maxW / w; w = maxW; }
    const x0 = anchor === 'c' ? x - w / 2 : anchor === 'r' ? x - w : x, tr = (track || 0) * size * S;
    if (color.length === 4) { const F = A[font], sc = size * S / F.upm; const R = Raster(Math.floor(x0 * S) - 2, Math.floor(y * S - size * S * 1.25), w * S + 6, size * S * 1.7); let pen = x0 * S; const chs = [...str];
      chs.forEach((c, i) => { const g = glyph(font, c); for (const m of g.cmd) { if (m[0] === 'M') R.M(pen + m[1] * sc, y * S - m[2] * sc); else if (m[0] === 'L') R.L(pen + m[1] * sc, y * S - m[2] * sc); else if (m[0] === 'Q') R.Q(pen + m[1] * sc, y * S - m[2] * sc, pen + m[3] * sc, y * S - m[4] * sc); else if (m[0] === 'C') R.C(pen + m[1] * sc, y * S - m[2] * sc, pen + m[3] * sc, y * S - m[4] * sc, pen + m[5] * sc, y * S - m[6] * sc); else R.Z(); }
        pen += g.adv * sc; if (i < chs.length - 1) pen += ((F.k[c + chs[i + 1]] || 0) * sc) + tr; });
      R.fill(color, color[3]); }
    else text(font, str, x0 * S, y * S, size * S, color, tr);
    return w;
  }
  function rpath(R, x0, y0, x1, y1, r, ccw) { const k = 0.5522847498 * r;
    if (!ccw) { R.M(x0 + r, y0); R.L(x1 - r, y0); R.C(x1 - r + k, y0, x1, y0 + r - k, x1, y0 + r); R.L(x1, y1 - r); R.C(x1, y1 - r + k, x1 - r + k, y1, x1 - r, y1); R.L(x0 + r, y1); R.C(x0 + r - k, y1, x0, y1 - r + k, x0, y1 - r); R.L(x0, y0 + r); R.C(x0, y0 + r - k, x0 + r - k, y0, x0 + r, y0); }
    else { R.M(x0 + r, y0); R.C(x0 + r - k, y0, x0, y0 + r - k, x0, y0 + r); R.L(x0, y1 - r); R.C(x0, y1 - r + k, x0 + r - k, y1, x0 + r, y1); R.L(x1 - r, y1); R.C(x1 - r + k, y1, x1, y1 - r + k, x1, y1 - r); R.L(x1, y0 + r); R.C(x1, y0 + r - k, x1 - r + k, y0, x1 - r, y0); R.L(x0 + r, y0); }
    R.Z(); }
  // filled rounded rectangle; mask(x, y) in design px may return 0..1
  function rr(x0, y0, x1, y1, r, color, alpha, mask) { r = Math.min(r, (x1 - x0) / 2, (y1 - y0) / 2); const R = Raster(x0 * S - 4, y0 * S - 4, (x1 - x0) * S + 8, (y1 - y0) * S + 8); rpath(R, x0 * S, y0 * S, x1 * S, y1 * S, r * S, false); R.fill(color, alpha === undefined ? 1 : alpha, mask ? (x, y) => mask(x / S, y / S) : null); }
  // rounded frame (stroke t), with optional gaps [[x0, x1, 'top'|'bottom'], ...]
  function frame(x0, y0, x1, y1, r, t, color, alpha, gaps) { const h = t / 2, R = Raster(x0 * S - 8, y0 * S - 8, (x1 - x0) * S + 16, (y1 - y0) * S + 16);
    rpath(R, (x0 - h) * S, (y0 - h) * S, (x1 + h) * S, (y1 + h) * S, (r + h) * S, false); rpath(R, (x0 + h) * S, (y0 + h) * S, (x1 - h) * S, (y1 - h) * S, (r - h) * S, true);
    const mid = (y0 + y1) / 2 * S; R.fill(color, alpha, gaps && gaps.length ? (x, y) => { for (const g of gaps) if ((g[2] === 'top') === (y < mid) && x >= g[0] * S && x < g[1] * S) return 0; return 1; } : null); }
  function box(x0, y0, x1, y1, color, alpha) { rect(x0 * S, y0 * S, x1 * S, y1 * S, color, typeof alpha === 'function' ? (x, y) => alpha(x / S, y / S) : alpha); }
  // image (decoded PNG) fitted into maxW x maxH around (cx, cy); area-averaged; tint replaces the colour
  function img(im, cx, cy, maxW, maxH, alpha, tint, halo) { if (!im || !im.w) return null;
    if (halo) { // a soft light edge so dark crests read on the dark card
      const k = Math.min(maxW / im.w, maxH / im.h), dw = Math.max(1, Math.round(im.w * k * S)), dh = Math.max(1, Math.round(im.h * k * S)), r = Math.max(1, Math.round(halo.r * S)), w2 = dw + 2 * r + 2, h2 = dh + 2 * r + 2, m = new Float32Array(w2 * h2), t = new Float32Array(w2 * h2);
      for (let y = 0; y < dh; y++) for (let x = 0; x < dw; x++) m[(y + r + 1) * w2 + x + r + 1] = im.rgba[(Math.min(im.h - 1, Math.floor((y + 0.5) * im.h / dh)) * im.w + Math.min(im.w - 1, Math.floor((x + 0.5) * im.w / dw))) * 4 + 3] / 255;
      for (let p = 0; p < 2; p++) { for (let y = 0; y < h2; y++) for (let x = 0; x < w2; x++) { let s2 = 0; for (let i = -r; i <= r; i++) { const xx = x + i; if (xx >= 0 && xx < w2) s2 += m[y * w2 + xx]; } t[y * w2 + x] = s2 / (2 * r + 1); }
        for (let y = 0; y < h2; y++) for (let x = 0; x < w2; x++) { let s2 = 0; for (let i = -r; i <= r; i++) { const yy = y + i; if (yy >= 0 && yy < h2) s2 += t[yy * w2 + x]; } m[y * w2 + x] = s2 / (2 * r + 1); } }
      const X0 = Math.round(cx * S - dw / 2) - r - 1, Y0 = Math.round(cy * S - dh / 2) - r - 1;
      for (let y = 0; y < h2; y++) for (let x = 0; x < w2; x++) { const v = Math.min(1, m[y * w2 + x] * halo.gain) * halo.a; if (v > 0.004 && X0 + x >= 0 && X0 + x < W && Y0 + y >= 0 && Y0 + y < H) blend((Y0 + y) * W + X0 + x, WHITE, v); } } const k = Math.min(maxW / im.w, maxH / im.h), dw = Math.max(1, Math.round(im.w * k * S)), dh = Math.max(1, Math.round(im.h * k * S)), X0 = Math.round(cx * S - dw / 2), Y0 = Math.round(cy * S - dh / 2), sx = im.w / dw, sy = im.h / dh, a0 = alpha === undefined ? 1 : alpha, d = im.rgba;
    for (let y = 0; y < dh; y++) { const Y = Y0 + y; if (Y < 0 || Y >= H) continue; const ya = y * sy, yb = (y + 1) * sy;
      for (let x = 0; x < dw; x++) { const X = X0 + x; if (X < 0 || X >= W) continue; const xa = x * sx, xb = (x + 1) * sx; let r = 0, g = 0, b = 0, al = 0, wt = 0;
        for (let v = Math.floor(ya); v < Math.min(im.h, Math.ceil(yb)); v++) { const wy = Math.min(v + 1, yb) - Math.max(v, ya); if (wy <= 0) continue;
          for (let u = Math.floor(xa); u < Math.min(im.w, Math.ceil(xb)); u++) { const wx = Math.min(u + 1, xb) - Math.max(u, xa); if (wx <= 0) continue; const o = (v * im.w + u) * 4, ww = wx * wy, aa = d[o + 3] * ww; r += d[o] * aa; g += d[o + 1] * aa; b += d[o + 2] * aa; al += aa; wt += ww; } }
        if (al <= 0) continue; blend(Y * W + X, tint || [r / al, g / al, b / al], al / wt / 255 * a0); } }
    return { x: X0, y: Y0, w: dw, h: dh }; }
  function icon(name, cx, cy, size) { const raw = A.icons[name]; if (!raw) return; const n = A.iconSize; img({ w: n, h: n, rgba: raw }, cx, cy, size, size); }
  // ---------- PNG encoder: zlib stream with fixed Huffman codes + distance-4 run matching ----------
  function encodePNG(rgba, w, h) {
    const raw = new Uint8Array((w * 4 + 1) * h);
    for (let y = 0; y < h; y++) { raw[y * (w * 4 + 1)] = 0; raw.set(rgba.subarray(y * w * 4, (y + 1) * w * 4), y * (w * 4 + 1) + 1); }
    let out = new Uint8Array(1 << 20), n = 0, bitBuf = 0, bitCnt = 0;
    const need = k => { if (n + k > out.length) { const t = new Uint8Array(out.length * 2); t.set(out); out = t; } };
    const bits = (v, c) => { bitBuf |= v << bitCnt; bitCnt += c; while (bitCnt >= 8) { need(1); out[n++] = bitBuf & 255; bitBuf >>>= 8; bitCnt -= 8; } };
    const rev = (v, c) => { let r = 0; for (let i = 0; i < c; i++) { r = (r << 1) | (v & 1); v >>= 1; } return r; };
    const sym = s => { if (s < 144) bits(rev(0x30 + s, 8), 8); else if (s < 256) bits(rev(0x190 + s - 144, 9), 9); else if (s < 280) bits(rev(s - 256, 7), 7); else bits(rev(0xC0 + s - 280, 8), 8); };
    const LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258], LE = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
    need(2); out[n++] = 0x78; out[n++] = 0x01;
    bits(1, 1); bits(1, 2); // final block, fixed Huffman
    let i = 0; const N = raw.length;
    while (i < N) {
      let len = 0;
      if (i >= 4) { while (len < 258 && i + len < N && raw[i + len] === raw[i + len - 4]) len++; }
      if (len >= 4) {
        let c = 28; while (LB[c] > len) c--;
        sym(257 + c); if (LE[c]) bits(len - LB[c], LE[c]);
        bits(rev(3, 5), 5); // distance 4
        i += len;
      } else { sym(raw[i]); i++; }
    }
    sym(256); if (bitCnt) { need(1); out[n++] = bitBuf & 255; }
    let a = 1, b = 0; for (let j = 0; j < N; j++) { a += raw[j]; if (a >= 65521) a -= 65521; b += a; if (b >= 65521) b %= 65521; }
    need(4); out[n++] = b >>> 8; out[n++] = b & 255; out[n++] = a >>> 8; out[n++] = a & 255;
    const z = out.subarray(0, n);
    const crcT = new Int32Array(256); for (let k = 0; k < 256; k++) { let c = k; for (let j = 0; j < 8; j++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; crcT[k] = c; }
    const crc = (buf) => { let c = -1; for (let k = 0; k < buf.length; k++) c = crcT[(c ^ buf[k]) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; };
    const chunk = (type, d) => { const o = new Uint8Array(12 + d.length), dv = new DataView(o.buffer); dv.setUint32(0, d.length); for (let k = 0; k < 4; k++) o[4 + k] = type.charCodeAt(k); o.set(d, 8); dv.setUint32(8 + d.length, crc(o.subarray(4, 8 + d.length))); return o; };
    const ihdr = new Uint8Array(13), dv = new DataView(ihdr.buffer); dv.setUint32(0, w); dv.setUint32(4, h); ihdr[8] = 8; ihdr[9] = 6;
    const parts = [new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', z), chunk('IEND', new Uint8Array(0))];
    const total = parts.reduce((s, p) => s + p.length, 0), res = new Uint8Array(total); let off = 0; for (const p of parts) { res.set(p, off); off += p.length; }
    return res;
  }
  return { S, W, H, px, WHITE, LAV, DARK, RED, put, width, capOf, rr, frame, box, img, icon, blend, encode: () => encodePNG(px, W, H) };
}

// Baseline JPEG encoder (4:4:4, standard Huffman tables). encodeJPEG(rgba, w, h, quality 1-100) -> Uint8Array
function encodeJPEG(rgba, w, h, quality) {
  const ZZ = [0,1,8,16,9,2,3,10,17,24,32,25,18,11,4,5,12,19,26,33,40,48,41,34,27,20,13,6,7,14,21,28,35,42,49,56,57,50,43,36,29,22,15,23,30,37,44,51,58,59,52,45,38,31,39,46,53,60,61,54,47,55,62,63];
  const QY = [16,11,10,16,24,40,51,61,12,12,14,19,26,58,60,55,14,13,16,24,40,57,69,56,14,17,22,29,51,87,80,62,18,22,37,56,68,109,103,77,24,35,55,64,81,104,113,92,49,64,78,87,103,121,120,101,72,92,95,98,112,100,103,99];
  const QC = [17,18,24,47,99,99,99,99,18,21,26,66,99,99,99,99,24,26,56,99,99,99,99,99,47,66,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99,99];
  const q = Math.max(1, Math.min(100, quality || 90)), sf = q < 50 ? 5000 / q : 200 - q * 2;
  const tbl = b => b.map(v => Math.max(1, Math.min(255, Math.floor((v * sf + 50) / 100))));
  const qy = tbl(QY), qc = tbl(QC);
  const DCL = [0,1,5,1,1,1,1,1,1,0,0,0,0,0,0,0], DCV = [0,1,2,3,4,5,6,7,8,9,10,11], DCCL = [0,3,1,1,1,1,1,1,1,1,1,0,0,0,0,0];
  const ACL = [0,2,1,3,3,2,4,3,5,5,4,4,0,0,1,0x7d], ACV = [0x01,0x02,0x03,0x00,0x04,0x11,0x05,0x12,0x21,0x31,0x41,0x06,0x13,0x51,0x61,0x07,0x22,0x71,0x14,0x32,0x81,0x91,0xa1,0x08,0x23,0x42,0xb1,0xc1,0x15,0x52,0xd1,0xf0,0x24,0x33,0x62,0x72,0x82,0x09,0x0a,0x16,0x17,0x18,0x19,0x1a,0x25,0x26,0x27,0x28,0x29,0x2a,0x34,0x35,0x36,0x37,0x38,0x39,0x3a,0x43,0x44,0x45,0x46,0x47,0x48,0x49,0x4a,0x53,0x54,0x55,0x56,0x57,0x58,0x59,0x5a,0x63,0x64,0x65,0x66,0x67,0x68,0x69,0x6a,0x73,0x74,0x75,0x76,0x77,0x78,0x79,0x7a,0x83,0x84,0x85,0x86,0x87,0x88,0x89,0x8a,0x92,0x93,0x94,0x95,0x96,0x97,0x98,0x99,0x9a,0xa2,0xa3,0xa4,0xa5,0xa6,0xa7,0xa8,0xa9,0xaa,0xb2,0xb3,0xb4,0xb5,0xb6,0xb7,0xb8,0xb9,0xba,0xc2,0xc3,0xc4,0xc5,0xc6,0xc7,0xc8,0xc9,0xca,0xd2,0xd3,0xd4,0xd5,0xd6,0xd7,0xd8,0xd9,0xda,0xe1,0xe2,0xe3,0xe4,0xe5,0xe6,0xe7,0xe8,0xe9,0xea,0xf1,0xf2,0xf3,0xf4,0xf5,0xf6,0xf7,0xf8,0xf9,0xfa];
  const ACCL = [0,2,1,2,4,4,3,4,7,5,4,4,0,1,2,0x77], ACCV = [0x00,0x01,0x02,0x03,0x11,0x04,0x05,0x21,0x31,0x06,0x12,0x41,0x51,0x07,0x61,0x71,0x13,0x22,0x32,0x81,0x08,0x14,0x42,0x91,0xa1,0xb1,0xc1,0x09,0x23,0x33,0x52,0xf0,0x15,0x62,0x72,0xd1,0x0a,0x16,0x24,0x34,0xe1,0x25,0xf1,0x17,0x18,0x19,0x1a,0x26,0x27,0x28,0x29,0x2a,0x35,0x36,0x37,0x38,0x39,0x3a,0x43,0x44,0x45,0x46,0x47,0x48,0x49,0x4a,0x53,0x54,0x55,0x56,0x57,0x58,0x59,0x5a,0x63,0x64,0x65,0x66,0x67,0x68,0x69,0x6a,0x73,0x74,0x75,0x76,0x77,0x78,0x79,0x7a,0x82,0x83,0x84,0x85,0x86,0x87,0x88,0x89,0x8a,0x92,0x93,0x94,0x95,0x96,0x97,0x98,0x99,0x9a,0xa2,0xa3,0xa4,0xa5,0xa6,0xa7,0xa8,0xa9,0xaa,0xb2,0xb3,0xb4,0xb5,0xb6,0xb7,0xb8,0xb9,0xba,0xc2,0xc3,0xc4,0xc5,0xc6,0xc7,0xc8,0xc9,0xca,0xd2,0xd3,0xd4,0xd5,0xd6,0xd7,0xd8,0xd9,0xda,0xe2,0xe3,0xe4,0xe5,0xe6,0xe7,0xe8,0xe9,0xea,0xf2,0xf3,0xf4,0xf5,0xf6,0xf7,0xf8,0xf9,0xfa];
  const huff = (L, V) => { const code = new Uint16Array(256), len = new Uint8Array(256); let c = 0, k = 0; for (let i = 0; i < 16; i++) { for (let j = 0; j < L[i]; j++) { code[V[k]] = c++; len[V[k]] = i + 1; k++; } c <<= 1; } return { code, len }; };
  const hDC = huff(DCL, DCV), hAC = huff(ACL, ACV), hDCC = huff(DCCL, DCV), hACC = huff(ACCL, ACCV);
  let out = new Uint8Array(1 << 20), n = 0, bb = 0, bc = 0;
  const byte = v => { if (n >= out.length) { const t = new Uint8Array(out.length * 2); t.set(out); out = t; } out[n++] = v; };
  const word = v => { byte(v >> 8); byte(v & 255); };
  const bits = (v, l) => { bb = (bb << l) | (v & ((1 << l) - 1)); bc += l; while (bc >= 8) { const b = (bb >> (bc - 8)) & 255; byte(b); if (b === 255) byte(0); bc -= 8; } bb &= (1 << bc) - 1; };
  word(0xFFD8); word(0xFFE0); word(16); [0x4A,0x46,0x49,0x46,0,1,1,0,0,1,0,1,0,0].forEach(byte);
  word(0xFFDB); word(132); byte(0); for (let i = 0; i < 64; i++) byte(qy[ZZ[i]]); byte(1); for (let i = 0; i < 64; i++) byte(qc[ZZ[i]]);
  word(0xFFC0); word(17); byte(8); word(h); word(w); byte(3); [1,0x11,0,2,0x11,1,3,0x11,1].forEach(byte);
  const dht = (id, L, V) => { word(0xFFC4); word(19 + V.length); byte(id); L.forEach(byte); V.forEach(byte); };
  dht(0x00, DCL, DCV); dht(0x10, ACL, ACV); dht(0x01, DCCL, DCV); dht(0x11, ACCL, ACCV);
  word(0xFFDA); word(12); byte(3); [1,0x00,2,0x11,3,0x11,0,63,0].forEach(byte);
  const C = new Float64Array(64); for (let u = 0; u < 8; u++) for (let x = 0; x < 8; x++) C[u * 8 + x] = (u ? 0.5 : Math.SQRT1_2 / 2) * Math.cos((2 * x + 1) * u * Math.PI / 16);
  const B = [new Float64Array(64), new Float64Array(64), new Float64Array(64)], tmp = new Float64Array(64), Z = new Int32Array(64), pred = [0, 0, 0];
  function block(src, qt, hd, ha, ci) {
    for (let y = 0; y < 8; y++) for (let u = 0; u < 8; u++) { let s = 0; for (let x = 0; x < 8; x++) s += src[y * 8 + x] * C[u * 8 + x]; tmp[y * 8 + u] = s; }
    for (let u = 0; u < 8; u++) for (let v = 0; v < 8; v++) { let s = 0; for (let y = 0; y < 8; y++) s += tmp[y * 8 + u] * C[v * 8 + y]; Z[v * 8 + u] = Math.round(s / qt[v * 8 + u]); }
    const cat = v => { v = v < 0 ? -v : v; let c = 0; while (v) { c++; v >>= 1; } return c; };
    const d = Z[0] - pred[ci]; pred[ci] = Z[0]; let c = cat(d); bits(hd.code[c], hd.len[c]); if (c) bits(d < 0 ? d - 1 : d, c);
    let run = 0, last = 63; while (last > 0 && Z[ZZ[last]] === 0) last--;
    for (let i = 1; i <= last; i++) { const v = Z[ZZ[i]]; if (v === 0) { run++; continue; } while (run > 15) { bits(ha.code[0xF0], ha.len[0xF0]); run -= 16; } c = cat(v); const s = (run << 4) | c; bits(ha.code[s], ha.len[s]); bits(v < 0 ? v - 1 : v, c); run = 0; }
    if (last < 63) bits(ha.code[0], ha.len[0]);
  }
  for (let by = 0; by < h; by += 8) for (let bx = 0; bx < w; bx += 8) {
    for (let y = 0; y < 8; y++) { const yy = Math.min(h - 1, by + y); for (let x = 0; x < 8; x++) { const o = (yy * w + Math.min(w - 1, bx + x)) * 4, r = rgba[o], g = rgba[o + 1], b = rgba[o + 2], i = y * 8 + x;
      B[0][i] = 0.299 * r + 0.587 * g + 0.114 * b - 128; B[1][i] = -0.168736 * r - 0.331264 * g + 0.5 * b; B[2][i] = 0.5 * r - 0.418688 * g - 0.081312 * b; } }
    block(B[0], qy, hDC, hAC, 0); block(B[1], qc, hDCC, hACC, 1); block(B[2], qc, hDCC, hACC, 2);
  }
  if (bc) bits(0x7F, 8 - bc); word(0xFFD9);
  return out.subarray(0, n);
}

// ===== Starting XI card (pure JS, runs in an n8n Code node after the canvas from kart-c2/kaynak/core.js) =====
// renderXI(job, im, A) -> JPEG bytes, 2160x2700.
//   job: { club:{name,light,ink,sub,acc}, layouts, rows:[[espnId,...] top row (attack) first ... keeper last], opp, comp, date, shape }
//   im:  { bg, tiles:{espnId: decoded PNG}, opp: decoded PNG or null }
const XI_GEO = { A: { NF: 50, TOPS: [98, 341, 584, 827, 1070] }, B: { TOPS: [112, 412, 712, 1012] }, C: { TOPS: [112, 412, 712, 1012] } };
const xiLayout = rows => rows.length === 5 ? 'A' : Math.max(...rows.map(r => r.length)) === 5 ? 'B' : 'C';
const xiOK = rows => (rows.length === 4 || rows.length === 5) && rows.every(r => r.length >= 1 && r.length <= (rows.length === 5 ? 4 : 5)) && rows.reduce((a, r) => a + r.length, 0) === 11 && rows[rows.length - 1].length === 1;
function xiColor(s) { s = String(s); let m = s.match(/^#([0-9a-f]{3,6})$/i); if (m) { let h = m[1]; if (h.length === 3) h = [...h].map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); }
  m = s.match(/rgba?\(([^)]+)\)/); if (m) { const v = m[1].split(',').map(Number); return v.length > 3 ? v : v.slice(0, 3); } return [255, 255, 255]; }
function renderXI(job, im, A) {
  const c = Canvas(A, 2), S = 2, px = c.px, W = c.W, H = c.H, K = job.club;
  if (im.bg.w !== W || im.bg.h !== H) throw new Error('background is ' + im.bg.w + 'x' + im.bg.h);
  px.set(im.bg.rgba); for (let i = 3; i < px.length; i += 4) px[i] = 255;
  // --- players: finished tiles, pasted at the place the design gives each row ---
  const rows = job.rows, nr = rows.length, mx = Math.max(...rows.map(r => r.length)), L = xiLayout(rows), g = job.layouts[L], TOPS = XI_GEO[L].TOPS;
  const gap = { 1: 0, 2: nr === 5 ? 90 : 60, 3: nr === 4 && mx < 5 ? 38 : 50, 4: nr === 4 ? 14 : 40, 5: 6 };
  rows.forEach((row, r) => { const n = row.length, step = g.TW + gap[n];
    row.forEach((id, i) => { const t = im.tiles[id]; if (!t) throw new Error('no tile for ' + id);
      const X0 = Math.round((540 + (i - (n - 1) / 2) * step - g.TW / 2 - 60) * S), Y0 = Math.round((TOPS[r] - g.OV - 8) * S), d = t.rgba;
      for (let y = 0; y < t.h; y++) { const Y = Y0 + y; if (Y < 0 || Y >= H) continue;
        for (let x = 0; x < t.w; x++) { const X = X0 + x, o = (y * t.w + x) * 4, a = d[o + 3]; if (!a || X < 0 || X >= W) continue;
          const q = (Y * W + X) * 4; if (a === 255) { px[q] = d[o]; px[q + 1] = d[o + 1]; px[q + 2] = d[o + 2]; } else { const f = a / 255; px[q] += (d[o] - px[q]) * f; px[q + 1] += (d[o + 1] - px[q + 1]) * f; px[q + 2] += (d[o + 2] - px[q + 2]) * f; } } } }); });
  // --- fixture block, bottom left (same metrics as the design's CSS) ---
  const ink = xiColor(K.ink), sub = xiColor(K.sub), acc = xiColor(K.acc), fs = K.name.length <= 11 ? 34 : 28, LH = 1.2102, ASC = 0.96875, X = 58;
  const pTop = 1264 - 12 * LH, iTop = pTop - 15, h3H = Math.max(1.14 * fs, 38), h3Top = iTop - 16 - h3H, h3Base = h3Top + h3H / 2 - LH * fs / 2 + ASC * fs, h2Top = h3Top - fs, h2Base = h2Top + (fs - LH * fs) / 2 + ASC * fs, smBase = h2Top - 10 - 12 * LH + ASC * 12;
  c.put('xb', (job.comp + ' · MATCHDAY').toUpperCase(), X, smBase, 12, acc, 'l', 0.34);
  c.put('xk', K.name, X, h2Base, fs, ink, 'l', -0.03);
  const vw = c.put('xli', 'vs', X, h3Base, fs, acc, 'l', -0.035), nx = X + vw - 0.035 * fs + 2 + 10, room = 350 - (nx - X) - (im.opp ? 48 : 0);
  let ofs = fs, ow = c.width('xl', job.opp, ofs, -0.035); if (ow > room) { ofs = ofs * room / ow; ow = room; }
  c.put('xl', job.opp, nx, h3Base, ofs, ink, 'l', -0.035);
  if (im.opp) c.img(im.opp, nx + ow + 10 + 19, h3Top + h3H / 2, 38, 38, 1, null, K.light ? null : { r: 1.5, gain: 3, a: 0.85 });
  c.box(X, iTop, X + 64, iTop + 3, acc, 1);
  c.put('xb', (job.date + ' · ' + job.shape).toUpperCase(), X, pTop + ASC * 12, 12, sub, 'l', 0.3);
  return job.png ? c.encode() : encodeJPEG(px, W, H, 92);
}

// ===== From an ESPN match summary to a card job. Returns { ok:false, why } whenever the card would not be perfect: the post then goes out as text. =====
// xiJob(summary, teamId, M) ; M = manifest.json. ESPN data is untrusted: only ids, numbers, the formation and names are read.
const XI_COMP = { 'eng.1': 'Premier League', 'esp.1': 'LaLiga', 'ita.1': 'Serie A', 'ger.1': 'Bundesliga', 'fra.1': 'Ligue 1', 'uefa.champions': 'Champions League', 'uefa.europa': 'Europa League', 'uefa.super_cup': 'UEFA Super Cup' };
const XI_SHORT = { 'Manchester City': 'Man City', 'Manchester United': 'Man United', 'Paris Saint-Germain': 'Paris SG', 'Bayern Munich': 'Bayern', 'Borussia Dortmund': 'Dortmund', 'Bayer Leverkusen': 'Leverkusen', 'Tottenham Hotspur': 'Tottenham', 'Newcastle United': 'Newcastle', 'Internazionale': 'Inter', 'AFC Bournemouth': 'Bournemouth', 'West Ham United': 'West Ham', 'Leeds United': 'Leeds', 'Brighton & Hove Albion': 'Brighton', 'Wolverhampton Wanderers': 'Wolves', 'Atletico Madrid': 'Atlético Madrid', 'Nottingham Forest': "Nott'm Forest", 'Borussia Monchengladbach': 'Gladbach', 'Eintracht Frankfurt': 'Frankfurt' };
const xiDepth = ab => { const s = String(ab || '').toUpperCase(); if (/^G/.test(s)) return 0; if (/^(CD|CB|LB|RB|SW|D\b|LWB|RWB)/.test(s)) return 1; if (/^(DM|CDM)/.test(s)) return 2; if (/^(AM|CAM)/.test(s)) return 4; if (/^(CM|LM|RM|M\b|CM-)/.test(s)) return 3; if (/^(F|CF|ST)$/.test(s)) return 5.5; if (/^(F|CF|ST|LF|RF|LW|RW|W\b)/.test(s)) return 5; return 3; };
const xiSide = ab => { const s = String(ab || '').toUpperCase(); if (/^R/.test(s)) return 0; if (/-R$/.test(s)) return 1; if (/-L$/.test(s)) return 3; if (/^L/.test(s)) return 4; return 2; };
function xiJob(summary, teamId, M, leagueSlug) {
  const club = M.clubs[String(teamId)]; if (!club) return { ok: false, why: 'club has no card' };
  const ros = (summary.rosters || []).find(r => String((r.team || {}).id) === String(teamId)); if (!ros) return { ok: false, why: 'no roster' };
  const st = (ros.roster || []).filter(p => p.starter); if (st.length !== 11) return { ok: false, why: st.length + ' starters' };
  const shape = String(ros.formation || '').split('-').map(Number).filter(n => n > 0);
  if (shape.length < 3 || shape.length > 4 || shape.reduce((a, b) => a + b, 0) !== 10) return { ok: false, why: 'formation "' + (ros.formation || '') + '"' };
  const P = st.map(p => ({ id: String((p.athlete || {}).id), no: String(p.jersey || ''), name: (p.athlete || {}).displayName, d: xiDepth((p.position || {}).abbreviation), s: xiSide((p.position || {}).abbreviation), place: Number(p.formationPlace) || 99 }));
  for (const p of P) { const k = club.players[p.id]; if (!k) return { ok: false, why: 'no portrait: ' + p.name }; if (p.no && k.no && p.no !== k.no) return { ok: false, why: 'number changed: ' + p.name + ' ' + k.no + '→' + p.no }; }
  const gk = P.filter(p => p.d === 0); if (gk.length !== 1) return { ok: false, why: gk.length + ' keepers' };
  const rest = P.filter(p => p !== gk[0]).sort((a, b) => a.d - b.d || a.s - b.s || a.place - b.place), rows = []; let i = 0;
  for (const n of shape) { rows.push(rest.slice(i, i + n).sort((a, b) => b.s - a.s || a.place - b.place).map(p => p.id)); i += n; }   // each line left to right as the viewer sees the pitch
  rows.reverse(); rows.push([gk[0].id]);                                                                                              // attack on top, keeper at the bottom
  if (!xiOK(rows)) return { ok: false, why: 'shape ' + shape.join('-') + ' does not fit the card' };
  const comp = ((summary.header || {}).competitions || [{}])[0], other = (comp.competitors || []).map(c => c.team || {}).find(t => String(t.id) !== String(teamId)) || {};
  const when = new Date(comp.date || Date.now()), mon = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const lg = XI_COMP[leagueSlug] || String(((summary.header || {}).league || {}).name || '').replace(/^\d{4}(-\d{2,4})?\s+/, '').replace(/^(English|Spanish|Italian|German|French)\s+/, '') || 'Matchday';
  const oname = String(other.displayName || other.name || '').trim(); if (!oname) return { ok: false, why: 'no opponent' };
  return { ok: true, club, dir: club.dir, layout: xiLayout(rows), rows, opp: XI_SHORT[oname] || oname, oppLogo: (Array.isArray(M.logos) && /^\d+$/.test(String(other.id)) && M.logos.includes(String(other.id))) ? 'logos/' + other.id + '.png' : null, comp: lg, shape: shape.join('-'),
    date: when.getUTCDate() + ' ' + mon[when.getUTCMonth()] + ' ' + when.getUTCFullYear(), names: rows.map(r => r.map(id => club.players[id].name)) };
}

// ===== Goal card (pure JS, runs in an n8n Code node after the canvas from kart-c2/kaynak/core.js) =====
// renderGoal(job, im, A) -> JPEG bytes, 2160x2700.
//   job: { geo, chip, chiptx, name, no, minute, home:{name,score}, away:{name,score}, comp, at:[x,y] (player layer top-left, design px) }
//   im:  { bg, layer, homeLogo, awayLogo } (decoded PNGs; a missing crest leaves its disc empty)
function goalColor(s) { const m = String(s).match(/^#([0-9a-f]{3,6})$/i); if (!m) return [255, 255, 255]; let h = m[1]; if (h.length === 3) h = [...h].map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); }
function renderGoal(job, im, A) {
  const c = Canvas(A, 2), S = 2, px = c.px, W = c.W, H = c.H, G = job.geo;
  if (im.bg.w !== W || im.bg.h !== H) throw new Error('background is ' + im.bg.w + 'x' + im.bg.h);
  px.set(im.bg.rgba); for (let i = 3; i < px.length; i += 4) px[i] = 255;
  // --- the player: his cut-out layer, scaled 2x with bilinear filtering ---
  const L = im.layer, k = S, X0 = Math.round(job.at[0] * S), Y0 = Math.round(job.at[1] * S), dw = L.w * k, dh = L.h * k, d = L.rgba;
  for (let y = 0; y < dh; y++) { const Y = Y0 + y; if (Y < 0 || Y >= H) continue; const fy = Math.max(0, (y + 0.5) / k - 0.5), y0 = Math.floor(fy), y1 = Math.min(L.h - 1, y0 + 1), ty = fy - y0;
    for (let x = 0; x < dw; x++) { const X = X0 + x; if (X < 0 || X >= W) continue; const fx = Math.max(0, (x + 0.5) / k - 0.5), x0 = Math.floor(fx), x1 = Math.min(L.w - 1, x0 + 1), tx = fx - x0;
      const o00 = (y0 * L.w + x0) * 4, o01 = (y0 * L.w + x1) * 4, o10 = (y1 * L.w + x0) * 4, o11 = (y1 * L.w + x1) * 4;
      const w00 = (1 - tx) * (1 - ty) * d[o00 + 3], w01 = tx * (1 - ty) * d[o01 + 3], w10 = (1 - tx) * ty * d[o10 + 3], w11 = tx * ty * d[o11 + 3], a = w00 + w01 + w10 + w11;
      if (a < 0.5) continue; const f = a / 255, q = (Y * W + X) * 4;
      for (let ch = 0; ch < 3; ch++) { const v = (d[o00 + ch] * w00 + d[o01 + ch] * w01 + d[o10 + ch] * w10 + d[o11 + ch] * w11) / a; px[q + ch] += (v - px[q + ch]) * f; } } }
  // --- scorer: number chip + name, centred under the player ---
  const chip = goalColor(job.chip), chipTx = goalColor(job.chiptx), WHITE = [255, 255, 255];
  const name = String(job.name).toUpperCase(), ns = name.length <= 8 ? 104 : name.length <= 10 ? 88 : 74, no = String(job.no || '');
  const nw = Math.min(c.width('xk', name, ns, -0.04), 860), cw = no ? Math.max(86, c.width('xk', no, 52, -0.04) + 24) : 0, gap = no ? 22 : 0, tot = cw + gap + nw, x0 = 540 - tot / 2, top = G.who;
  if (no) { c.box(x0, top, x0 + cw, top + 86, chip, 1); c.put('xk', no, x0 + cw / 2, top + 43 + c.capOf('xk', 52) / 2, 52, chipTx, 'c', -0.04); }
  c.put('xk', name, x0 + cw + gap, top + 43 + c.capOf('xk', ns) / 2, ns, WHITE, 'l', -0.04, 860);
  // --- minute, in the chip the background already holds ---
  const [mx0, my0, mx1, my1] = G.chip; c.put('xk', String(job.minute) + "'", (mx0 + mx1) / 2, (my0 + my1) / 2 + c.capOf('xk', 46) / 2, 46, chipTx, 'c', -0.03, mx1 - mx0 - 16);
  // --- score row: crests in the discs, names outside, score in the middle ---
  const cy = G.discY, cr = G.crest;
  if (im.homeLogo) c.img(im.homeLogo, G.discL, cy, cr, cr);
  if (im.awayLogo) c.img(im.awayLogo, G.discR, cy, cr, cr);
  const nb = cy + c.capOf('xb', 24) / 2, soft = [255, 255, 255, 0.85];
  c.put('xb', String(job.home.name).toUpperCase(), G.discL - G.discR0 - 18, nb, 24, soft, 'r', 0.08, 200);
  c.put('xb', String(job.away.name).toUpperCase(), G.discR + G.discR0 + 18, nb, 24, soft, 'l', 0.08, 200);
  const sb = cy + c.capOf('xk', 92) / 2;
  c.put('xk', String(job.home.score), 540 - 30, sb, 92, WHITE, 'r', -0.04);
  c.put('xk', '-', 540, sb, 92, [255, 255, 255, 0.45], 'c', 0);
  c.put('xk', String(job.away.score), 540 + 30, sb, 92, WHITE, 'l', -0.04);
  // --- competition line ---
  if (job.comp) c.put('xb', String(job.comp).toUpperCase(), 540, 1300, 15, [255, 255, 255, 0.6], 'c', 0.42, 900);
  return encodeJPEG(px, W, H, 92);
}

// ===== XI card (n8n Code node body; the canvas, the JPEG encoder, xiJob and renderXI are prepended by build_node.js) =====
// In: the card request { kind:'xi', league:'eng.1', event:'<espn event id>', team:'<espn team id>' }.
// Out: binary.card (JPEG) when the card can be made exactly right; otherwise json.xi=false and the post goes out as text.
const H = this.helpers, t0 = Date.now(), c = $input.first().json || {};
const RAW = 'https://raw.githubusercontent.com/yahooistemiom-code/fanalo-xi/main/', UA = { 'User-Agent': 'FanaloMatchDesk/1.0' };
const no = why => [{ json: { xi: false, why: String(why).slice(0, 160), ms: Date.now() - t0 } }];
// ===== Goal card request: { kind:'goal', slug:'esp.1', team:'<espn team id>', player:'<espn athlete id>', minute:"67'"|'90+4', home:{id,name}, away:{id,name}, score:[h,a] } =====
// Everything the card needs was drawn before kick-off (background per club, cut-out per player): only names, score and minute are written now.
if (c.kind === 'goal') {
  try {
    const t = String(c.team), p = String(c.player), mi = String(c.minute || '').replace(/'/g, '');
    if (!/^\d+$/.test(t) || !/^\d+$/.test(p) || !/^\d{1,3}(\+\d{1,2})?$/.test(mi) || !c.home || !c.away || !Array.isArray(c.score)) return no('not a goal request');
    const sc = c.score.map(Number); if (!sc.every(n => Number.isInteger(n) && n >= 0 && n < 30)) return no('score');
    const getJ = async u => { const r = await H.httpRequest({ url: u, json: true, timeout: 20000, headers: UA }); return typeof r === 'string' ? JSON.parse(r) : r; };
    const getB = async u => Buffer.from(await H.httpRequest({ url: u, encoding: 'arraybuffer', timeout: 30000, headers: UA }));
    const M = await getJ(RAW + 'manifest.json'), club = M.clubs[t];
    if (!club || !club.goal) return no('club has no goal card');
    const at = club.goal.players[p], pl = club.players[p];
    if (!at || !pl) return no('no goal portrait for player ' + p);
    const logo = async id => { id = String(id); if (!/^\d+$/.test(id) || !(M.logos || []).includes(id)) return null; try { return decodePNG(await getB(RAW + 'logos/' + id + '.png')); } catch (e) { return null; } };
    const nm = s => { s = String(s || '').trim(); return XI_SHORT[s] || s; };
    const [A, bg, layer, hl, al] = await Promise.all([getJ(RAW + 'fonts.json'), getB(RAW + club.dir + '/goal/bg.png'), getB(RAW + club.dir + '/goal/' + p + '.png'), logo(c.home.id), logo(c.away.id)]);
    A.inter = A.xb;
    const jpg = Buffer.from(renderGoal({ geo: M.goalGeo, chip: club.goal.chip, chiptx: club.goal.chiptx, name: pl.name, no: pl.no, minute: mi, at,
      home: { name: nm(c.home.name), score: sc[0] }, away: { name: nm(c.away.name), score: sc[1] }, comp: XI_COMP[c.slug] || '' },
      { bg: decodePNG(bg), layer: decodePNG(layer), homeLogo: hl, awayLogo: al }, A));
    if (jpg.length < 150000 || jpg.length > 4800000) return no('card size ' + jpg.length);
    return [{ json: { xi: true, goal: true, club: club.name, player: pl.name, bytes: jpg.length, ms: Date.now() - t0 }, binary: { card: await H.prepareBinaryData(jpg, 'goal.jpg', 'image/jpeg') } }];
  } catch (e) { return no('goal error: ' + (e && e.message || e)); }
}
if (c.kind !== 'xi' || !/^\d+$/.test(String(c.event)) || !/^\d+$/.test(String(c.team)) || !/^[a-z.0-9_]+$/.test(String(c.league))) return no('not an xi request');
try {
  const getJ = async u => { const r = await H.httpRequest({ url: u, json: true, timeout: 20000, headers: UA }); return typeof r === 'string' ? JSON.parse(r) : r; };
  const getB = async u => Buffer.from(await H.httpRequest({ url: u, encoding: 'arraybuffer', timeout: 30000, headers: UA }));
  const M = await getJ(RAW + 'manifest.json');
  if (!M.clubs[String(c.team)]) return no('club has no card');
  const sum = await getJ('https://site.api.espn.com/apis/site/v2/sports/soccer/' + c.league + '/summary?event=' + c.event);
  const job = xiJob(sum, c.team, M, c.league);
  if (!job.ok) return no(job.why);
  const A = await getJ(RAW + 'fonts.json'); A.inter = A.xb;
  const dir = RAW + job.dir + '/', ids = job.rows.flat(), im = { bg: decodePNG(await getB(dir + 'bg.png')), tiles: {}, opp: null };
  for (let i = 0; i < ids.length; i += 4) { const part = ids.slice(i, i + 4), bufs = await Promise.all(part.map(id => getB(dir + job.layout + '/' + id + '.png'))); part.forEach((id, k) => { im.tiles[id] = decodePNG(bufs[k]); }); }
  try { if (/^logos\/\d+\.png$/.test(String(job.oppLogo))) im.opp = decodePNG(await getB(RAW + job.oppLogo)); } catch (e) {}   // only crests from our own archive; none there: the name stands alone
  const jpg = Buffer.from(renderXI({ club: job.club, layouts: M.layouts, rows: job.rows, opp: job.opp, comp: job.comp, date: job.date, shape: job.shape }, im, A));
  if (jpg.length < 200000 || jpg.length > 4800000) return no('card size ' + jpg.length);
  return [{ json: { xi: true, club: job.club.name, opp: job.opp, shape: job.shape, layout: job.layout, names: job.names, bytes: jpg.length, ms: Date.now() - t0 }, binary: { card: await H.prepareBinaryData(jpg, 'xi.jpg', 'image/jpeg') } }];
} catch (e) { return no('error: ' + (e && e.message || e)); }
