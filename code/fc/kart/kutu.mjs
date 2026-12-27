// isler.json {name: spec} -> html -> png. Prints one JSON line per card (ciz.mjs). Crests arrive as names ("arsenal") and become files here.
// klasik: true = the old look (klasik.mjs, Derin 26 December 2026). A 'cift' is ONE post with TWO photos: name.png and name-2.png, their warnings come back as one line
import fs from 'node:fs'; import path from 'node:path'; import { card } from './sablon.mjs'; import { kart as klasikKart, ikili } from './karakter.mjs'; import { draw } from './ciz.mjs';
const DIR = import.meta.dirname + '/arma/', yok = n => { throw new Error('ARMA YOK ' + n); };
const arma = n => n == null || String(n).includes('/') ? n : [`${DIR}${n}-beyaz.png`, `${DIR}${n}.png`].find(p => fs.existsSync(p)) ?? yok(n);
const duzArma = n => { const p = `${DIR}${n}.png`; return String(n).includes('/') ? n : fs.existsSync(p) ? p : yok(n); }; // the table piece is white: there the crest in its own colours, not the white one
const konu = n => { const p = `${import.meta.dirname}/konu/${n}.jpg`; if (n == null) return n; const q = String(n).includes('/') ? n : p; if (!fs.existsSync(q)) throw new Error('KONU FOTOSU YOK ' + n); return q; };   // never silently without the ring: that is how the police photo got lost (Doku, 25 Dec night)
export const hazirla = s => ({ ...s, konu: konu(s.konu), crest: s.carpi ? duzArma(s.crest) : arma(s.crest), crestDuz: s.an && s.crest ? duzArma(s.crest) : undefined, from: arma(s.from), to: arma(s.to), lose: s.lose && { ...s.lose, crest: arma(s.lose.crest) }, kim: s.kim?.map(k => ({ ...k, crest: arma(k.crest) })), rows: s.rows?.map(([a, b, c]) => [a, b, arma(c)]), tablo: s.tablo && { ...s.tablo, rows: s.tablo.rows.map(([n, a, c, m, p]) => [n, a, duzArma(c), m, p]) } });
// ---- old look: crests in their own colours, as Derin approved them. Only crests that are black or navy become white on the dark box
const KOYU = ['juventus', 'tottenham-hotspur', 'swansea-city', 'derby-county'], RENK = JSON.parse(fs.readFileSync(import.meta.dirname + '/renk.json')), KULUP = JSON.parse(fs.readFileSync(import.meta.dirname + '/kulup.json')), kucukArma = n => KOYU.includes(n) ? arma(n) : duzArma(n);
const amblem = n => { if (n == null || String(n).includes('/')) return n ?? undefined; const p = `${import.meta.dirname}/amblem/${n}.png`; return fs.existsSync(p) ? p : undefined; };
export function klasikHazirla(s) {
  const c = s.crest, o = { ...s, amblem: amblem(s.amblem), konu: konu(s.konu), olay: konu(s.olay), lose: s.lose && { ...s.lose, ...(s.lose.crest ? { crest: kucukArma(s.lose.crest) } : {}) }, maclar: s.maclar?.map(([a, ...r]) => [kucukArma(a), ...r]), yol: s.yol?.map(r => ({ ...r, crest: kucukArma(r.crest) })) };
  if (s.t === 'cift' && c) { if (!KULUP[c] && !RENK[c]) throw new Error('RENK YOK ' + c); return { ...o, crest: KULUP[c] ? duzArma(c) : arma(c), renk: RENK[c], kulup: KULUP[c] }; }   // the club's photo: its crest on its own colour
  if (c && ['arma', 'soz', 'soru'].includes(s.t)) { delete o.crest; o.arma = s.beyaz === 1 && s.t === 'arma' || KOYU.includes(c) ? arma(c) : duzArma(c); }
  if (s.t === 'liste') o.rows = s.rows.map(([a, b, k]) => [a, b, kucukArma(k)]); if (s.t === 'tablo') o.rows = s.rows.map(([n, a, k, ...v]) => [n, a, kucukArma(k), ...v]); return o;
}
/** spec -> [html, html of the second photo] */
export const sayfalar = s => !s.klasik ? [card(hazirla(s))] : s.t === 'cift' ? ikili(klasikHazirla(s)).map(klasikKart) : [klasikKart(klasikHazirla(s))];
const [, , f, out] = process.argv, files = [], bad = [], iki = {};
if (f) { for (const [n, s] of Object.entries(JSON.parse(fs.readFileSync(f)))) try { sayfalar(s).forEach((h, i) => { const ad = i ? `${n}-2` : n, p = path.join(out, ad + '.html'); if (i) iki[ad] = n; fs.writeFileSync(p, h); files.push(p); }); } catch (e) { bad.push({ ad: n, uyari: 'HATA ' + e.message }); }
  const R = files.length ? await draw(files, { par: 3, scale: 2 }) : []; for (const x of R) if (iki[x.ad]) { const a = R.find(y => y.ad === iki[x.ad]); if (x.uyari) a.uyari = [a.uyari, '2. FOTO ' + x.uyari].filter(Boolean).join(' | '); a.iki = 1; }
  for (const x of [...R.filter(x => !iki[x.ad]), ...bad]) console.log(JSON.stringify(x)); }
