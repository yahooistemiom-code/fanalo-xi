// What was shown lately decides what may come next. If the list cannot be read, nothing is posted: a repeat is worse than silence.
const rows = $('Shown list').all().map(x => x.json).filter(r => r.k);
if (!rows.length) throw new Error('the list of shown posts could not be read');
const job = $('Order').isExecuted ? $('Order').first().json : { slot: 'plan', dry: true, job: { try: ['pair'] } }, ny = DateTime.now().setZone('America/New_York');
const list = d => rows.filter(r => !['state', 'hold'].includes(r.k) && Date.now() - Number(r.at) < d * 864e5).sort((a, b) => Number(b.at) - Number(a.at));
const parse = r => { try { return JSON.parse(r.players || '[]'); } catch (e) { return []; } }, photo = p => /^r\d+/.test(p), flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const mine = list(20 / 24).filter(r => !/^repost:/.test(r.k)), night = ny.hour < 9 || ny.hour >= 23;
const base = { avoid: list(60).map(r => r.k), used: [...new Set(list(30).flatMap(parse).filter(photo))], rest: [...new Set(list(3).flatMap(parse).filter(p => !photo(p)))] };
// At most four posts a day; one place is kept for the winner of a race or a big final. 9:00-23:00 in Toronto, at night only such a result.
if (job.slot !== 'repost' && mine.length >= (job.slot === 'result' && job.big ? 5 : 4)) return [];
if (night && !(job.slot === 'result' && job.big)) return [];
if (job.slot === 'result') return [{ json: { slot: 'result', dry: !!job.dry, job: { ...base, ...job.job, resume: $execution.resumeUrl } } }];
if (job.slot === 'repost' && (list(20 / 24).some(r => /^repost:/.test(r.k)) || rows.some(r => String(r.story) === String(job.k)))) return [];
if (list(40 / 1440).length) return [];   // 40 minutes between two posts
if (job.slot === 'repost') return [{ json: { ...job, dry: !!job.dry } }];
if (job.slot === 'plan') return [{ json: { slot: 'plan', dry: !!job.dry, job: { ...base, ...job.job, resume: $execution.resumeUrl } } }];
// the same person once in 12 hours, the same story never again
if (rows.some(r => String(r.story) === String(job.article.id)) || list(.5).some(r => flat(parse(r)[0]) === flat(job.article.who[0]))) return [];
return [{ json: { slot: 'news', article: job.article, base, dry: !!job.dry } }];
