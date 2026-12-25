// isler.json {name: spec} -> html -> png. Prints one JSON line per card (ciz.mjs). Crests arrive as names ("arsenal") and become files here.
import fs from 'node:fs'; import path from 'node:path'; import { card } from './sablon.mjs'; import { draw } from './ciz.mjs';
const DIR = import.meta.dirname + '/arma/', yok = n => { throw new Error('ARMA YOK ' + n); };
const arma = n => n == null || String(n).includes('/') ? n : [`${DIR}${n}-beyaz.png`, `${DIR}${n}.png`].find(p => fs.existsSync(p)) ?? yok(n);
const duzArma = n => { const p = `${DIR}${n}.png`; return String(n).includes('/') ? n : fs.existsSync(p) ? p : yok(n); }; // the table piece is white: there the crest in its own colours, not the white one
export const hazirla = s => ({ ...s, crest: arma(s.crest), crestDuz: s.an && s.crest ? duzArma(s.crest) : undefined, from: arma(s.from), to: arma(s.to), lose: s.lose && { ...s.lose, crest: arma(s.lose.crest) }, rows: s.rows?.map(([a, b, c]) => [a, b, arma(c)]), tablo: s.tablo && { ...s.tablo, rows: s.tablo.rows.map(([n, a, c, m, p]) => [n, a, duzArma(c), m, p]) }, home: s.home && { ...s.home, crest: arma(s.home.crest) }, away: s.away && { ...s.away, crest: arma(s.away.crest) } });
const [, , f, out] = process.argv, files = [], bad = [];
if (f) { for (const [n, s] of Object.entries(JSON.parse(fs.readFileSync(f)))) try { const p = path.join(out, n + '.html'); fs.writeFileSync(p, card(hazirla(s))); files.push(p); } catch (e) { bad.push({ ad: n, uyari: 'HATA ' + e.message }); }
  for (const x of [...(files.length ? await draw(files, { par: 3, scale: 2 }) : []), ...bad]) console.log(JSON.stringify(x)); }
