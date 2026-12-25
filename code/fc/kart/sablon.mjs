// All card templates. One spec (plain data) in, one HTML page out. Fonts, shade and edges: motor.mjs.
// Rules (Derin, 25 Dec): the photo stays visible down to the waist, words take the lowest third at most, no flat colour ground,
// one photo + circle instead of two photos side by side, W green / L red, every name in a list has its crest, quotes look like the old quote card.
// photo object: { dosya, kesik?, zemin?, w, h, yuz:[x,y,w,h], kafa_ust?, kafa_x? }   **words** = accent colour
import * as M from './motor.mjs';
const { photo, through, place, man, crest, circle, words, lines, by, stack, autoShade, logo, quote, esc, C } = M;
const file = p => `file://${encodeURI(p)}`;
const ic = (p, h) => `<img src="${file(p)}" style="position:static;height:${h}px;max-width:${h * 1.15}px;object-fit:contain;flex:none">`;
const big = (n, s, col = '#fff', st = '') => `<div class="num" style="font-size:${s}px;line-height:.76;letter-spacing:-.025em;color:${col};${st}">${esc(n)}</div>`;
const flex = (h, st = '') => `<div style="display:flex;align-items:center;width:952px;${st}">${h}</div>`;
const gapper = '<div style="flex:1"></div>';
const cap = (t, s = 32, st = '') => `<div class="head" style="font-size:${s}px;line-height:1;text-transform:uppercase;letter-spacing:-.005em;white-space:nowrap;${st}">${esc(t)}</div>`;
const cell = (n, t, { size, col = '#fff', w, lab = 34 }) => `<div style="flex:none;width:${w}px;text-align:center">${big(n, size, col)}${cap(t, lab, 'margin-top:20px')}</div>`;
const info = (s, size = 34) => s.by ? by(s.by[0], s.by[1], { size }) : '';
// where the camera stands: the photo must reach the very bottom of the card, so the shirt is behind the words.
// order: wanted size and head height -> lower the head (only into real space the file has above it, at most `drop`) -> move closer, at most `max` times
const stand = (f, { cx = 540, top = 120, face = 215, low = 1352, max = 1.75, keep = false, drop = 235 } = {}) => {
  const hx = f.kafa_x ?? f.yuz[0] + f.yuz[2] / 2, ht = f.kafa_ust ?? f.yuz[1] - f.yuz[3] * .35, w = f.yuz[2];
  let k = Math.max(face / w, cx / hx, (1080 - cx) / (f.w - hx)), t; const end = Math.max(k, face * max / w);
  for (;; k *= 1.01) { const hi = keep ? top : Math.max(Math.min(drop, ht * k), 46), lo = keep ? top : Math.min(top, hi); t = Math.min(hi, Math.max(lo, low - (f.h - ht) * k)); if ((f.h - ht) * k + t >= low || k * 1.01 > end) break; }
  return place(f, { cx, top: t, face: k * w });
};
const solo = (f, o = {}) => stand(f, o);
// the circle rule: big head left, ring behind his hair, the small head comes out over the ring, lavender inside
const RING = { cx: 772, cy: 335, r: 218, face: .74, up: .28, bg: C.lav };
const BODY = { cx: 838, cy: 318, r: 222, face: .45, up: .22, bg: null };                         // when the body is the story: chest in the ring, his own background
const duo = (f, g, { dim = 1, ring = {} } = {}) => {                                    // a closer head moves right and pushes the ring along, so it stays behind his hair
  const a = { top: 125, face: 238, drop: 190 }, want = stand(f, { cx: 385, ...a }).k * f.yuz[2], dx = want - 238, p = stand(f, { cx: 385 + dx * .42, ...a }), r = { ...RING, ...ring };
  r.cy += (p.t + (f.kafa_ust ?? f.yuz[1] - f.yuz[3] * .35) * p.k - 125) * .8;
  const cx = Math.min(r.cx + dx * .85, 1080 - r.r - 20), L = p.l + (f.yuz[0] + f.yuz[2]) * p.k, R = cx - r.face * r.r / 2;      // main face right edge, small face left edge
  if (R < L + 8) M.warn.push(`YUZLER CARPISIYOR ${Math.round(R - L)}`); if (r.face * r.r / g.yuz[2] > 1.62) M.warn.push('KUCUK YUVARLAK FOTO');
  return photo(f, p, { dim }) + circle(g, { ...r, cx }) + man(f, p, `filter:brightness(${dim}) saturate(1.08) contrast(1.04);`); };
