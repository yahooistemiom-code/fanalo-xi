// The order for the picture. A story needs a proof from its source for every claim, and three times yes.
const plan = $('Plan').first().json;
if (plan.slot !== 'news') return [{ json: { job: plan.job, dry: plan.dry } }];
let c; try { c = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) { throw new Error('free Gemini did not answer the second look: ' + plan.article.title); }
if (!['happened', 'new_today', 'decent'].every(k => c[k] === true)) return [];
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(), r = $('Read').first().json, src = flat(r.src);
if (!Array.isArray(c.claims) || !c.claims.length || !c.claims.every(k => k.same === true && flat(k.quote).length > 8 && src.includes(flat(k.quote)))) return [];
if (Date.now() - r.news.first > 80 * 6e4) return [];
return [{ json: { dry: plan.dry, first: r.news.first, job: { ...plan.base, try: ['news'], news: r.news, resume: $execution.resumeUrl } } }];
