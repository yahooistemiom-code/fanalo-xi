// WHERE THINGS GO. These functions run inside the card page and measure the real cut-outs of THIS card (hair, ear, shoulder), so the place is found per photo and never fixed.
// Derin's rules of 25 December 2026, section A (circle), 10/11 (crest beside the head), 14 (table never on a man). If no place obeys them all, the card says so in <title> and the box takes another photo.
/** the ring is 41-44 % of the card's width, always (Derin, 25 Dec night: 33-37 % was too small, 40 % is what he liked). Radii that are tried */
export const YARICAP = [236, 232, 228, 224];
const G = 4;                                                          // 1 grid step = 4 card px
/** how far he may slide to the middle before the photo ends. yan = side of the ring or crest: 1 right, -1 left */
export function kaySinir(yan) { let k = 400; for (const f of document.querySelectorAll('[data-end] img')) { const s = f.style, l = parseFloat(s.left), w = parseFloat(s.width); k = Math.min(k, yan > 0 ? -l : l + w - 1080); } return Math.max(0, k); }
/** how far his face will stand from the middle when ring or crest ends at `kenar` (Derin, 25 Dec: the crest went right, but the man stayed at 362) */
export function sapma(yan, kenar, yuz, D) { const uz = yan > 0 ? 540 - yuz : yuz - 540, bos = yan > 0 ? 1032 - kenar : kenar - 48; return Math.max(0, uz - Math.max(0, Math.min(uz, bos, D)) - 45); } // 45 px off is not seen, and it buys a bigger ring
/** alpha of the main man (or any <img> that lies on the card) on the card grid 270 x 338 */
export function siluet(L) {
  const c = document.createElement('canvas'); c.width = 270; c.height = 338; const x = c.getContext('2d', { willReadFrequently: true });
  for (const m of L) { const s = m.style, W = parseFloat(s.width) / 4; x.drawImage(m, parseFloat(s.left) / 4, parseFloat(s.top) / 4, W, W * m.naturalHeight / m.naturalWidth); }
  const d = x.getImageData(0, 0, 270, 338).data, a = new Uint8Array(270 * 338); for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3]; return a;
}
/** the piece of a cut-out that hangs on the face, above row `alt`: head with hair. yan = how far beside the face it may go (face widths) */
export function kafaParca(A, w, h, [fx, fy, fw, fh], alt, yan = 1.25) {
  const m = new Uint8Array(w * h), q = [], son = Math.min(h - 1, Math.floor(alt)), hx = fx + fw / 2, L = Math.max(0, Math.floor(hx - yan * fw)), R = Math.min(w - 1, Math.ceil(hx + yan * fw));
  for (let y = Math.max(0, Math.floor(fy + .08 * fh)); y <= Math.min(son, fy + .6 * fh); y++) for (let x = Math.max(L, Math.floor(hx - .3 * fw)); x <= Math.min(R, hx + .3 * fw); x++) { const i = y * w + x; if (A[i] > 127 && !m[i]) { m[i] = 1; q.push(i); } }
  while (q.length) { const i = q.pop(), x = i % w, y = i / w | 0; for (const [X, Y] of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) { if (X < L || X > R || Y < 0 || Y > son) continue; const j = Y * w + X; if (!m[j] && A[j] > 127) { m[j] = 1; q.push(j); } } }
  let ust = son, sol = [], sag = []; for (let y = son; y >= 0; y--) { let a = -1, b = -1; for (let x = L; x <= R; x++) if (m[y * w + x]) { if (a < 0) a = x; b = x; } sol[y] = a; sag[y] = b; if (a >= 0) ust = y; }
  return { m, ust, sol, sag, L, R, son };
}
/** the small man inside the ring, all in ring radii: face width, how far the hair comes out over the ring, shift to the side */
export function yuvarlakIci(o, img) {
  const q = 36 / o.yuz[2], w = Math.max(8, Math.round(o.w * q)), h = Math.max(8, Math.round(o.h * q)), c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0, w, h);
  const d = x.getImageData(0, 0, w, h).data, A = new Uint8Array(w * h); for (let i = 0; i < A.length; i++) A[i] = d[i * 4 + 3];
  const yuz = o.yuz.map(v => v * q), [fx, fy, fw, fh] = yuz, hx = fx + fw / 2, kas = fy + .34 * fh, T = kafaParca(A, w, h, yuz, kas), r0 = 1 - (o.halka + 2) / 250, V = [];
  const dolu = (X, Y) => { const a = Math.round(X), b = Math.round(Y); return a >= 0 && b >= 0 && a < w && b < h && (o.govde || A[b * w + a] > 127); };
  for (const F of o.govde ? [.46, .43, .5, .54, .58] : [.72, .78, .84, .9, .96, .66, .6]) for (const up of [.15, .11, .19, .07, .23]) for (const sh of [0, .06, -.06, .12, -.12]) {
    const s = F / fw, X = gx => (gx - hx) * s + sh, Y = gy => (gy - T.ust) * s - 1 - up, geri = (a, b) => [(a - sh) / s + hx, (b + 1 + up) / s + T.ust]; let iyi = true;
    for (const [gx, gy] of [[hx - .6 * fw, kas], [hx + .6 * fw, kas], [hx - .6 * fw, fy + .7 * fh], [hx + .6 * fw, fy + .7 * fh], [hx - .35 * fw, fy + 1.05 * fh], [hx + .35 * fw, fy + 1.05 * fh], [T.sol[T.son], kas], [T.sag[T.son], kas]]) if (Math.hypot(X(gx), Y(gy)) > r0) iyi = false;   // face, ears and chin stay inside; only hair and forehead come out
    if (!iyi) continue;
    let bos = 0, yan = 0; const n = 45; for (let i = 0; i <= n; i++) { const a = (20 + 140 * i / n) / 57.2958; for (const R of [r0, r0 - .05]) if (!dolu(...geri(Math.cos(a) * R, Math.sin(a) * R))) { const der = 20 + 140 * i / n; if (der >= 35 && der <= 145) bos++; else yan++; } }   // he fills the whole lower arc
    if (o.govde) for (let i = 0; i < 24; i++) { const a = i * 15 / 57.2958, [gx, gy] = geri(Math.cos(a) * r0, Math.sin(a) * r0); if (gx < 0 || gy < 0 || gx > w - 1 || gy > h - 1) bos++; }
    V.push({ F, up, sh, bos, yan, bedel: bos * 100 + yan * .12 + Math.abs(F - (o.govde ? .46 : .72)) * 5 + Math.abs(up - .15) * 5 + Math.abs(sh) * 4 });
  }
  V.sort((a, b) => a.bedel - b.bedel); const v = V[0] ?? null;
  // only his hair and forehead may lie over the ring: a mask of the head piece, a little wider for loose hair, without anything else (hand, hood, coat)
  const z = document.createElement('canvas'); z.width = w; z.height = h; const y = z.getContext('2d'), I = y.createImageData(w, h); let genis = 0;
  for (let b = 0; b <= T.son; b++) for (let a = 0; a < w; a++) { let v = 0; for (let j = -3; j <= 3 && !v; j++) for (let i = -3; i <= 3; i++) { const X = a + i, Y = b + j; if (X >= 0 && Y >= 0 && X < w && Y < h && T.m[Y * w + X]) { v = 1; break; } } const i = b * w + a; if (v && (T.m[i] || A[i] <= 127)) I.data[i * 4 + 3] = 255; }
  for (let b = T.ust; b <= T.son; b++) genis = Math.max(genis, (T.sag[b] - T.sol[b]) / Math.max(fw, .74 * fh)); y.putImageData(I, 0, 0);
  return { v, A, w, h, q, yuz, T, kas, genis, maske: z.toDataURL() };
}
/** ring size and place: starts behind the main man's hair and ear, a little under the ear, never off the card, never over the words */
export function yuvarlakYeri(o, ic, M, ana, yazi) {
  const [ax, ay, aw, ah] = ana.map(v => v / 4), K = kafaParca(M, 270, 338, [ax, ay, aw, ah], ay + 1.02 * ah), sag = o.yan !== 'sol', { v, T, yuz: [fx, fy, fw, fh], w } = ic, hx = fx + fw / 2, P = [], Y2 = [], B = [], D = kaySinir(sag ? 1 : -1); let en = null, son = {};
  for (let i = 0; i < 90; i++) { const a = i * 2.39996, u = Math.sqrt((i + .5) / 90); P.push([((.52 * fw * u * Math.cos(a)) * v.F / fw) + v.sh, ((fy + .5 * fh + .56 * fh * u * Math.sin(a)) - T.ust) * v.F / fw - 1 - v.up]); }
  for (let i = 0; i < 40; i++) B.push([((i % 8 / 7 - .5) * 1.5) * v.F + v.sh, (fy + (1.02 + (i / 8 | 0) * .09) * fh - T.ust) * v.F / fw - 1 - v.up]);
  for (let y = T.ust; y <= T.son; y += 3) for (const x of [T.sol[y], (T.sol[y] + T.sag[y]) / 2, T.sag[y]]) if (T.sol[y] >= 0) Y2.push([(x - hx) * v.F / fw + v.sh, (y - T.ust) * v.F / fw - 1 - v.up]);
  const ort = (L, cx, cy, r) => { let n = 0; for (const [a, b] of L) { const X = Math.round((cx + a * r) / 4), Y = Math.round((cy + b * r) / 4); if (X >= 0 && Y >= 0 && X < 270 && Y < 338 && M[Y * 270 + X] > 127) n++; } return n / L.length; };
  const hedef = (ay + .86 * ah) * 4, buyuk = YARICAP[0], enaz = (o.govde ? .34 : .47) * aw * 4 / v.F, not = q => { son[q] = (son[q] ?? 0) + 1; };
  if (enaz > buyuk) return { en, son: { 'ana yuz cok buyuk': 1 } };
  for (const r of YARICAP) { if (r < enaz) continue;
    if (v.F * r / o.yuz[2] > 1.62) { not('kucuk foto'); continue; }
    for (let cy = Math.max(100 + (1 + v.up) * r, hedef - 150); cy <= Math.min(yazi - 22 - r, hedef + 190); cy += 10) for (let d = 0; d < 34; d++) {
      const cx = sag ? 1080 - 26 - r - d * 12 : 26 + r + d * 12; let der = -999; if (sag ? cx < (ax + aw) * 4 : cx > ax * 4) break;
      for (let y = Math.max(0, Math.round(ay + .3 * ah)); y <= K.son; y++) { if (K.sag[y] < 0) continue; const f = y * 4 - cy; if (Math.abs(f) >= r) continue; const u = Math.sqrt(r * r - f * f); der = Math.max(der, sag ? K.sag[y] * 4 + 4 - (cx - u) : cx + u - K.sol[y] * 4); }
      if (der < 12) { not('kafaya degmiyor'); continue; }                                    // it must start BEHIND his hair or ear
      if (!sag && cx - r < 170 && cy - (1 + v.up) * r < 165) { not('logo'); continue; }
      const yk = ort(P, cx, cy, r); if (yk > .02) { not('yuzu kapali'); continue; } const sk = ort(Y2, cx, cy, r); if (sk > .05) { not('saci kapali'); continue; }
      let gor = 0, dol = 0, t = 0; for (let i = 0; i < 60; i++) { const a = i * 6 / 57.2958, X = Math.round((cx + Math.cos(a) * r) / 4), Y = Math.round((cy + Math.sin(a) * r) / 4); if (!(X >= 0 && Y >= 0 && X < 270 && Y < 338 && M[Y * 270 + X] > 127)) gor++; for (const u of [.35, .7]) { t++; const X = Math.round((cx + Math.cos(a) * r * u) / 4), Y = Math.round((cy + Math.sin(a) * r * u) / 4); if (X >= 0 && Y >= 0 && X < 270 && Y < 338 && M[Y * 270 + X] > 127) dol++; } }
      if (gor < 39) { not('halka gizli'); continue; } if (dol / t > (o.govde ? .16 : .27)) { not('govdesi kapali'); continue; } if (o.govde) { let n = 0, k = 0; for (let a = 45; a <= 135; a += 9) for (const u of [.15, .35, .55, .75, .9]) { n++; const X = Math.round((cx + Math.cos(a / 57.2958) * r * u) / 4), Y = Math.round((cy + Math.sin(a / 57.2958) * r * u) / 4); if (X >= 0 && Y >= 0 && X < 270 && Y < 338 && M[Y * 270 + X] > 127) k++; } if (k / n > .06) { not('gogsu kapali'); continue; } } /* the body is the news: chest and belly stay free */ const bk = ort(B, cx, cy, r); if (bk > .22) { not('boynu kapali'); continue; }
      if (der > 78) { not('cok arkada'); continue; }
      const bedel = (236 - r) / 40 + Math.abs(cy - hedef) / 90 + Math.max(0, der - 40) / 25 + Math.max(0, 26 - der) / 30 + 5 * dol / t + 4 * bk + 25 * yk + (60 - gor) / 40 + sk * 6 + Math.max(0, 140 - (cy - (1 + v.up) * r)) / 40 + sapma(sag ? 1 : -1, sag ? cx + r : cx - r, (ax + aw / 2) * 4, D) / 45;
      if (!en || bedel < en.bedel) en = { r, cx, cy, der, yk, sk, bk, dol: dol / t, gor: gor / 60, bedel };
    }
  }
  return { en, son };
}
/** puts the ring on the card and writes what was measured; every broken rule becomes a warning */
export function yuvarlakKur(e, ana, yazi) {
  if (JSON.parse(e.dataset.yuv).konu) { // a thing, not a man: nothing hangs over the ring, a real photo fills it (police lights, a judge's hammer)
    const M = siluet(document.querySelectorAll('img.adam')), [ax, ay, aw, ah] = ana, yan = JSON.parse(e.dataset.yuv).yan === 'sol' ? -1 : 1, K = kafaParca(M, 270, 338, ana.map(v => v / 4), (ay + 1.02 * ah) / 4), hedef = ay + .8 * ah, D = kaySinir(yan); let en = null;
    for (const r of YARICAP) for (let cy = Math.max(96 + r, hedef - 150); cy <= Math.min(yazi - 24 - r, hedef + 170); cy += 10) for (let d = 0; d < 34; d++) {
      const cx = yan > 0 ? 1080 - 30 - r - d * 12 : 30 + r + d * 12; if (yan > 0 ? cx < ax + aw : cx > ax) break; if (yan < 0 && cx - r < 170 && cy - r < 165) continue; let der = -999, n = 0, h = 0;
      for (let y = Math.max(0, Math.round((ay + .2 * ah) / 4)); y <= K.son; y++) { if (K.sag[y] < 0) continue; const f = y * 4 - cy; if (Math.abs(f) >= r) continue; const u = Math.sqrt(r * r - f * f); der = Math.max(der, yan > 0 ? K.sag[y] * 4 + 4 - (cx - u) : cx + u - K.sol[y] * 4); }
      for (let i = 0; i < 120; i++) { const a = i * 2.39996, u = Math.sqrt((i + .5) / 120) * r, X = Math.round((cx + Math.cos(a) * u) / 4), Y = Math.round((cy + Math.sin(a) * u) / 4); if (X >= 0 && Y >= 0 && X < 270 && Y < 338 && M[Y * 270 + X] > 127) { n++; if (u < .55 * r) h++; } }
      if (n / 120 > .2 || h > 4) continue; const bedel = (236 - r) / 40 + Math.abs(cy - hedef) / 110 + (der < 10 ? 1.2 + (10 - der) / 60 : Math.max(0, der - 50) / 25) + n / 20 + sapma(yan, cx + yan * r, ax + aw / 2, D) / 45; if (!en || bedel < en.bedel) en = { r, cx, cy, der, n: n / 120, bedel }; }
    if (!en) { e.remove(); return ['YUVARLAK YERI YOK konu']; } const { r, cx, cy } = en; Object.assign(e.style, { left: cx - r + 'px', top: cy - r + 'px', width: 2 * r + 'px', height: 2 * r + 'px', visibility: 'visible' });
    document.body.dataset.yuvarlak = JSON.stringify({ konu: true, r, cap: +(r / 5.4).toFixed(1), cx: Math.round(cx), cy: Math.round(cy), tepe: Math.round(cy - r), arkada: Math.round(en.der), govdeKapali: +en.n.toFixed(2) }); return []; }
  const o = JSON.parse(e.dataset.yuv), I = [...e.querySelectorAll('.yk')], uy = [], ic = yuvarlakIci(o, I.at(-1)), M = siluet(document.querySelectorAll('img.adam'));
  if (!ic.v) { e.remove(); return ['YUVARLAK KAFA SIGMIYOR']; } if (ic.v.bos) uy.push('YUVARLAK BOS ' + ic.v.bos); if (ic.genis > 2.1) uy.push('YUVARLAK KAFADA EL ' + ic.genis.toFixed(1));
  let { en, son } = yuvarlakYeri(o, ic, M, ana, yazi), d = 0;
  if (!en) { // no room for a big ring: the main man steps aside a little, away from it. His head stays whole and off the edge, the photo still covers the card (Derin, 25 Dec night)
    const yan = o.yan === 'sol' ? -1 : 1, F = [...document.querySelectorAll('[data-end] img')], T = kafaParca(M, 270, 338, ana.map(v => v / 4), (ana[1] + 1.02 * ana[3]) / 4), kenar = yan > 0 ? Math.min(...T.sol.filter(v => v >= 0)) * 4 : Math.max(...T.sag) * 4;
    for (const a of [24, 48, 72, 96]) { const s = -yan * a; if (yan > 0 ? kenar + s < 40 : kenar + s > 1040) break; if (F.some(f => { const l = parseFloat(f.style.left) + s; return l > 0 || l + parseFloat(f.style.width) < 1080; })) break; const M2 = new Uint8Array(M.length), q = s / 4; for (let y = 0; y < 338; y++) for (let x = 0; x < 270; x++) { const X = x - q; if (X >= 0 && X < 270) M2[y * 270 + x] = M[y * 270 + X]; } const A2 = [ana[0] + s, ...ana.slice(1)], y2 = yuvarlakYeri(o, ic, M2, A2, yazi); if (y2.en) { en = y2.en; d = s; ana[0] += s; for (const m of [...F, ...document.querySelectorAll('img.adam')]) m.style.left = parseFloat(m.style.left) + s + 'px'; break; } } }
  if (!en) e.remove(); if (!en) return [...uy, 'YUVARLAK YERI YOK ' + Object.entries(son).sort((a, b) => b[1] - a[1]).map(x => x[0]).slice(0, 3).join(', ')];
  const { r, cx, cy } = en, v = ic.v, s = v.F * r / o.yuz[2], hx = o.yuz[0] + o.yuz[2] / 2, l = r + v.sh * r - hx * s, t = -v.up * r - ic.T.ust / ic.q * s;
  Object.assign(e.style, { left: cx - r + 'px', top: cy - r + 'px', width: 2 * r + 'px', height: 2 * r + 'px', visibility: 'visible' }); for (const m of I) Object.assign(m.style, { left: l + 'px', top: t + 'px', width: o.w * s + 'px' });
  const u = e.querySelector('.ust'), p = I.at(-1); p.style.webkitMaskImage = `url(${ic.maske})`; p.style.webkitMaskSize = '100% 100%'; u.style.visibility = 'visible';
  const tepe = Math.round(cy - (1 + v.up) * r); if (tepe < 90) uy.push('KAFA TASIYOR ' + tepe); e.dataset.yuz = [l + o.yuz[0] * s, t + o.yuz[1] * s, o.yuz[2] * s, o.yuz[3] * s].map(Math.round);
  document.body.dataset.yuvarlak = JSON.stringify({ r, cap: +(r / 5.4).toFixed(1), adamKay: d, cx: Math.round(cx), cy: Math.round(cy), tepe, cikan: +(v.up).toFixed(2), yuz: v.F, kay: v.sh, altBos: v.bos, yanBos: v.yan, arkada: Math.round(en.der), yuzKapali: +en.yk.toFixed(3), gorunen: +en.gor.toFixed(2), govdeKapali: +en.dol.toFixed(2), boyunKapali: +en.bk.toFixed(2), oran: +(v.F * r / ana[2]).toFixed(2), kas: Math.round(cy - r + t + (o.yuz[1] + .34 * o.yuz[3]) * s) });
  return uy;
}
/** club crest beside the main man's head: as big as it goes, a small part of it behind his hair. A white crest touches nobody (it would melt into a white shirt) */
export function armaKur(e, yazi, ana) {
  const M = siluet(document.querySelectorAll('img.adam')), [ax, ay, aw, ah] = ana, oran = e.naturalWidth / e.naturalHeight, beyaz = e.dataset.beyaz === '1', orta = ay + .45 * ah, yan = e.dataset.yan === 'sol' ? -1 : 1, D = kaySinir(yan); let en = null;
  for (let b = +e.dataset.boy || 560; b >= 340; b -= 20) { const w = oran > 1 ? b : b * oran, h = w / oran, W = Math.round(w / 8), H = Math.round(h / 8), c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'); x.drawImage(e, 0, 0, W, H); const d = x.getImageData(0, 0, W, H).data, P = []; for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) if (d[(j * W + i) * 4 + 3] > 150) P.push([(i + .5) * 8 - w / 2, (j + .5) * 8 - h / 2]);
    for (let cy = 64 + h / 2; cy <= yazi - 24 - h / 2; cy += 12) for (let k = 0; k < 30; k++) { const cx = yan > 0 ? 1080 - 34 - w / 2 - k * 12 : 34 + w / 2 + k * 12; if (yan > 0 ? cx < ax + aw / 2 : cx > ax + aw / 2) break; let n = 0; const pay = beyaz ? [[0, 0], [16, 0], [-16, 0], [0, 16], [0, -16]] : [[0, 0]];
      for (const [a, q] of P) for (const [i, j] of pay) { const X = (cx + a + i) / 4 | 0, Y = (cy + q + j) / 4 | 0; if (X >= 0 && Y >= 0 && X < 270 && Y < 338 && M[Y * 270 + X] > 127) { n++; break; } } const ort = n / P.length;
      if (beyaz ? ort > 0 : ort > .14) continue; const bedel = (560 - b) / 50 + Math.abs(cy - orta) / 130 + (beyaz ? k * .02 : Math.abs(ort - .07) * 14) + sapma(yan, cx + yan * w / 2, ax + aw / 2, D) / 40; if (!en || bedel < en.bedel) en = { b, w, h, cx, cy, ort, bedel }; } }
  if (!en) return ['ARMA YERI YOK']; Object.assign(e.style, { left: en.cx - en.w / 2 + 'px', top: en.cy + 'px', width: en.w + 'px', visibility: 'visible' }); const X = e.nextElementSibling; if (X?.dataset?.carpi != null) { const g = .84 * Math.min(en.w, en.h), kol = g <= 260 ? .19 * g : Math.max(38, .19 * 260 - (g - 260) * .055); X.querySelectorAll('path').forEach((p, i) => p.setAttribute('stroke-width', ((kol + (i ? 0 : Math.min(7, .03 * g))) / g * 100).toFixed(2))); X.dataset.kol = Math.round(kol); Object.assign(X.style, { left: en.cx - g / 2 + 'px', top: en.cy - g / 2 + 'px', width: g + 'px', height: g + 'px', visibility: 'visible' }); } document.body.dataset.arma = JSON.stringify({ boy: en.b, ...(X?.dataset?.kol ? { kol: +X.dataset.kol } : {}), gizli: +en.ort.toFixed(3), beyaz, cx: Math.round(en.cx), cy: Math.round(en.cy) }); return [];
}
/** the table piece: only on free ground. people = mask of everybody who matters in the photo; the photo may slide to the side to make room, the main faces stay whole */
export function tabloKur(e, yazi) { // five rows; no free place: narrow, without the games column (the headline says "after 16 games"); still none: the three rows around his club
  // z = the whole photo a little smaller (its lower edge ends in the dark behind the words): room for the table without cutting his hair
  const yok = u => /YERI YOK/.test(u[0] ?? ''), dar = () => { for (const m of e.querySelectorAll('[data-mac]')) { m.nextElementSibling.style.marginLeft = 'auto'; m.style.display = 'none'; } e.style.width = '424px'; for (const s of e.querySelectorAll('[data-sig]')) { s.previousElementSibling.style.marginRight = '8px'; s.previousElementSibling.previousElementSibling.style.width = '50px'; } }; let u = ['TABLO YERI YOK']; const dene = (Z, orta) => { const b = Z.map(z => [tabloYeri(e, yazi, z, true, orta) + (1 - z) * 1.4, z]).sort((p, q) => p[0] - q[0])[0]; if (orta && b[0] >= 90) return false; u = tabloYeri(e, yazi, b[0] < 90 ? b[1] : 1, false, orta); return !yok(u); }, K = [1, .94, .88], KD = [...K, .82]; /* true = only places where he stands near the middle (Derin, 25 Dec night: "Bruno Fernandes çok sağda") */ if (dene(K, true)) return u; const dk = /after \d+ (?:games?|matches|rounds)/i.test(document.querySelector('.stack')?.textContent ?? ''); if (dk) { dar(); if (dene(KD, true)) return u; } if (dene(dk ? KD : K)) return u;
  const S = [...e.children].slice(1), m = S.findIndex(r => r.dataset.m); if (S.length < 5) return u; const b = Math.max(0, Math.min(S.length - 3, m - 1)); S.forEach((r, i) => (i < b || i > b + 2) && r.remove()); if (!dene(KD, true)) dene(KD); return u;
}
export function tabloYeri(e, yazi, z = 1, olc = false, orta = false) {
  const t = document.querySelector('[data-insan]'); if (!t) return ['TABLO INSAN OLCUSU YOK']; const o = JSON.parse(t.dataset.insan); if (z < 1) { const [, b0, , m0] = o.yuzler[0], yc = (b0 - o.t + m0 / 2) * z, t0 = o.t; o.w *= z; o.h *= z; o.t = Math.min(0, 350 - yc); if (o.w < 1080 || o.t + o.h < 1080) return olc ? 99 : ['TABLO YERI YOK kucuk']; for (const a of ['yuzler', 'hepsi']) o[a] = o[a].map(([x, y, k, m]) => [x * z, (y - t0) * z + o.t, k * z, m * z]); o.kafa = o.kafa?.map(q => q.map(v => v * z)); }
  if (Math.max(...o.yuzler.map(q => q[3])) < 118) return olc ? 99 : ['TABLODA ADAM KUCUK ' + Math.round(Math.max(...o.yuzler.map(q => q[3])))]; const h = e.getBoundingClientRect().height, w = e.offsetWidth, c = document.createElement('canvas'), GW = Math.ceil(o.w / 8), GH = 169; c.width = GW; c.height = GH; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(t, 0, o.t / 8, o.w / 8, o.h / 8);
  const d = x.getImageData(0, 0, GW, GH).data, S = new Float64Array((GW + 1) * (GH + 1)); for (let j = 0; j < GH; j++) for (let i = 0, r = 0; i < GW; i++) { r += d[(j * GW + i) * 4 + 3] > 110 && d[(j * GW + i) * 4] > 110 ? 1 : 0; S[(j + 1) * (GW + 1) + i + 1] = S[j * (GW + 1) + i + 1] + r; }
  const say = (a, b, k, l) => { const q = v => Math.max(0, Math.min(GW, Math.round(v / 8))), p = v => Math.max(0, Math.min(GH, Math.round(v / 8))), A = q(a), B = p(b), C = q(a + k), D = p(b + l), z = GW + 1; return (S[D * z + C] - S[B * z + C] - S[D * z + A] + S[B * z + A]) / Math.max(1, (C - A) * (D - B)); }; let en = null, az = 9;
  for (let l = Math.min(0, 0); l >= 1080 - o.w; l -= 24) { let pay = 0, iyi = true; for (const [a, b, k, m] of o.yuzler) { const X = a + l; if (X - .3 * k < 40 || X + 1.3 * k > 1040) iyi = false; if (X - .2 * k < 158 && X + 1.2 * k > 48 && b - .5 * m < 156) iyi = false; pay += X + k / 2; } if ((o.kafa ?? []).some(([a, b]) => a + l < 14 || b + l > 1066)) continue; /* his whole head, hair too, stays on the card */ if (!iyi) continue; pay /= Math.max(1, o.yuzler.length); /* where the faces stand */
    for (const X of [1024 - w, 1024 - w - 40, 56, 96]) for (let Y = Math.max(X < 200 ? 176 : 70, yazi - h - 190); Y <= yazi - 40 - h; Y += 10) { const uz = Math.max(0, Math.abs(pay - (X < 200 ? 750 : 330)) - 25); if (orta && uz > 75) continue; /* faces with their hair are never touched; a shoulder or a sleeve may be, a little */ if (o.hepsi.some(([a, b, k, m]) => a + l + 1.25 * k > X - 14 && a + l - .25 * k < X + w + 14 && b + 1.1 * m > Y - 14 && b - .5 * m < Y + h + 14)) continue; const p = say(X - l, Y, w, h); az = Math.min(az, p); if (p > .14) continue; const bedel = p * 4 + (X < 200 ? 1.2 : 0) + Math.abs(yazi - 62 - h - Y) / 260 + uz / 70; if (!en || bedel < en.bedel) en = { l, X, Y, p, uz, bedel }; } }
  if (olc) return en ? en.bedel : 99; if (!en) return ['TABLO YERI YOK ' + (az > 1 ? 'yuz' : az.toFixed(2))]; for (const m of document.querySelectorAll('[data-end] img')) m.style.left = en.l + 'px'; if (z < 1) { const g = document.querySelector('[data-end]'), m = g.querySelector('img:not([data-tavan])'), t0 = parseFloat(m.style.top); m.style.width = o.w + 'px'; m.style.top = o.t + 'px'; g.dataset.end = Math.round(o.t + o.h); for (const a of ['chin', 'tepe']) g.dataset[a] = Math.round((g.dataset[a] - t0) * z + o.t); } Object.assign(e.style, { left: en.X + 'px', top: en.Y + 'px', right: 'auto', visibility: 'visible' }); document.body.dataset.tabloYer = JSON.stringify({ yan: en.X > 300 ? 'sag' : 'sol', insan: +en.p.toFixed(3), kay: en.l, uz: Math.round(en.uz), z, yuz: Math.round(Math.max(...o.yuzler.map(q => q[3]))), ust: Math.round(en.Y), alt: Math.round(yazi - en.Y - h) }); for (const s of e.querySelectorAll('[data-sig]')) { const n = s.nextElementSibling, q = n.style.display === 'none' ? n.nextElementSibling : n; const R = document.createRange(); R.selectNodeContents(q); if (s.getBoundingClientRect().right > R.getBoundingClientRect().left - 12) return ['TASTI ' + s.textContent]; } return [];
}
/** the middle rule (Derin, 25 Dec: "çok solda"): he and what stands behind him are ONE group. When the ring or the crest leaves room at the edge, everything slides over until the edge is 60 px away or his face is in the middle */
export function ortala(ana) {
  const H = [...document.querySelectorAll('[data-yuv],img[data-arma]')].filter(e => e.style.visibility === 'visible'); if (!H.length) return [];
  const R = H.map(e => e.getBoundingClientRect()), sag = Math.max(...R.map(r => r.right)), sol = Math.min(...R.map(r => r.left)), yuz = ana[0] + ana[2] / 2, yan = (sol + sag) / 2 > yuz ? 1 : -1, F = [...document.querySelectorAll('[data-end] img')];
  let k = yan > 0 ? Math.max(0, Math.min(1032 - sag, 540 - yuz)) : Math.min(0, Math.max(48 - sol, 540 - yuz)); const ist = k;
  for (const f of F) { const r = f.getBoundingClientRect(); k = yan > 0 ? Math.max(0, Math.min(k, -r.left)) : Math.min(0, Math.max(k, 1080 - r.right)); } k = Math.round(k);
  if (k) { for (const e of [...F, ...document.querySelectorAll('img.adam'), ...H, ...document.querySelectorAll('[data-carpi]')]) e.style.left = parseFloat(e.style.left) + k + 'px'; ana[0] += k; for (const a of ['yuvarlak', 'arma']) if (document.body.dataset[a]) { const o = JSON.parse(document.body.dataset[a]); o.cx += k; document.body.dataset[a] = JSON.stringify(o); } }
  document.body.dataset.orta = JSON.stringify({ kay: k, bos: Math.round(yan > 0 ? 1080 - sag - k : sol + k), yuz: Math.round(yuz + k) }); const uz = yan > 0 ? 540 - yuz - k : yuz + k - 540; const yana = JSON.parse(document.body.dataset.yuvarlak ?? '{}').adamKay ? 40 : 0; return uz > 160 + yana || uz > 122 + yana && (yan > 0 ? 1080 - sag - k : sol + k) > 60 ? [`COK ${yan > 0 ? 'SOLDA' : 'SAGDA'} ${Math.round(uz)}`] : []; // his face itself is measured, not only the group
}
/** our logo lies on nobody: no face, no hand, no arm under it (Haaland, 25 Dec night). `ek` = mask of the whole body when only his head was cut out */
export function logoAdam() {
  const e = document.querySelector('.logo'); if (!e) return []; const r = e.getBoundingClientRect(), a = Math.round((r.left - 10) / 4), b = Math.round((r.top - 10) / 4), w = Math.round((r.width + 20) / 4), h = Math.round((r.height + 20) / 4); let en = 0;
  const say = M => { let n = 0; for (let y = b; y < b + h; y++) for (let x = a; x < a + w; x++) if (M[y * 270 + x] > 127) n++; en = Math.max(en, n / (w * h)); };
  const L = [...document.querySelectorAll('img.adam')]; if (L.length) say(siluet(L));
  const f = document.querySelector('[data-end] img:not([data-tavan])'); document.body.dataset.anafoto = f ? [f.style.left, f.style.top, f.style.width].map(v => Math.round(parseFloat(v))).join(',') : ''; document.body.dataset.logoAdam = en.toFixed(3); return en > .015 ? ['LOGO ADAMDA ' + en.toFixed(2)] : [];
}
export const KOD = `const YARICAP = ${JSON.stringify(YARICAP)};\n` + [kaySinir, sapma, siluet, kafaParca, yuvarlakIci, yuvarlakYeri, yuvarlakKur, armaKur, tabloKur, tabloYeri, ortala, logoAdam].map(f => f.toString()).join('\n');
