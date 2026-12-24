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
  is('big game + 40-point night, not the game from long ago', J.filter(j => j.slot === 'game').map(j => j.try.join('/') + j.game).join() === 'finalg1,mile/nightg2', J);
  let b = (await run('Look.js', { State: [{ k: 'state', at: Date.now(), story: a.story }] }, null, http))[0].json; is('no repeats', !b.jobs.filter(j => j.slot !== 'plan').length, b.jobs);
  DT.off = (6.2 - new DT(Date.now()).hour - new DT(Date.now()).minute / 60) * 36e5; const m = [{ k: 'state', at: Date.now() + DT.off, story: a.story }]; is('six in the morning: new watch takes over', !(await run('Look.js', { State: m }, null, http, '5'))[0].json.stop); is('six in the morning: the old one leaves', (await run('Look.js', { State: m, runIndex: 9 }, null, http, '5'))[0].json.stop); DT.off = 0;
  // Plan
  const pl = (rows, job) => run('Plan.js', { 'Shown list': rows, 'Game over': [job] });
  let e = null; try { await pl([], { slot: 'plan' }); } catch (x) { e = x; } is('no list = stop', !!e);
  is('five a day at most', !(await pl(Array.from({ length: 5 }, (_, i) => ({ k: 'n' + i, players: '[]', at: Date.now() })), { slot: 'plan' })).length);
  is('same story once', !(await pl([{ k: 'news:7', story: '7', players: '[]', at: 1 }], { slot: 'news', article: { id: '7' } })).length);
  const pj = (await pl([{ k: 'state', at: Date.now(), story: '{}' }, { k: 'tonight:5', players: '["A B","r123"]', at: Date.now() - 864e5 }], { slot: 'plan' }))[0].json; is('tonight card not two days in a row, photo and man rest', pj.job.try[0] === 'number' && pj.job.used[0] === 'r123' && pj.job.rest[0] === 'A B' && !pj.job.avoid.includes('state'), pj);
  // Read: the words
  const art = { id: '9', title: 'Nuggets trade Aaron Gordon to Clippers', about: 'The Denver Nuggets agreed to trade Aaron Gordon to the LA Clippers, sources told ESPN.', text: 'Aaron Gordon averaged 16.4 points in 24 games. The Nuggets receive Rui Hachimura. Gordon won a championship with Denver in 2023.', players: ['Aaron Gordon', 'Rui Hachimura'], first: Date.now() - 6e5 };
  const good = { use: true, players: ['Aaron Gordon'], h1: 'GORDON TRADED', h2: 'TO THE CLIPPERS', foot: 'Denver receives Rui Hachimura', from: 'Nuggets', to: 'Clippers', caption: 'BREAKING: The Nuggets have traded Aaron Gordon to the Clippers 🚨\n\nHe won a championship with Denver in 2023.' };
  const rd = o => run('Read.js', { Plan: [{ article: art }] }, { candidates: [{ content: { parts: [{ text: JSON.stringify({ ...good, ...o }) }] } }] });
  const g = (await rd({}))[0].json; is('true words pass', g.ok && g.news.trade.to === 'LAC', g);
  for (const [n, o] of Object.entries({ 'wrong number': { foot: 'He averaged 26.4 points' }, 'wrong name': { caption: 'BREAKING: The Nuggets have traded Aaron Gordon to the Lakers' }, 'other player': { players: ['LeBron James'] }, 'unsure words': { caption: 'BREAKING: Aaron Gordon could be traded to the Clippers' }, 'team not in story': { to: 'Lakers' }, 'not used': { use: false }, 'question': { caption: 'BREAKING: Aaron Gordon traded. Who wins?' }, 'no name on card': { h1: 'BIG TRADE DONE' } })) { const q = (await rd(o))[0].json; is('refused: ' + n + ' (' + q.why + ')', !q.ok, q); }
  // Job: five yes
  const y = { happened: true, all_true: true, new_today: true, major: true, decent: true, why: '' }, jb = (c, first = Date.now()) => run('Job.js', { Plan: [{ slot: 'news', article: { ...art, first }, base: { avoid: [] } }], Read: [g] }, { candidates: [{ content: { parts: [{ text: JSON.stringify(c) }] } }] });
  is('five yes = go', (await jb(y)).length === 1); is('one no = stop', !(await jb({ ...y, all_true: false })).length); is('too old = stop', !(await jb(y, Date.now() - 61 * 6e4)).length);
  is('no answer = stop', !(await run('Job.js', { Plan: [{ slot: 'news', article: art }], Read: [g] }, {})).length);
  // the last gate
  const ll = (c, j, rows, h) => run('Last_look.js', { Card: [c], Job: [j], 'Shown again': rows }, null, h); const c = { k: 'number:x', story: '', text: 'A good line about one man', players: '[]', size: 900000 };
  is('gate opens', (await ll(c, { job: {} }, old))[0].json.go); is('gate: repeat', !(await ll({ ...c, k: 'final:1' }, { job: {} }, old))[0].json.go); is('gate: no list', !(await ll(c, { job: {} }, []))[0].json.go);
  is('gate: dry', !(await ll(c, { dry: true, job: {} }, old))[0].json.go); is('gate: yesterday', !(await ll(c, { job: { day: '2026-12-01' } }, old))[0].json.go);
  is('gate: old news', !(await ll({ ...c, story: '9' }, { first: Date.now() - 80 * 6e4, job: { news: {} } }, old, http))[0].json.go);
  console.log(ok + ' ok, ' + bad + ' wrong');
})();
