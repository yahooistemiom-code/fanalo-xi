// What was shown lately decides what may come next. If the list cannot be read, nothing is posted: a repeat is worse than silence.
const rows = $('Shown list').all().map(x => x.json).filter(r => r.k); if (!rows.length) throw new Error('the list of shown posts could not be read');
const o = $('Order').first().json, a = o.article, flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), posts = rows.filter(r => /^haber:/.test(r.k)), age = r => Date.now() - Number(r.at), parse = r => { try { return JSON.parse(r.players || '[]'); } catch (e) { return []; } };
if (posts.filter(r => age(r) < 20 * 36e5).length >= 5 || posts.some(r => age(r) < 60 * 6e4)) return [];   // at most five posts a day (the owner, 2 Jan 2027), an hour between two
if (posts.some(r => r.k === 'haber:' + a.id || age(r) < 18 * 36e5 && flat(parse(r)[0]) === flat(a.who[0]))) return [];   // the same person once in 18 hours
return [{ json: { article: a, dry: !!o.dry, used: [...new Set(posts.flatMap(parse).filter(p => /^g[0-9a-f]{10}$/.test(p)))], game3: posts.filter(r => age(r) < 20 * 36e5).map(r => r.story) } }];
