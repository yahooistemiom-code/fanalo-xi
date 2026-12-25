// Zero-dependency HTML -> 2160x2700 image. Needs only Node 22+ (built-in WebSocket) and a Chrome binary.
// Both are preinstalled on GitHub's ubuntu-latest image, so a run needs no npm/pip install step.
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync, existsSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

export const CHROME = process.env.CHROME || ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].find(existsSync);

export async function launch(bin = CHROME) {
  const dir = mkdtempSync(path.join(tmpdir(), 'kart-'));   // own empty profile: never the user's
  const p = spawn(bin, ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + dir, '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--mute-audio', '--hide-scrollbars', '--force-color-profile=srgb', '--use-mock-keychain', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const url = await new Promise((ok, no) => { let s = ''; const t = setTimeout(() => no(new Error('chrome did not start')), 30000);
    p.stderr.on('data', d => { s += d; const m = /DevTools listening on (ws:\S+)/.exec(s); if (m) { clearTimeout(t); ok(m[1]); } }); p.on('exit', c => no(new Error('chrome exit ' + c))); });
  const ws = new WebSocket(url); await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; });
  let id = 0; const wait = new Map(), on = new Set();
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { const w = wait.get(m.id); wait.delete(m.id); m.error ? w[1](new Error(m.error.message)) : w[0](m.result); } else for (const f of on) f(m); };
  const send = (method, params = {}, sessionId) => new Promise((ok, no) => { wait.set(++id, [ok, no]); ws.send(JSON.stringify({ id, method, params, sessionId })); });
  return {
    pid: p.pid, dir,
    async draw(html, { type = 'jpeg', quality = 92, w = 1080, h = 1350, scale = 2 } = {}) {
      const ms = {}, t0 = performance.now(), { targetId } = await send('Target.createTarget', { url: 'about:blank' }), { sessionId: s } = await send('Target.attachToTarget', { targetId, flatten: true });
      try {
        await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: scale, mobile: false }, s);
        const { frameTree } = await send('Page.getFrameTree', {}, s);
        await send('Page.setDocumentContent', { frameId: frameTree.frame.id, html }, s);
        const r = await send('Runtime.evaluate', { expression: 'window.ready', awaitPromise: true, returnByValue: true }, s);
        if (r.exceptionDetails) throw new Error('page: ' + (r.exceptionDetails.exception?.description || r.exceptionDetails.text));
        // a letter our fonts lack is silently drawn with a system font (a small "š" in a name, another arrow): ask Chrome which fonts it really used
        await send('DOM.enable', {}, s); await send('CSS.enable', {}, s);
        const { root } = await send('DOM.getDocument', { depth: 0 }, s), { nodeIds } = await send('DOM.querySelectorAll', { nodeId: root.nodeId, selector: '[data-fit], [data-font]' }, s), alien = [];
        for (const nodeId of nodeIds) for (const f of (await send('CSS.getPlatformFontsForNode', { nodeId }, s)).fonts) if (!f.isCustomFont) alien.push(f.familyName + ' x' + f.glyphCount);
        const info = { ...r.result.value, alien };
        ms.layout = performance.now() - t0; const t1 = performance.now();
        const shot = await send('Page.captureScreenshot', { format: type, ...(type === 'jpeg' ? { quality } : {}), clip: { x: 0, y: 0, width: w, height: h, scale: 1 }, captureBeyondViewport: false }, s);
        ms.shot = performance.now() - t1; ms.total = performance.now() - t0;
        return { image: Buffer.from(shot.data, 'base64'), info, ms };
      } finally { await send('Target.closeTarget', { targetId }).catch(() => {}); }
    },
    async close() { await send('Browser.close').catch(() => {}); await new Promise(r => p.exitCode !== null ? r() : p.once('exit', r)); rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); }
  };
}
const uri = (f, t) => 'data:' + t + ';base64,' + readFileSync(f).toString('base64');
export function fill(tpl, fonts, job) {   // "<" is escaped so no text can close the script tag
  const css = fonts.map(([n, f, w]) => `@font-face{font-family:${n};font-weight:${w};src:url(${uri(f, 'font/ttf')})}`).join('');
  return tpl.replace('/*FONTS*/', () => css).replace('/*JOB*/', () => JSON.stringify(job).replace(/</g, '\\u003c'));
}
export { uri };
