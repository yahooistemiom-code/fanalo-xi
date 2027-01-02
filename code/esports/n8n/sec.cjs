// real stories for the test flow, chosen by the watch's own rules from fresh feeds. node sec.cjs OUT.json [days]
const fs = require('fs'), A = Object.getPrototypeOf(async function () {}).constructor, L = fs.readFileSync(__dirname + '/Look.js', 'utf8'), lists = fs.readFileSync(__dirname + '/lists.js', 'utf8');
const head = L.slice(L.indexOf('const flat ='), L.indexOf('const names = Object.keys(FEEDS)'));
(async () => {
  const { FEEDS, parse, pick } = await new A(lists + '\n' + head + '\nreturn { FEEDS, parse, pick };')(), out = [], days = Number(process.argv[3] || 14), now = Date.now();
  await Promise.all(Object.entries(FEEDS).map(async ([s, u]) => { try { const r = await fetch(u, { headers: { 'User-Agent': 'FanaloMatchDesk/1.0' }, signal: AbortSignal.timeout(15000) }), L = r.ok ? parse(s, await r.text()) : []; console.log(s, r.status, L.length, 'stories'); for (const x of L) { const p = pick(x); if (p && now - x.at < days * 864e5) out.push({ ...x, text: x.text.slice(0, 7000), first: x.at, who: p.who, game: p.game, kinds: p.kinds, org: p.org, weight: p.weight }); } } catch (e) { console.log(s, e.message); } }));
  out.sort((a, b) => b.weight - a.weight || b.at - a.at); fs.writeFileSync(process.argv[2], JSON.stringify(out)); out.forEach((x, i) => console.log(i, new Date(x.at).toISOString().slice(5, 16), x.src, x.game, x.who.join(','), x.kinds.join('+'), x.weight, '|', x.title.slice(0, 110)));
})();