const shade = autoShade();
// a piece of the league table, like a clipping: his club in the middle and marked. It stands on the right, just above the words (the page moves it there after measuring them). rows: [place, name, crest, games, points]
const tablo = t => { const hc = 'text-align:center;flex:none;', gri = '#6B6A78';
  return `<div data-tablo="1" class="in" style="position:absolute;right:56px;top:600px;width:468px;border-radius:24px;overflow:hidden;background:#fff;color:#12121C;padding:0 0 8px"><div style="display:flex;align-items:center;height:50px;padding:0 20px;font-size:23px;font-weight:600;color:${gri}"><span>${esc(t.ad)}</span><span style="${hc}width:56px;margin-left:auto">MP</span><span style="${hc}width:62px">PTS</span></div>${t.rows.map(([n, ad, c, mp, p], i) => { const k = i === t.m; return `<div style="display:flex;align-items:center;height:${k ? 66 : 54}px;padding:0 20px;font-size:${k ? 34 : 30}px;font-weight:${k ? 800 : 600};${k ? `background:${C.lav};color:#0A0A14` : i && i !== t.m + 1 ? 'border-top:2px solid #ECEBF2' : ''}"><span style="width:52px;flex:none;color:${k ? '#0A0A14' : gri}">${n}</span><span style="width:46px;flex:none;display:flex;justify-content:center;margin-right:12px">${ic(c, k ? 44 : 36)}</span><span data-sig="1" style="white-space:nowrap">${esc(ad)}</span><span style="${hc}width:56px;margin-left:auto;font-weight:${k ? 700 : 500}">${mp}</span><span style="${hc}width:62px;font-weight:800">${p}</span></div>`; }).join('')}</div>`; };
