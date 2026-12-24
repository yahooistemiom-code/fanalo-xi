// The order for the drawing. A news card needs five times yes from the second check.
const plan = $('Plan').first().json;
if (plan.slot !== 'news') return [{ json: { job: plan.job, dry: plan.dry } }];
let c; try { c = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) { return []; }
if (!['happened', 'all_true', 'new_today', 'major', 'decent'].every(k => c[k] === true)) return [];
if (Date.now() - plan.article.first > 60 * 6e4) return [];
return [{ json: { dry: plan.dry, first: plan.article.first, job: { ...plan.base, rest: [], try: ['news'], limit: 75, news: $('Read').first().json.news, resume: $execution.resumeUrl } } }];
