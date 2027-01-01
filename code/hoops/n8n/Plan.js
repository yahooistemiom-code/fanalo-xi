// What was shown lately decides what may come next. If the list cannot be read, nothing is posted: a repeat is worse than silence.
const rows = $('Shown list').all().map(x => x.json).filter(r => r.k);
if (!rows.length) throw new Error('the list of shown cards could not be read');
const job = $('Game over').isExecuted ? $('Game over').first().json : { slot: 'plan', dry: true };
const list = d => rows.filter(r => !['state', 'hold'].includes(r.k) && Date.now() - Number(r.at) < d * 864e5).sort((a, b) => Number(b.at) - Number(a.at));
const parse = r => { try { return JSON.parse(r.players || '[]'); } catch (e) { return []; } };
const shown = list(21), avoid = shown.map(r => r.k).concat(job.skip ? ['skip:' + job.skip] : []);
const photo = p => /^(r\d+|g[0-9a-f]{10}$)/.test(p), used = [...new Set(list(14).flatMap(parse).filter(photo))], rest = [...new Set(list(3).flatMap(parse).filter(p => !photo(p)))];
if (job.again && list(2.5 / 24).some(r => !/^(night|mile|news|soz):/.test(r.k))) return [];
const today = list(20 / 24).length, base = { avoid, rest, used };
// A day never gets more than five posts; news that is new now may still go out, up to eight.
if (today >= (job.slot === 'news' ? 8 : 5)) return [];
// a star's words: one post a day, 40 minutes away from any other post, and not on a day that is already full
if (job.slot === 'news' && job.article.kind === 'quote' && (today >= 5 || list(20 / 24).some(r => /^soz:/.test(r.k)) || list(40 / 1440).length)) return [];
// four breaking posts a day at most, never the same story twice
// The same man is not breaking news twice: two hours when ESPN itself has something new about him, twelve for the other sources.
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), last = p => flat(p).replace(/[.,]/g, '').split(' ').filter(x => !/^(jr|sr|ii|iii|iv)$/.test(x)).pop();
if (job.slot === 'news' && list((job.article.src ? 12 : 2) / 24).some(r => /^(news|soz):/.test(r.k) && new RegExp('\\b' + last(parse(r)[0] || '-') + '\\b').test(flat(job.article.title)))) return [];
if (job.slot === 'news' && job.article.eu && list(20 / 24).some(r => /^(eurohoops|sportando)-/.test(String(r.story)))) return [];   // one from Europe a day
if (job.slot === 'news') { if (list(20 / 24).filter(r => /^news:/.test(r.k)).length >= 4 || rows.some(r => String(r.story) === String(job.article.id))) return []; return [{ json: { slot: 'news', article: job.article, base, dry: !!job.dry } }]; }
if (job.slot === 'game') return [{ json: { slot: 'game', dry: !!job.dry, job: { ...base, rest: [], try: job.try, game: job.game, day: job.day, resume: $execution.resumeUrl } } }];
// A planned post keeps 40 minutes distance to the one before it; the second try of the slot comes back for it.
if (list(40 / 1440).length) return [];
return [{ json: { slot: 'plan', dry: !!job.dry, job: { ...base, try: ['plan'], resume: $execution.resumeUrl } } }];
