// The order for the picture. A story needs a proof from its source for every claim, and three times yes.
const plan = $('Plan').first().json;
if (plan.slot !== 'news') return [{ json: { job: plan.job, dry: plan.dry } }];
let c; try { c = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) { throw new Error('free Gemini did not answer the second look: ' + plan.article.title); }
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(), r = $('Read').first().json, src = flat(r.src), no = why => [{ json: { stop: true, why, text: r.news.caption } }];   // a stopped story is told on Telegram
const bad = { happened: 'it has not surely happened', new_today: 'it is not new', decent: 'a delicate subject (health, court, private life)' }, b = Object.keys(bad).find(k => c[k] !== true); if (b) return no('second check: ' + bad[b]);
if (!Array.isArray(c.claims) || !c.claims.length || !c.claims.every(k => k.same === true && flat(k.quote).length > 8 && src.includes(flat(k.quote)))) return no('second check: the source does not prove "' + String(((c.claims || []).find(k => k.same !== true || !src.includes(flat(k.quote))) || {}).claim || '').slice(0, 120) + '"');
if (Date.now() - r.news.first > 140 * 6e4) return no('not fresh any more');
// Google has been asked four times today: then our own plain picture at once
const S = $getWorkflowStaticData('global'), full = S.day === new Date(Date.now() - 5 * 36e5).toISOString().slice(0, 10) && S.asked >= 4;
return [{ json: { dry: plan.dry, first: r.news.first, job: { ...plan.base, try: ['news'], news: { ...r.news, ...(full ? { last: true } : {}) }, resume: $execution.resumeUrl } } }];