export const T = {
  // ---- one man beats a whole team: his number behind his head, the team small with its crest
  kiyas: s => { const f = s.man, len = String(s.n).length, one = len === 1, p = stand(f, { cx: one ? 370 : 540, top: len > 2 ? 390 : 325, face: 232, keep: true });   // one digit stands beside the head, never hidden behind it
    return photo(f, p, { dim: .72, tint: s.tint }) + words([s.n], one ? { x: 500, y: 110, width: 540, max: 760, font: 'num', align: 'left', lh: .76, color: C.lav } : { x: 40, y: len > 2 ? 160 : 95, width: 1000, max: 860, font: 'num', align: 'center', lh: .76, track: -.05, color: C.lav }) + man(f, p) + shade +
      stack([flex(`${lines(s.lines, { width: 540 })}${gapper}${ic(s.lose.crest, 122)}${big(s.lose.n, 165, '#fff', 'margin-left:20px')}`), info(s)], { bottom: 66, gap: 30 }) + logo(); },
  cubuk: s => { const f = s.man, p = solo(f), k = Math.max(.3, s.lose.n / s.n), bar = (w, col, h, inner) => `<div style="height:${h}px;width:${w}px;background:${col};display:flex;align-items:center;justify-content:flex-end;padding-right:20px;border-radius:8px">${inner}</div>`;
    return photo(f, p) + shade + stack([lines(s.lines, { max: 78 }), `<div style="width:952px">${bar(952, C.lav, 116, big(s.n, 118, '#0A0A14'))}<div style="display:flex;align-items:center;gap:18px;margin-top:12px">${bar(Math.min(830, 952 * k), '#fff', 78, big(s.lose.n, 80, '#0A0A14'))}${ic(s.lose.crest, 80)}</div></div>`, info(s)], { gap: 24, bottom: 60 }) + logo(); },
  // ---- man v man: the loser sits in the circle, his number smaller
  duello: s => duo(s.man, s.two) + shade + stack([`<div style="display:flex;align-items:flex-end;width:952px">${cell(s.n, s.names[0], { size: 235, col: C.lav, w: 474, lab: 42 })}<div style="flex:none;width:3px;height:200px;background:#ffffff66"></div>${cell(s.lose.n, s.names[1], { size: 165, w: 474, lab: 42 })}</div>`, lines(s.lines, { max: 92 })], { gap: 26, bottom: 58 }) + logo(),
  // ---- quotes: plain, with the person it is about in the circle, or with a club behind
  soz: s => { const f = s.man; let g;
    if (s.two) g = duo(f, s.two, { dim: f.isik || 1, ring: s.body ? BODY : {} });
    else if (s.crest) { const p = stand(f, { cx: 385, top: 135, face: 238 }); g = photo(f, p, { dim: .85, tint: s.tint }) + crest(s.crest, { cx: 760, cy: 345, w: 410 }) + man(f, p); }
    else g = photo(f, solo(f, { face: 235 }), { dim: f.isik || 1 });
    return g + autoShade(.13, 265) + quote(s.lines, s.by[0], s.by[1]) + logo(); },
  // ---- news
  haber: s => duo(s.man, s.two, { dim: s.man.isik || 1 }) + shade + stack([lines(s.lines, { max: 112 }), info(s)], { bottom: 66, gap: 24 }) + logo(),
  arma: s => { const f = s.man, p = stand(f, { cx: 385, top: 165, face: 245 });
    return photo(f, p, { dim: .8, tint: s.tint }) + crest(s.crest, { cx: 735, cy: 375, w: 520 }) + man(f, p) + shade + stack([lines(s.lines, { max: 124 }), info(s)], { bottom: 66, gap: 24 }) + logo(); },
  gecis: s => { const f = s.man; return photo(f, solo(f)) + shade + stack([flex(`${lines(s.lines, { width: 470, max: 104 })}${gapper}${ic(s.from, 142)}<svg width="84" height="60" viewBox="0 0 84 60" style="margin:0 20px"><path d="M0 22h46V4l36 26-36 26V38H0z" fill="${C.lav}"/></svg>${ic(s.to, 158)}`), info(s)], { bottom: 66, gap: 26 }) + logo(); },
  deger: s => { const f = s.man;
    return photo(f, solo(f)) + shade + stack([flex(`<div style="position:relative">${big(s.old, 104, '#D9D8E2')}<div style="position:absolute;left:-10px;right:-10px;top:42%;height:9px;background:${C.red};transform:rotate(-6deg)"></div></div>${big(s.n, 218, s.bad ? C.red : C.lav, 'margin-left:40px')}`, 'align-items:flex-end'), lines(s.lines, { max: 74 }), info(s)], { gap: 24, bottom: 60 }) + logo(); },
  // ---- one word
  kelimeArka: s => { const f = s.man, p = stand(f, { cx: 540, top: 285, face: 200, keep: true });
    return photo(f, p, { dim: .8, tint: s.tint }) + words([s.word], { x: 60, y: 178, width: 960, max: 640, align: 'center', font: 'num', lh: .8, color: C.red, track: -.05 }) + man(f, p) + shade + stack([lines(s.lines, { acc: C.red, max: 104 }), info(s)], { bottom: 66, gap: 24 }) + logo(); },
  kelime: s => { const f = s.man; return photo(f, solo(f, { cx: s.cx || 540, face: s.face || 215 })) + shade + stack([lines([s.word], { max: 300, track: -.03, lh: .84, color: s.bad ? C.red : '#fff' }), s.lines ? lines(s.lines, { max: 96, lh: .9 }) : '', info(s)], { gap: 20, bottom: 66 }) + logo(); },
  // ---- numbers
  rekor: s => { const f = s.man, p = stand(f, { cx: 550, top: 110, face: 225 });                       // only for a man in plain dark clothes
    return photo(f, p, { dim: .88 }) + through(s.n, man(f, p, 'filter:brightness(.92);'), { x: 60, y: 560, width: 960, max: 620, font: 'num', align: 'center', lh: .74, track: -.03 }) + autoShade(.17, 110) + stack([lines(s.lines, { max: 104, width: 820 }), info(s)], { align: 'center', gap: 18, bottom: 66 }) + logo(); },
  // the words stand beside the number only when they stay big there; else the number takes the full width and the words go under it, big (Derin, 25 Dec: "20KG / KILOGRAMS LOST" was too small)
  rakam: s => { const f = s.man, len = String(s.n).length, w = { 1: 200, 2: 340, 3: 450 }[len] || 560, col = s.bad ? C.red : C.lav, yan = (952 - w - 40) / (.64 * Math.max(...s.lines.map(l => l.replaceAll('*', '').length))) >= 76 && len < 4;
    return photo(f, solo(f), { dim: f.isik || 1 }) + shade + stack(yan ? [flex(`${lines([s.n], { width: w, max: 370, font: 'num', lh: .76, color: col })}${lines(s.lines, { width: 952 - w - 40, max: 116, lh: .94 })}`, 'gap:40px'), info(s)] : [lines([s.n], { max: 330, font: 'num', lh: .78, color: col }), lines(s.lines.join(' ').replaceAll('*', '').length <= 24 ? [s.lines.join(' ')] : s.lines, { max: s.lines.join(' ').length <= 10 ? 130 : 96 }), info(s)], { gap: yan ? 28 : 24, bottom: yan ? 66 : 60 }) + logo(); },
  uc: s => { const f = s.man, W = s.cells.length === 2 ? [476, 476] : [340, 290, 322];
    return photo(f, solo(f)) + shade + stack([`<div style="display:flex;align-items:flex-end;justify-content:center;width:100%">${s.cells.map(([n, t], i) => cell(n, t, { size: i ? (String(n).length > 2 ? 172 : 205) : String(n).length > 2 ? 230 : 275, col: i ? '#fff' : C.lav, w: W[i] })).join('<div style="flex:none;width:2px;height:200px;background:#ffffff66"></div>')}</div>`, info(s)], { align: 'center', gap: 34, bottom: 66 }) + logo(); },
  form: s => { const f = s.man, n = s.run.length, w = Math.min(146, (952 - (n - 1) * 14) / n), col = { W: C.green, L: C.red, D: '#8D8C9C' };
    return photo(f, solo(f), { dim: f.isik || 1 }) + shade + stack([lines(s.lines, { max: 78 }), `<div style="display:flex;gap:14px;width:952px;justify-content:space-between">${[...s.run].map(x => `<div class="head" style="width:${w}px;height:${w}px;border-radius:18px;background:${col[x]};display:flex;align-items:center;justify-content:center;font-size:${w * .66}px;line-height:1;color:#fff">${esc(x)}</div>`).join('')}</div>`, info(s)], { gap: 28, bottom: 66 }) + logo(); },
  // ---- before / after: today big, the old picture in the circle, no year on it
  ikiAn: s => duo(s.man, s.two, { ring: s.body ? BODY : {} }) + shade + stack([lines([s.big], { max: 330, font: 'num', lh: .78, color: C.lav }), lines(s.lines, { max: 96 }), info(s)], { gap: 24, bottom: 60 }) + logo(),
  // ---- lists: row = [name, value, crest]; the marked row is lavender (red when bad)
  liste: s => { const f = s.man, m = s.mark ?? 0;
    return photo(f, solo(f, { top: 95, face: 200 })) + autoShade(.14, 210) + stack([lines(s.lines, { max: 74 }), `<div style="width:952px">${s.rows.map(([n, v, c], i) => { const k = i === m; return `<div class="head" style="display:flex;align-items:center;height:${k ? 80 : 62}px;font-size:${k ? 56 : 42}px;text-transform:uppercase;letter-spacing:-.015em;color:${k ? (s.bad ? C.red : C.lav) : '#fff'};${i ? 'border-top:2px solid #ffffff26' : ''}"><span style="width:92px;display:flex;justify-content:center;margin-right:22px">${ic(c, k ? 66 : 48)}</span><span>${esc(n)}</span><span class="num" style="margin-left:auto;font-size:1.14em">${esc(v)}</span></div>`; }).join('')}</div>`], { gap: 14, bottom: 46 }) + logo(); },
  // ---- plain news: one big photo and the headline (fallback) / a place when nobody is named / a result
  sade: s => { const f = s.man; return photo(f, solo(f)) + shade + stack([lines(s.lines, { max: 124 }), info(s)], { bottom: 66, gap: 24 }) + logo(); },
  yer: s => { const f = s.man, k = Math.max(1080 / f.w, 1350 / f.h), y = s.an && f.yuz, w = f.w * k, h = f.h * k, p = { k, l: y ? Math.min(0, Math.max(1080 - w, 540 - (f.orta ?? y[0] + y[2] / 2) * k)) : (1080 - w) / 2, t: y ? Math.min(0, Math.max(1350 - h, (s.tablo ? 350 : 470) - (y[1] + y[3] / 2) * k)) : 0, w, h, enk: y ? 1.8 : undefined };
    return photo(f, p) + shade + stack([y ? '' : `<div style="margin-bottom:4px">${ic(s.crest, 190)}</div>`, lines(s.lines, { max: 124 }), info(s)], { bottom: 66, gap: 24 }) + (s.tablo ? tablo(s.tablo) : y && s.crest ? `<img data-armaust="1" src="${file(s.crest)}" data-duz="${file(s.crestDuz ?? s.crest)}" style="position:absolute;left:60px;top:186px">` : '') + (y ? `<i data-yuzler="${(f.yuzler ?? [f.yuz]).map(q => [p.l + q[0] * k, p.t + q[1] * k, q[2] * k, q[3] * k].map(Math.round)).join(';')}"></i>` : '') + logo(); },
  foto: s => { const f = s.man; return photo(f, place(f, { cx: s.cx || 540, top: s.top ?? 300, face: s.face || 240 })) + logo() + stack(['']); },
};
export const card = s => { if (!T[s.t]) throw new Error('no template: ' + s.t); return M.page(T[s.t](s)); };
