// the whole chain with real pages and played answers of Gemini: right answers must pass, wrong ones must be stopped. node kural.cjs
const fs = require('fs'), A = Object.getPrototypeOf(async function () {}).constructor, code = f => fs.readFileSync(__dirname + '/' + f + '.js', 'utf8').replace('//LISTS', () => fs.readFileSync(__dirname + '/lists.js', 'utf8'));
const helpers = { httpRequest: async o => { const r = await fetch(o.url, { headers: o.headers, signal: AbortSignal.timeout(o.timeout || 15000) }); if (!r.ok) throw new Error('HTTP ' + r.status); return o.encoding ? Buffer.from(await r.arrayBuffer()) : o.json ? r.json() : r.text(); } };
const run = async (f, N, json) => { const $ = n => { if (!(n in N)) throw new Error('no node ' + n); return { first: () => ({ json: N[n][0] }), all: () => N[n].map(json => ({ json })), isExecuted: true }; }; return (await new A('$', '$json', '$getWorkflowStaticData', '$execution', code(f)).call({ helpers }, $, json, () => STAT, { resumeUrl: 'https://x/' })).map(x => x.json); };
const STAT = {}, gem = o => ({ candidates: [{ content: { parts: [{ text: JSON.stringify(o) }] } }] }), state = [{ k: 'state', story: '{}', at: 1 }]; let bad = 0; const say = (n, ok, x) => { if (!ok) bad++; console.log(ok ? 'right' : 'WRONG', '|', n, '|', String(x).replace(/\n+/g, ' / ').slice(0, 230)); };
(async () => {
  const now = Date.now(), art = (o) => ({ dry: true, article: { id: 'x', about: '', text: '', img: '', first: now, org: false, ...o } });
  const K = art({ src: 'pley', game: 'cs2', who: ['karrigan'], title: 'Benched karrigan on 2027: “I’m honestly scared of the unknown”', link: process.argv[2] });
  let N = { Order: [K], 'Shown list': state }; N.Plan = await run('Plan', N); N['News request'] = await run('News_request', N); const a = N['News request'][0].article; say('the page was read', a.text.length > 1500 && a.img, a.text.length + ' letters, ' + a.lines.length + ' lines, photo ' + a.img.slice(0, 80));
  console.log(a.lines.slice(0, 8)); const q = a.lines.findIndex(x => /scared of the unknown.*retire\?$/.test(x)) + 1, base = { why: '', use: true, kind: 'quote', score: 85, speaker: 'karrigan', who: ['karrigan'], club: '', caption: '', number: q, number2: 0, tail: '', mood: 'sad', emoji: 'none' };
  const T = async (n, o, want, N_ = N) => { const r = (await run('Read', N_, gem({ ...base, ...o })))[0]; say(n, r.ok === want, r.ok ? r.news.caption : r.why); return r; };
  const good = await T('a real quote', {}, true); await T('quote by somebody else', { speaker: 'Zonic' }, false); await T('no such line', { number: 99 }, false); await T('too small', { score: 70 }, false);
  const cap = (caption, o = {}) => ({ kind: 'human', caption, ...o });
  await T('invented number', cap('karrigan has been benched after 417 maps with Falcons, and he is scared of the unknown.'), false);
  await T('invented name', cap('karrigan has been benched, and his old friend Olofmeister is scared of the unknown with him.'), false);
  await T('invented words', cap('karrigan about 2027: "I will win the next Major with a new team." He has been benched.'), false);
  await T('guess', cap('karrigan has been benched and could retire from the game in 2027, he is scared of the unknown.'), false);
  await T('a rumour told as done', { kind: 'rumour', caption: 'karrigan has signed with a new team after he was benched, reportedly in the new year.' }, false);
  await T('link', cap('karrigan is honestly scared of the unknown in 2027 https://pley.gg and he has been benched.'), false);
  await T('a rumour confirmed by nobody', { kind: 'rumour', club: 'Falcons', caption: 'karrigan has been benched, and Falcons officially confirm him, reportedly.' }, false);
  await T('an insider named', cap('karrigan has been benched by Falcons, an insider says he is scared of the unknown.'), false);
  await T('exit confirmed, next club reported', { kind: 'rumour', club: 'NIP', caption: 'Falcons have confirmed that karrigan was benched.\n\nNIP are reportedly next for him after the Major.' }, true);
  await T('exit confirmed and rumour in one sentence', { kind: 'rumour', club: 'NIP', caption: 'Falcons confirm karrigan was benched after the Major, and NIP are reportedly next.' }, true);
  const ok2 = await T('a fact', cap('karrigan is honestly scared of the unknown after he was benched.'), true);
  // second look
  N.Read = [ok2.ok ? ok2 : good]; const J = async (n, c, stop) => { const r = (await run('Job', N, gem(c)))[0]; say(n, !!r.stop === stop, r.stop ? r.why : 'ask Google ' + r.ask + ' | ' + r.q); return r; }, sent = a.title;
  await J('no proof', { claims: [{ claim: 'x', quote: 'this stands nowhere', same: true }], happened: true, new_today: true, decent: true }, true); await J('old', { claims: [{ claim: 'x', quote: sent, same: true }], happened: true, new_today: false, decent: true }, true);
  const keep = N.Read; await J('delicate words named', { claims: [{ claim: 'x', quote: sent, same: true }], happened: true, new_today: true, delicate: 'the lawsuit', decent: false }, true);
  N.Read = [{ ...keep[0], news: { ...keep[0].news, caption: 'karrigan was arrested by the police after the Major.' } }]; await J('a hard word in the text, Gemini says fine', { claims: [{ claim: 'x', quote: sent, same: true }], happened: true, new_today: true, delicate: '', decent: true }, true); N.Read = keep;
  const c = { claims: [{ claim: 'x', quote: sent, same: true }], happened: true, new_today: true, decent: true }; N.Job = [await J('proved', c, false)]; await J('proved, second search', c, false); await J('third search of the day', c, true);
  // photos: addresses of Google played with the photos of the study
  const P = JSON.parse(fs.readFileSync(__dirname + '/../deneme-foto.json')).karrigan.slice(0, 20).map(x => 'https://pbs.twimg.com/media/' + x + '?format=jpg&name=');
  N['Google photos'] = [{ images_results: P.map(u => ({ original: u.replace('pbs.twimg.com', 'pbs.twimg.com') + 'large', thumbnail: u + 'small', original_width: 1000, original_height: 1200, title: 'karrigan', link: 'https://a.b', source: 'a' })) }];
  const pl = (await run('Photo_look', N))[0]; say('X pictures are never taken from Google', pl.cand.length <= 1, pl.cand.length + ' photos left');
  N['Photo look'] = [{ ...pl, cand: [{ u: a.img, own: true }, { u: 'https://a/1.jpg' }, { u: 'https://a/2.jpg' }] }]; const ph = (x, m) => ({ number: x, over: 'nothing', real: true, alone: true, free: true, club: 'Falcons', mood: m });
  const pj = (await run('Photo_job', N, gem({ photos: [ph(1, 'happy'), ph(2, 'sad'), { ...ph(3, 'sad'), real: false }] })))[0]; say('happy face and montage stay out of a sad story', pj.ok && pj.job.pics.length === (N.Job[0].news.mood === 'sad' ? 1 : 2), JSON.stringify(pj.job && pj.job.pics));
  { const pj2 = (await run('Photo_job', N, gem({ photos: [{ ...ph(2, 'sad'), club: 'mousesports' }, { ...ph(3, 'sad'), club: '' }] })))[0]; say('old shirt and unknown shirt from Google stay out', !pj2.ok, JSON.stringify(pj2)); }
  for (const [shirt, want] of [['mousesports', false], ['Team Falcons', true], ['', true]]) { const e = (await run('Eye_says', { ...N, Card: [{ text: 't' }] }, gem({ free: true, natural: true, fits: true, clean: true, shirt, why: '' })))[0]; say('last look, shirt "' + shirt + '"', e.fine === want, e.why || 'fine'); }
  { const e = (await run('Photo_job', N, gem({ photos: [{ ...ph(2, 'sad'), over: 'organiser' }, { ...ph(3, 'sad'), over: 'other' }] })))[0], on = /const EVENT = true/.test(code('Photo_job')); say('logo of the organiser: switch ' + (on ? 'on' : 'off'), !!e.ok === on && (!on || e.job.pics.length === 1), e.why || 'used'); }
  // the last gate
  const L = async (n, rows, dry, go) => { const r = (await run('Last_look', { Card: [{ k: 'haber:x', text: good.news.caption, size: 300000 }], Job: [{ news: good.news }], Plan: [{ dry }], 'Shown again': rows }))[0]; say(n, r.go === go, r.go ? 'goes' : r.why); }, open = [...state, { k: 'acik', story: 'evet' }], post = h => ({ k: 'haber:' + h, at: now - h * 36e5, players: '[]' });
  await L('locked before "basla"', state, false, false); await L('dry run', open, true, false); await L('list empty', [], false, false); await L('five posts already', [...open, post(2), post(4), post(6), post(8), post(10)], false, false); await L('a post 30 minutes ago', [...open, post(.5)], false, false); await L('everything right', [...open, post(3)], false, true);
  say('Plan: sixth post', (await run('Plan', { Order: [K], 'Shown list': [...state, post(2), post(4), post(6), post(8), post(10)] })).length === 0, ''); say('Plan: same man again', (await run('Plan', { Order: [K], 'Shown list': [...state, { ...post(5), players: '["karrigan"]' }] })).length === 0, '');
  console.log(bad ? bad + ' WRONG' : 'all right');
})();
