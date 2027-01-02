// replay: what would the watch have asked about? node test.cjs FEEDS.txt (a dump of the real feeds)
const fs = require('fs'), src = fs.readFileSync(__dirname + '/Look.js', 'utf8').replace('//LISTS', fs.readFileSync(__dirname + '/lists.js', 'utf8'));
const dump = Object.fromEntries(fs.readFileSync(process.argv[2], 'utf8').split('@@@').slice(1).map(b => [b.split('\n')[0].trim(), b.slice(b.indexOf('\n'))]));
const A = Object.getPrototypeOf(async function () {}).constructor;
(async () => {
  let st = { seen: [], day: '' }, n = 0; const RD = Date, t0 = RD.parse('2026-12-29T12:00:00Z'), t1 = RD.parse('2027-01-02T06:00:00Z'), posts = [];
  for (let t = t0; t < t1; t += 30 * 6e4) {
    class D extends RD { constructor(...a) { a.length ? super(...a) : super(t); } static now() { return t; } }
    const rows = [{ k: 'state', story: JSON.stringify(st) }, ...posts], $ = k => ({ all: () => rows.map(json => ({ json })), isExecuted: false }), DateTime = { now: () => ({ setZone: () => ({ minus: () => ({ toISODate: () => new RD(t - 10 * 36e5).toISOString().slice(0, 10) }) }) }) };
    const helpers = { httpRequest: async o => { const x = dump[o.url]; if (!x) throw new Error('not in the dump'); return x.split(/(?=<item[\s>])/).filter((p, i) => !i || RD.parse((p.match(/<pubDate>([^<]*)/) || [])[1]) <= t).join(''); } };
    const r = (await new A('$', 'DateTime', 'Date', src).call({ helpers }, $, DateTime, D))[0].json; st = JSON.parse(r.story);
    for (const j of r.jobs) { n++; console.log(new RD(t).toISOString().slice(5, 16), j.article.game, '|', j.article.who.join(','), '|', j.article.kinds.join(','), '|', j.article.title.slice(0, 95), '| img', !!j.article.img, '| text', j.article.text.length); }
  }
  console.log(n, 'stories asked; memory', JSON.stringify(st).length, 'letters');
})();
