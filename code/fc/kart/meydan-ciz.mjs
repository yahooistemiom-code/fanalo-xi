// one challenge card: node meydan-ciz.mjs job.json OUT_FOLDER   job = { sablon, veri, golge }; the portraits lie in the folder of $PORTRE. Prints {ad, uyari}
import fs from 'node:fs'; import * as T from './meydan.mjs'; import { draw } from './ciz.mjs';
const [, , f, o] = process.argv, k = JSON.parse(fs.readFileSync(f, 'utf8')), p = o + '/meydan.html'; let r;
try { if (!['kadro', 'butce', 'dogumAyi', 'yolcu', 'ikisi', 'beraber', 'eksik', 'kapisma', 'biriGider'].includes(k.sablon)) throw new Error('sablon yok ' + k.sablon); fs.writeFileSync(p, T[k.sablon]({ ...k.veri, golgeKim: k.golge })); [r] = await draw([p], { par: 1, scale: 2 }); } catch (e) { r = { uyari: 'HATA ' + e.message }; }
console.log(JSON.stringify({ ad: 'meydan', uyari: r.uyari ?? '' }));
