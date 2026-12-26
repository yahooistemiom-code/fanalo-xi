// Draws cards: html -> png (2x) with ONE Chrome, no packages. A card is photographed only after it says "ready"; the layout warnings come back with it.
// usage: node ciz.mjs a.html b.html ...   prints one JSON line per card {ad, ms, uyari, golge}; exit 1 when a card has a warning
import { spawn } from 'node:child_process'; import { mkdtempSync, rmSync, writeFileSync, readFileSync } from 'node:fs'; import os from 'node:os'; import path from 'node:path';
export async function draw(files, { par = 3, scale = 2, wait = 20000 } = {}) {
  const tmp = mkdtempSync(path.join(os.tmpdir(), 'kart-')), bin = process.env.CHROME || (process.platform === 'darwin' ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'google-chrome');
  const ch = spawn(bin, ['--headless=new', '--remote-debugging-pipe', `--user-data-dir=${tmp}`, '--no-first-run', '--disable-extensions', '--hide-scrollbars', '--allow-file-access-from-files', '--force-color-profile=srgb', ...(process.platform === 'linux' ? ['--no-sandbox'] : []), 'about:blank'], { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] });
  let id = 0, buf = []; const open = new Map(), dead = new Promise((_, no) => ch.once('exit', c => no(new Error('chrome kapandi ' + c)))); dead.catch(() => 0);
  ch.stdio[4].on('data', d => { let i; while ((i = d.indexOf(0)) >= 0) { buf.push(d.subarray(0, i)); const m = JSON.parse(Buffer.concat(buf).toString()); buf = []; d = d.subarray(i + 1); const p = open.get(m.id); if (p) { open.delete(m.id); m.error ? p[1](new Error(m.error.message)) : p[0](m.result); } } if (d.length) buf.push(d); });
  const cmd = (method, params = {}, sessionId) => Promise.race([dead, new Promise((ok, no) => { open.set(++id, [ok, no]); ch.stdio[3].write(JSON.stringify({ id, method, params, sessionId }) + '\0'); })]);
  const out = [], todo = files.map((f, i) => [f, i]);
  const one = async () => {
    const { targetId } = await cmd('Target.createTarget', { url: 'about:blank' }), { sessionId: s } = await cmd('Target.attachToTarget', { targetId, flatten: true });
    await cmd('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1350, deviceScaleFactor: scale, mobile: false }, s);
    for (let job; (job = todo.shift());) {
      const [f, i] = job, t0 = Date.now(); let r = {};
      const boy = /<meta name="boy" content="(\d+)x(\d+)">/.exec(readFileSync(f, 'utf8')) ?? [0, 1080, 1350]; await cmd('Emulation.setDeviceMetricsOverride', { width: +boy[1], height: +boy[2], deviceScaleFactor: scale, mobile: false }, s);
      await cmd('Page.navigate', { url: 'file://' + encodeURI(path.resolve(f)) }, s);
      const js = async e => (await cmd('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }, s)).result?.value;
      while (Date.now() - t0 < wait) { r = JSON.parse(await js(`JSON.stringify({u:location.href,ok:document.body?.dataset.ready,uyari:document.title,golge:document.querySelector('[data-shade]')?.dataset.sonuc,tavan:document.body?.dataset.tavan,armaust:document.body?.dataset.armaust,tabloYer:document.body?.dataset.tabloYer,orta:document.body?.dataset.orta,yuvarlak:document.body?.dataset.yuvarlak,arma:document.body?.dataset.arma,yaziIzi:document.body?.dataset.yaziIzi,anafoto:document.body?.dataset.anafoto,logoAdam:document.body?.dataset.logoAdam,satir:document.body?.dataset.satir})`) || '{}'); if (r.ok && r.u !== 'about:blank') break; await new Promise(z => setTimeout(z, 25)); }
      const png = Buffer.from((await cmd('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true }, s)).data, 'base64'), o = f.replace(/\.html$/, '.png');
      writeFileSync(o, png); out[i] = { ad: path.basename(f, '.html'), ms: Date.now() - t0, uyari: r.ok ? r.uyari : 'CALISMADI ' + r.uyari, golge: r.golge, tavan: r.tavan, armaust: r.armaust, tabloYer: r.tabloYer, yuvarlak: r.yuvarlak, arma: r.arma, orta: r.orta, yaziIzi: r.yaziIzi, anafoto: r.anafoto, logoAdam: r.logoAdam, satir: r.satir };
    } };
  try { await Promise.all(Array.from({ length: Math.min(par, files.length) }, one)); } finally { ch.kill('SIGKILL'); await new Promise(z => setTimeout(z, 80)); try { rmSync(tmp, { recursive: true, force: true, maxRetries: 5, retryDelay: 60 }); } catch {} }
  return out;
}
if (process.argv[1] && path.resolve(process.argv[1]) === new URL(import.meta.url).pathname) { const r = await draw(process.argv.slice(2)); for (const x of r) console.log(JSON.stringify(x)); process.exit(r.some(x => x.uyari) ? 1 : 0); }
