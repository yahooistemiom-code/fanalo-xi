// The order for the drawing. A news card needs a proof from the story for every claim, and four times yes.
const plan = $('Plan').first().json;
if (plan.slot !== 'news') return [{ json: { job: plan.job, dry: plan.dry } }];
let c; try { c = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) { throw new Error('free Gemini did not answer the second look: ' + plan.article.title); }   // the alarm tells Telegram
if (!['happened', 'new_today', 'major', 'decent'].every(k => c[k] === true)) return [];
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(), src = flat($('Read').first().json.src);
if (!Array.isArray(c.claims) || !c.claims.length || !c.claims.every(k => k.same === true && flat(k.quote).length > 8 && src.includes(flat(k.quote)))) return [];
if (Date.now() - plan.article.first > 60 * 6e4) return [];
return [{ json: { dry: plan.dry, first: plan.article.first, job: { ...plan.base, rest: [], try: ['news'], limit: 75, news: $('Read').first().json.news, resume: $execution.resumeUrl } } }];
