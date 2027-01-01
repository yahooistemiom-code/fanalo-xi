// What was shown lately decides what may come next. If the list cannot be read, nothing is posted: a repeat is worse than silence.
const rows = $('Shown list').all().map(x => x.json).filter(r => r.k);
if (!rows.length) throw new Error('the list of shown posts could not be read');
const job = $('Order').isExecuted ? $('Order').first().json : { slot: 'plan', dry: true, job: { try: ['pair'] } }, ny = DateTime.now().setZone('America/New_York');
const list = d => rows.filter(r => !['state', 'hold'].includes(r.k) && Date.now() - Number(r.at) < d * 864e5).sort((a, b) => Number(b.at) - Number(a.at));
const parse = r => { try { return JSON.parse(r.players || '[]'); } catch (e) { return []; } }, photo = p => /^(r\d+|g[0-9a-f]{10}$)/.test(p), flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const mine = list(20 / 24).filter(r => !/^repost:/.test(r.k)), night = false,   // news goes out when it breaks, day and night (the owner, 1 Jan 2027: "suandan itibaren basla")
   star = job.slot === 'result' && /^(football|nba)$/.test(job.sport || '');   // basketball ends late: until 1:00 it is still day, a star's night may come until 2:00
const base = { avoid: list(60).map(r => r.k), used: [...new Set(list(30).flatMap(parse).filter(photo))], rest: [...new Set(list(3).flatMap(parse).filter(p => !photo(p)))] };
// At most four posts a day, a fifth only for a result. Day and night alike.
if (job.slot !== 'repost' && mine.length >= (job.slot === 'result' && (job.big || star) ? 5 : 4)) return [];
if (night && !(job.slot === 'result' && job.big) && !(star && ny.hour < 2) && !(job.slot === 'news' && /^(football|nba)$/.test(job.article.sport))) return [];   // at night Read.js lets only a giant story through
const sp = r => (String(r.k).match(/^haber:[a-z]+:([a-z0-9]+)\./) || [])[1] || (/^sonuc:nba/.test(r.k) ? 'nba' : /^sonuc:fb/.test(r.k) ? 'football' : ''), n = L => mine.filter(r => L.includes(sp(r))).length;
if (star && (n([job.sport]) >= 3 || list(35 / 1440).length)) return [];   // the watch asks again after 12, 30 and 48 minutes
if (job.slot === 'result') return [{ json: { slot: 'result', dry: !!job.dry, job: { ...base, ...job.job, resume: $execution.resumeUrl } } }];
if (job.slot === 'repost' && (list(20 / 24).some(r => /^repost:/.test(r.k)) || rows.some(r => String(r.story) === String(job.k)))) return [];
if (list(60 / 1440).length) return [];   // an hour between two posts
if (job.slot === 'repost') return [{ json: { ...job, dry: !!job.dry } }];
if (job.slot === 'plan') return [{ json: { slot: 'plan', dry: !!job.dry, job: { ...base, ...job.job, resume: $execution.resumeUrl } } }];
// the mix: most of it football and basketball; Formula 1, tennis and golf together one story a day (their big results come on top)
if (job.slot === 'news') { if (/^(football|nba)$/.test(job.article.sport) ? n([job.article.sport]) >= (job.article.sport === 'nba' ? 2 : 3) : n(['f1', 'tennis', 'golf']) >= 1) return []; }
if (job.slot === 'news' && job.article.src === 'fc' && mine.filter(r => /\.fc-/.test(r.k)).length >= 2) return [];   // we are no second Fanalo FC
// the same person once in 12 hours, the same story never again
if (rows.some(r => String(r.story) === String(job.article.id)) || list(.5).some(r => flat(parse(r)[0]) === flat(job.article.who[0]))) return [];
return [{ json: { slot: 'news', article: { ...job.article, night }, base: { ...base, used: [...new Set([...base.used, ...(job.article.taken || [])])] },   // never the photo our football or basketball account has just shown
  dry: !!job.dry } }];
