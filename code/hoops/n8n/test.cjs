// Runs the n8n code outside n8n with real ESPN data and made-up answers.
const fs = require('fs'), path = require('path'); let L; try { L = require('luxon'); } catch (e) {}
const AF = Object.getPrototypeOf(async function () {}).constructor;
class DT { constructor(ms) { this.ms = ms; } static now() { return new DT(Date.now() + (DT.off || 0)); } setZone() { return this; } minus(o) { return new DT(this.ms - (o.hours || 0) * 36e5); } p() { const f = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(this.ms); return Object.fromEntries(f.map(x => [x.type, x.value])); } toISODate() { const p = this.p(); return `${p.year}-${p.month}-${p.day}`; } get hour() { return +this.p().hour; } get minute() { return +this.p().minute; } }
async function run(file, nodes, json, http, exec = '1') {
  const $ = n => { const v = nodes[n]; return { isExecuted: !!v, all: () => (v || []).map(j => ({ json: j })), first: () => ({ json: v[0], binary: {} }), last: () => ({ json: v[v.length - 1] }) }; };
  const D = class extends Date { static now() { return Date.now() + (DT.off || 0); } };
  const f = new AF('$', '$input', '$runIndex', '$json', '$execution', 'DateTime', 'Date', fs.readFileSync(path.join(__dirname, file), 'utf8'));
  const inp = nodes.State || [json || {}];
  return f.call({ helpers: { httpRequest: http || (async o => (await fetch(o.url, { headers: o.headers })).json()), getBinaryDataBuffer: async () => Buffer.alloc(900000), prepareBinaryData: async b => ({ size: b.length }) } }, $, { all: () => inp.map(j => ({ json: j })), first: () => ({ json: inp[0] }) }, nodes.runIndex || 0, json, { id: exec, resumeUrl: 'https://x.test/r' }, DT, D);
}
module.exports = { run, DT };
if (require.main === module) (async () => {
  let ok = 0, bad = 0; const is = (n, c, x) => { c ? ok++ : bad++; console.log((c ? 'ok   ' : 'WRONG ') + n + (c ? '' : ' ' + JSON.stringify(x).slice(0, 300))); };
  const old = [{ k: 'final:1', players: '["A"]', at: Date.now() - 5e7, story: '' }], seed = [{ k: 'state', at: 1, story: '{}' }];
  // the watch, live
  let r = (await run('Look.js', { State: seed }))[0].json; let st = JSON.parse(r.story);
  console.log('live look:', r.log, r.jobs.map(j => j.slot + ':' + (j.article ? j.article.title : j.try || '')), 'seen', st.seen.length);
  is('nothing older than 45 min', r.jobs.every(j => !j.article || Date.now() - j.article.first < 45 * 6e4), r.jobs);
  const row = { ...r };
  let r2 = (await run('Look.js', { State: [{ k: 'state', at: r.at, story: r.story }] }))[0].json; is('second look finds nothing again', !r2.jobs.length, r2.jobs);
  let r3 = (await run('Look.js', { State: [{ k: 'state', at: Date.now(), story: r.story }] }, null, null, '2'))[0].json; is('second watch stops', r3.stop, r3);
  let r4 = (await run('Look.js', { State: [{ k: 'state', at: Date.now() - 20 * 6e4, story: r.story }] }, null, null, '2'))[0].json; is('dead watch is replaced, memory kept', !r4.stop && !r4.jobs.length, r4);
  is('no memory = nothing', !(await run('Look.js', { State: [{}] }))[0].json.jobs.length);
  // made-up day: big game ends, a 41-point night, an old edited story, a fresh trade
  const t0 = Date.now(), iso = m => new Date(t0 - m * 6e4).toISOString(), team = (a, rec, pts) => ({ records: [{ summary: rec }], leaders: [{ name: 'points', leaders: [{ value: pts }] }] });
  const ev = (id, state, min, a, b) => ({ id, date: iso(min), status: { type: { state, completed: state === 'post' } }, competitions: [{ competitors: [a, b] }] });
  let news = [{ id: 1, type: 'HeadlineNews', headline: 'Sources: Star traded to Clippers', published: iso(3), categories: [{ type: 'athlete', description: 'Big Star' }] }, { id: 2, type: 'HeadlineNews', headline: 'Doncic injures right quad', published: iso(4), categories: [{ type: 'athlete', description: 'Luka Doncic' }] }, { id: 3, type: 'HeadlineNews', headline: 'Team could trade star', published: iso(1), categories: [] }];
  const first = { 1: 12, 2: 700 }; let games = [ev('g1', 'post', 150, team('A', '20-5', 30), team('B', '18-7', 22)), ev('g2', 'post', 160, team('C', '5-20', 41), team('D', '9-16', 20)), ev('g3', 'in', 100, team('E', '9-9', 41), team('F', '9-9', 20)), ev('g0', 'post', 600, team('E', '9-9', 45), team('F', '9-9', 20))];
  const http = async o => /news\?limit/.test(o.url) ? { articles: news } : /sports\/news\//.test(o.url) ? { headlines: [{ headline: 'h', description: 'd', story: 'x'.repeat(300), originallyPosted: iso(first[o.url.split('/').pop()]) }] } : { events: games };
  let a = (await run('Look.js', { State: seed }, null, http))[0].json, J = a.jobs;
  is('fresh trade goes, edited old story and rumour do not', J.filter(j => j.slot === 'news').map(j => j.article.id).join() === '1', J);
  is('40-point night at once, nothing for an ordinary game or one from long ago', J.filter(j => j.slot === 'game').map(j => j.try.join('/') + j.game).join() === 'mile/nightg2', J);
  let b = (await run('Look.js', { State: [{ k: 'state', at: Date.now(), story: a.story }] }, null, http))[0].json; is('no repeats', !b.jobs.filter(j => j.slot !== 'plan').length, b.jobs);
  DT.off = (6.2 - new DT(Date.now()).hour - new DT(Date.now()).minute / 60) * 36e5; const m = [{ k: 'state', at: Date.now() + DT.off, story: a.story }]; is('six in the morning: new watch takes over', !(await run('Look.js', { State: m }, null, http, '5'))[0].json.stop); is('six in the morning: the old one leaves', (await run('Look.js', { State: m, runIndex: 9 }, null, http, '5'))[0].json.stop); DT.off = 0;
  // Plan
  const pl = (rows, job) => run('Plan.js', { 'Shown list': rows, 'Game over': [job] });
  let e = null; try { await pl([], { slot: 'plan' }); } catch (x) { e = x; } is('no list = stop', !!e);
  is('five a day at most', !(await pl(Array.from({ length: 5 }, (_, i) => ({ k: 'n' + i, players: '[]', at: Date.now() })), { slot: 'plan' })).length);
  is('same story once', !(await pl([{ k: 'news:7', story: '7', players: '[]', at: 1 }], { slot: 'news', article: { id: '7' } })).length);
  is('four breaking a day', !(await pl([1, 2, 3, 4].map(i => ({ k: 'news:' + i, story: '' + i, players: '[]', at: Date.now() - 1e6 })), { slot: 'news', article: { id: '7' } })).length); is('news goes out at once: no pause, also after five posts', (await pl([...Array.from({ length: 5 }, (_, i) => ({ k: 'tek:' + i, players: '[]', at: Date.now() - 6e4 }))], { slot: 'news', article: { id: '7' } })).length === 1);
  is('second try only without a card', !(await pl([{ k: 'hot:A', players: '[]', at: Date.now() - 5e6 }], { slot: 'plan', again: true })).length && (await pl([{ k: 'night:1', players: '[]', at: Date.now() - 5e6 }], { slot: 'plan', again: true })).length === 1);
  const pj = (await pl([{ k: 'state', at: Date.now(), story: '{}' }, { k: 'tonight:5', players: '["A B","r123"]', at: Date.now() - 864e5 }], { slot: 'plan' }))[0].json; is('planned post: photo and man rest', pj.job.try.join() === 'plan' && pj.job.used[0] === 'r123' && pj.job.rest[0] === 'A B' && !pj.job.avoid.includes('state'), pj);
  is('40 minutes between two posts', !(await pl([{ k: 'night:1', players: '[]', at: Date.now() - 12e5 }], { slot: 'plan' })).length);
  // the hours of the planned posts, a whole day in steps of ten minutes
  { const keep = DT.off; let st = { run: '1', day: '', seen: [] }, got = []; const nyh = () => { const d = new DT(Date.now() + DT.off).setZone(); return d.hour + d.minute / 60; };
    const start = (6.2 - (() => { DT.off = 0; return nyh(); })()) * 36e5; for (let k = 0; k < 17 * 6; k++) { DT.off = start + k * 6e5; const q = (await run('Look.js', { State: [{ k: 'state', at: Date.now() + DT.off - 6e5, story: JSON.stringify(st) }] }, null, async () => ({ articles: [], events: [], headlines: [] })))[0].json; st = JSON.parse(q.story || '{}'); for (const j of q.jobs) got.push(Math.floor(nyh() * 2) / 2 + (j.again ? 'b' : 'a')); }
    is('two planned posts, each with one second try', got.join() === '13a,14b,19a,20.5b', got); DT.off = keep; }
  // Pictures: two stay two
  const pic = (await run('Pictures.js', { 'Card wait': [{ body: { jpg: 'A', jpg2: 'B' } }] })); is('two pictures', pic.length === 2 && pic[1].json.jpg === 'B');
  const up = (n, w) => run('All_up.js', { Pictures: Array.from({ length: w }, () => ({})), State: Array.from({ length: n }, (_, i) => ({ data: { id: 'm' + i } })) }); let e2 = null; try { await up(1, 2); } catch (x) { e2 = x; } is('one of two pictures = no post', !!e2 && (await up(2, 2))[0].json.ids.length === 2);
  // Read: the words
  const art = { id: '9', title: 'Nuggets trading Aaron Gordon to Clippers for Hachimura, Jones, Dunn', about: 'The Denver Nuggets agreed to trade Aaron Gordon to the LA Clippers, sources told ESPN.', text: 'Aaron Gordon averaged 16.4 points in 24 games. The Nuggets receive Rui Hachimura. Gordon won a championship with Denver in 2023.', players: ['Aaron Gordon', 'Rui Hachimura'], first: Date.now() - 6e5 };
  const inj = { id: '8', title: "Lakers' Luka Doncic out 4-6 weeks with right quad strain", about: 'Lakers star Luka Doncic will miss four to six weeks with a strained right quad, the team said.', text: 'Luka Doncic will miss 4-6 weeks with a strained right quad, the team announced. He leads the NBA with 36.0 points per game. LeBron James and the 76ers visit Los Angeles on Christmas.', players: ['Luka Doncic', 'LeBron James'], first: Date.now() - 6e5 };
  const ans = o => ({ candidates: [{ content: { parts: [{ text: JSON.stringify(o) }] } }] });
  const gt = { use: true, players: ['Aaron Gordon', 'Rui Hachimura'], h1: 'GORDON TRADED', h2: 'SENT TO THE CLIPPERS', foot: 'x', from: 'Nuggets', to: 'Clippers', caption: 'BREAKING: The Nuggets are trading Aaron Gordon and Rui Hachimura 🚨' };
  const gi = { use: true, players: ['Luka Doncic'], h1: 'DONCIC OUT', h2: 'WILL MISS 4-6 WEEKS', foot: 'Strained right quad', from: '', to: '', caption: 'BREAKING: Luka Doncic will miss 4-6 weeks with a strained right quad 🚨\n\nHe leads the NBA with 36.0 points per game.' };
  const rd = (ar, g, o) => run('Read.js', { Plan: [{ article: ar }] }, ans({ ...g, ...o }));
  const g1 = (await rd(art, gt, {}))[0].json; is('trade told in our own safe words', g1.ok && g1.news.caption === 'BREAKING: The Nuggets are trading Aaron Gordon to the Clippers 🚨' && g1.news.trade.to === 'LAC' && g1.news.players.length === 1, g1);
  for (const [n, o] of Object.entries({ 'trade the wrong way round': { from: 'Clippers', to: 'Nuggets' }, 'the wrong man in the trade': { players: ['Rui Hachimura'], h1: 'HACHIMURA TRADED' }, 'team not in the trade': { to: 'Lakers' }, 'not used': { use: false } })) { const q = (await rd(art, gt, o))[0].json; is('refused: ' + n + ' (' + q.why + ')', !q.ok, q); }
  const g = (await rd(inj, gi, {}))[0].json; is('true words pass', g.ok, g);
  for (const [n, o] of Object.entries({ 'wrong number': { h2: 'WILL MISS 8 WEEKS' }, 'wrong name': { caption: 'BREAKING: Luka Doncic will miss 4-6 weeks for the Celtics' }, 'other player': { players: ['Kevin Durant'] }, 'unsure words': { caption: 'BREAKING: Luka Doncic could miss 4-6 weeks' }, 'question': { caption: 'BREAKING: Luka Doncic will miss 4-6 weeks. Who steps up?' }, 'no name on card': { h1: 'STAR IS OUT' }, 'second player': { caption: 'BREAKING: Luka Doncic will miss 4-6 weeks and LeBron James visits' }, 'invented sentence': { caption: 'BREAKING: Luka Doncic will miss 4-6 weeks with a strained right quad 🚨\n\nHe needs surgery and misses the playoffs again.' } })) { const q = (await rd(inj, gi, o))[0].json; is('refused: ' + n + ' (' + q.why + ')', !q.ok, q); }
  // Job: proofs
  const y = { claims: [{ claim: 'a', quote: 'Luka Doncic will miss 4-6 weeks with a strained right quad', same: true }], happened: true, new_today: true, major: true, decent: true }, jb = (c, first = Date.now()) => run('Job.js', { Plan: [{ slot: 'news', article: { ...inj, first }, base: { avoid: [] } }], Read: [g] }, ans(c));
  is('proof and four yes = go', (await jb(y)).length === 1); is('one no = stop', !(await jb({ ...y, major: false })).length); is('a claim without proof = stop', !(await jb({ ...y, claims: [...y.claims, { claim: 'b', quote: 'he will be back in March', same: true }] })).length); is('a claim that differs = stop', !(await jb({ ...y, claims: [{ ...y.claims[0], same: false }] })).length); is('too old = stop', !(await jb(y, Date.now() - 61 * 6e4)).length);
  is('no answer = stop', !(await run('Job.js', { Plan: [{ slot: 'news', article: inj }], Read: [g] }, {})).length);
  // the last gate
  const ll = (c, j, rows, h) => run('Last_look.js', { Card: [c], Job: [j], 'Shown again': rows }, null, h); const c = { k: 'number:x', story: '', text: 'A good line about one man', players: '[]', size: 900000 };
  is('gate: two men with one picture', !(await ll({ ...c, k: 'ikili:A:B' }, { job: {} }, old))[0].json.go && (await ll({ ...c, k: 'ikili:A:B', two: true }, { job: {} }, old))[0].json.go); is('gate opens', (await ll(c, { job: {} }, old))[0].json.go); is('gate: repeat', !(await ll({ ...c, k: 'final:1' }, { job: {} }, old))[0].json.go); is('gate: no list', !(await ll(c, { job: {} }, []))[0].json.go);
  is('gate: dry', !(await ll(c, { dry: true, job: {} }, old))[0].json.go); is('gate: yesterday', !(await ll(c, { job: { day: '2026-12-01' } }, old))[0].json.go);
  is('gate: old news', !(await ll({ ...c, story: '9' }, { first: Date.now() - 80 * 6e4, job: { news: {} } }, old, http))[0].json.go);
  console.log(ok + ' ok, ' + bad + ' wrong');
})();
