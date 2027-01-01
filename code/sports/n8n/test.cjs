// Runs the n8n code outside n8n: node test.cjs replay [days] = the real headlines of the last days, hour by hour; nothing is posted.
const fs = require('fs'), path = require('path'), AF = Object.getPrototypeOf(async function () {}).constructor, real = Date.now();
let OFF = 0; const D = class extends Date { constructor(...a) { a.length ? super(...a) : super(real + OFF); } static now() { return real + OFF; } };
class DT { constructor(ms) { this.ms = ms; } static now() { return new DT(D.now()); } setZone() { return this; } minus(o) { return new DT(this.ms - (o.hours || 0) * 36e5); } p() { return Object.fromEntries(new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(this.ms).map(x => [x.type, x.value])); } toISODate() { const p = this.p(); return `${p.year}-${p.month}-${p.day}`; } get hour() { return +this.p().hour; } get minute() { return +this.p().minute; } }
const cache = {}, http = async o => { if (!(o.url in cache)) { const r = await fetch(o.url, { headers: o.headers, signal: AbortSignal.timeout(20000) }).catch(e => ({ ok: false, status: e.message })); cache[o.url] = r.ok ? await r.text() : new Error('HTTP ' + r.status); } const t = cache[o.url]; if (t instanceof Error) throw t; return o.json ? JSON.parse(t) : t; };
async function run(file, nodes, input, extra = {}) {
  const $ = n => { const v = nodes[n]; return { isExecuted: !!v, all: () => (v || []).map(json => ({ json })), first: () => ({ json: v[0], binary: {} }), last: () => ({ json: v[v.length - 1] }) }; };
  const f = new AF('$', '$input', '$runIndex', '$json', '$execution', 'DateTime', 'Date', '$getWorkflowStaticData', fs.readFileSync(path.join(__dirname, file), 'utf8'));
  return f.call({ helpers: { httpRequest: http, prepareBinaryData: async () => ({}) } }, $, { all: () => (input || [{}]).map(json => ({ json })), first: () => ({ json: input[0] }) }, extra.again ?? 1, (input || [{}])[0], { id: extra.id || '1', resumeUrl: 'http://x' }, DT, D, () => extra.store || {});
}
// one look of the watch with made-up tables, no web: which jobs come out at this hour in New York?
async function looked(fc, hoops, rows, hour, state, news = []) { const keep = OFF, H = +new DT(real).p().hour; OFF = 0; const shift = ((hour - H) * 36e5), move = r => ({ ...r, ...(r.at ? { at: r.at + shift } : {}), ...(r.atildi_ms ? { atildi_ms: r.atildi_ms + shift } : {}), ...(r.ilk_ms ? { ilk_ms: r.ilk_ms + shift } : {}) }), old = Object.assign({}, cache), web = globalThis.fetch; globalThis.fetch = async u => ({ ok: true, text: async () => /soccer\/all\/news/.test(String(u)) ? JSON.stringify({ articles: news.map(a => ({ ...a, published: new Date(Date.parse(a.published) + (hour - H) * 36e5).toISOString() })) }) : '{}' }); for (const k in cache) delete cache[k]; OFF = shift;
  try { const [{ json: r }] = await run('Look.js', { 'Football posts': fc.map(move), 'Basketball posts': hoops.map(move) }, [{ k: 'state', at: 0, story: state || JSON.stringify({ seen: ['x'], run: '1', plan: 2, day: new DT(real + shift - 6 * 36e5).toISODate() }), players: '[]' }, ...rows.map(move)]); return Object.assign(r.jobs, { story: r.story }); } finally { for (const k in cache) delete cache[k]; Object.assign(cache, old); globalThis.fetch = web; OFF = keep; } }
module.exports = { run, looked, http, set: h => { OFF = h * 36e5; } };
if (require.main === module) (async () => {
  if (process.argv[2] !== 'replay') return;
  const days = +process.argv[3] || 7; let row = { k: 'state', at: 0, story: JSON.stringify({ seen: [], run: '1' }) }, n = 0, old = 0, days_ = {}; const fails = new Set();
  for (let h = -24 * days; h <= 0; h += .5) {
    OFF = h * 36e5; const [{ json: r }] = await run('Look.js', {}, [row]); row = { k: 'state', at: r.at, story: r.story };
    for (const l of r.log || []) { if (/was told before/.test(l)) old++; else if (/HTTP|empty/.test(l)) fails.add(l); }
    for (const j of r.jobs) if (j.slot === 'news') { const d = new Date(real + OFF).toISOString().slice(5, 16); days_[d.slice(0, 5)] = (days_[d.slice(0, 5)] || 0) + 1; n++; console.log(d, j.article.who[0].split(' ').pop().padEnd(12), j.article.kinds.join(',').padEnd(18), j.article.src.padEnd(5), j.article.title.slice(0, 105)); } else console.log(new Date(real + OFF).toISOString().slice(5, 16), j.slot, JSON.stringify(j.job).slice(0, 90));
  }
  console.log('stories asked', n, 'told before', old, 'by day', JSON.stringify(days_)); console.log([...fails].join('\n'));
})();
