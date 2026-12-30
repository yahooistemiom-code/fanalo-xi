// Right and deliberately wrong posts against one real-looking story: node kural.cjs
const { run } = require('./test.cjs');
const S = { id: 'espn-1', src: 'espn', link: '', title: 'Alcaraz upset by Musetti as Djokovic takes down Zverev at Six Kings Slam', about: 'Lorenzo Musetti beat Carlos Alcaraz to reach the final.', text: 'Lorenzo Musetti outplayed Carlos Alcaraz 6-4 6-3 to reach the final of the Six Kings Slam in Riyadh. It is his first win over Alcaraz in five years. Novak Djokovic, 39, beat world No 1 Alexander Zverev 7-5 6-4 in the other semi-final. "I played the best tennis of my life tonight," said Musetti. Mirra Andreeva was voted player of the year. The coaches voted Jannik Sinner first, Carlos Alcaraz second and Novak Djokovic third.', first: Date.now(), who: ['Lorenzo Musetti', 'Carlos Alcaraz', 'Novak Djokovic', 'Alexander Zverev'], lines: ['I played the best tennis of my life tonight.'] };
const A = (o) => ({ why: '', use: true, kind: 'result', score: 90, players: ['Lorenzo Musetti'], caption: '', number: 0, about: '', words: ['celebrates'], ...o });
const C = [
  [1, 'good result', A({ caption: 'Lorenzo Musetti beat Carlos Alcaraz 6-4 6-3.\n\nIt is his first win over Alcaraz in five years.' })],
  [1, 'good record', A({ kind: 'record', caption: 'Lorenzo Musetti beat Carlos Alcaraz.\n\nIt is his first win over him in 5 years.' })],
  [1, 'good quote', A({ kind: 'quote', number: 1, about: 'beating Carlos Alcaraz' })],
  [0, 'wrong number', A({ caption: 'Lorenzo Musetti beat Carlos Alcaraz 6-4 6-2.' })],
  [0, 'invented fact', A({ caption: 'Lorenzo Musetti cried on court after his grandmother called him from Italy.' })],
  [0, 'foreign name', A({ caption: 'Lorenzo Musetti beat Roger Federer to reach the final of the Six Kings Slam.' })],
  [0, 'question', A({ caption: 'Lorenzo Musetti beat Carlos Alcaraz. Is he the best?' })],
  [0, 'low score', A({ score: 60, caption: 'Lorenzo Musetti beat Carlos Alcaraz 6-4 6-3.' })],
  [0, 'line that is not there', A({ kind: 'quote', number: 7, about: 'beating Carlos Alcaraz' })],
  [0, 'person not in the story', A({ players: ['Holger Rune'], caption: 'Holger Rune beat Carlos Alcaraz 6-4 6-3.' })],
  [0, 'use = false', A({ use: false, caption: 'Lorenzo Musetti beat Carlos Alcaraz 6-4 6-3.' })],
  [0, 'invented quote', A({ caption: 'Lorenzo Musetti beat Carlos Alcaraz.\n\n“I am the king of tennis.”' })].map((x, i) => i ? x : 2),
];
(async () => {
  let bad = 0; for (const [want, name, a] of C) { const [{ json: r }] = await run('Read.js', { 'News request': [{ article: S }] }, [{ candidates: [{ content: { parts: [{ text: JSON.stringify(a) }] } }] }]); const t = r.ok ? r.news.caption : '', ok = want === 2 ? !/king/.test(t) : !!r.ok === !!want; bad += !ok; console.log(ok ? 'ok ' : 'BAD', name, '|', r.ok ? JSON.stringify(t) : r.why); }
  const plan = { slot: 'news', article: S, base: {} }, read = { ok: true, src: S.title + ' ' + S.text, news: { id: 'espn-1', first: Date.now() } }, job = async (c, first) => (await run('Job.js', { Plan: [plan], Read: [{ ...read, news: { ...read.news, first: first || Date.now() } }] }, [{ candidates: [{ content: { parts: [{ text: JSON.stringify(c) }] } }] }])).filter(x => !x.json.stop).length;   // a stopped story goes to Telegram, never to the picture
  const yes = { claims: [{ claim: 'x', quote: 'It is his first win over Alcaraz in five years', same: true }], happened: true, new_today: true, decent: true };
  for (const [want, name, v] of [[1, 'all proofs', await job(yes)], [0, 'proof not in the story', await job({ ...yes, claims: [{ claim: 'x', quote: 'He never lost before', same: true }] })], [0, 'one claim not the same', await job({ ...yes, claims: [...yes.claims, { claim: 'y', quote: 'Lorenzo Musetti outplayed', same: false }] })], [0, 'not new', await job({ ...yes, new_today: false })], [0, 'too old', await job(yes, Date.now() - 2 * 36e5)]]) { const ok = v === want; bad += !ok; console.log(ok ? 'ok ' : 'BAD', name); }
  const now = Date.now(), last = async (rows, card, j) => (await run('Last_look.js', { Card: [card], Job: [j], 'Shown again': rows }, [{}]))[0].json, st = { k: 'state', at: now, story: '{}', players: '[]' }, card = { k: 'haber:result:espn-1', players: '["Lorenzo Musetti","r1"]', story: 'espn-1', text: 'Lorenzo Musetti beat Carlos Alcaraz 6-4 6-3. 🏆', size: 3e5, two: false }, j = { job: { news: {} }, first: now };
  const post = (k, who, h) => ({ k, players: JSON.stringify([who]), at: now - h * 36e5, story: 's' + k });
  for (const [want, name, v] of [[true, 'free to go', await last([st], card, j)], [false, 'same key', await last([st, post(card.k, 'x', 30)], card, j)], [false, 'same story', await last([st, { ...post('z', 'x', 30), story: 'espn-1' }], card, j)], [false, 'same person 3 h ago', await last([st, post('haber:quote:9', 'Lorenzo Musetti', 3)], card, j)], [false, 'five posts today', await last([st, ...[1, 2, 3, 4, 5].map(i => post('q' + i, 'p' + i, i))], card, j)], [false, 'list unreadable', await last([], card, j)], [false, 'dry run', await last([st], card, { ...j, dry: true })], [false, 'old news', await last([st], card, { ...j, first: now - 3 * 36e5 })], [false, 'one picture for two', await last([st], { ...card, k: 'ikili:a', story: '' }, { job: {} })]]) { const ok = v.go === want; bad += !ok; console.log(ok ? 'ok ' : 'BAD', name, '|', v.why || ''); }
  console.log(bad ? bad + ' WRONG' : 'ALL RIGHT');
})();
