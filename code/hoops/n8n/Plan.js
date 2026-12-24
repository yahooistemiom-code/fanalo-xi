// What was shown lately decides what may come next. If the list cannot be read, nothing is posted: a repeat is worse than silence.
const rows = $('Shown list').all().map(x => x.json).filter(r => r.k);
if (!rows.length) throw new Error('the list of shown cards could not be read');
const job = $('Game over').isExecuted ? $('Game over').first().json : { slot: 'plan', dry: true };
const list = d => rows.filter(r => !['state', 'hold'].includes(r.k) && Date.now() - Number(r.at) < d * 864e5).sort((a, b) => Number(b.at) - Number(a.at));
const parse = r => { try { return JSON.parse(r.players || '[]'); } catch (e) { return []; } };
const shown = list(21), avoid = shown.map(r => r.k).concat(job.skip ? ['skip:' + job.skip] : []);
const photo = p => /^r\d+/.test(p), used = [...new Set(list(14).flatMap(parse).filter(photo))], rest = [...new Set(list(3).flatMap(parse).filter(p => !photo(p)))];
if (job.again && list(5 / 24).some(r => !/^(final|night|mile|news):/.test(r.k))) return [];
const today = list(20 / 24).length, base = { avoid, rest, used };
// A day never gets more than five posts.
if (today >= 5) return [];
// two breaking posts a day at most, never the same story twice
if (job.slot === 'news') { if (list(20 / 24).filter(r => /^news:/.test(r.k)).length >= 2 || rows.some(r => String(r.story) === String(job.article.id))) return []; return [{ json: { slot: 'news', article: job.article, base, dry: !!job.dry } }]; }
if (job.slot === 'game') return [{ json: { slot: 'game', dry: !!job.dry, job: { ...base, rest: [], try: job.try, game: job.game, day: job.day, resume: $execution.resumeUrl } } }];
// The planned card: tonight's big game at most every third day, otherwise a number card, a different kind each time.
const big = shown.find(r => /^tonight:/.test(r.k)), order = !big || Date.now() - Number(big.at) > 2.5 * 864e5 ? ['tonight', 'number'] : ['number', 'tonight'];
return [{ json: { slot: 'plan', dry: !!job.dry, job: { ...base, try: order, resume: $execution.resumeUrl } } }];
