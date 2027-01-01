// The order for the drawing. News comes here only after Photo plan said yes; Google's photos are a help, never a must (except for Europe, where ESPN has none).
const plan = $('Plan').first().json;
if (plan.slot !== 'news') return [{ json: { job: plan.job, dry: plan.dry } }];
if (Date.now() - plan.article.first > 60 * 6e4) return [];
const news = { ...$('Read').first().json.news }, C = $('Photo look').first().json.cand || [];
// Gemini says what it sees in each small picture; who he is and which club is on the shirt is checked again in the drawing.
let a = {}; try { a = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) {}
const pics = (a.photos || []).filter(p => C[p.number - 1] && p.clean === true && p.game === true && p.alone === true && String(p.shirt || '').length > 2).map(p => ({ u: C[p.number - 1].u, shirt: String(p.shirt).slice(0, 60) })).slice(0, 20);
if (pics.length) news.pics = pics;
if (news.eu && !pics.length) return [];
return [{ json: { dry: plan.dry, first: plan.article.first, job: { ...plan.base, rest: [], try: ['news'], limit: 75, news, resume: $execution.resumeUrl } } }];
