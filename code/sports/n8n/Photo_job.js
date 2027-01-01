// The same order for the drawing once more, now with Google's photos. Gemini only says what it sees; who it is and whose shirt it is are checked again in the drawing.
const j = $('Job').first().json.job, C = $('Photo look').first().json.cand || [], team = /^(nba|football)\./.test(String(j.news.id)); let a = {};
try { a = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) {}
const pics = (a.photos || []).filter(p => C[p.number - 1] && p.clean === true && p.game === true && p.alone === true && (!team || String(p.shirt || '').length > 2)).map(p => ({ u: C[p.number - 1].u, shirt: String(p.shirt || '').slice(0, 60) })).slice(0, 20);
if (!pics.length) return [{ json: { ok: false, why: 'no fitting photo at ESPN, and none among ' + C.length + ' from Google', what: j.news.caption } }];
return [{ json: { ok: true, job: { ...j, news: { ...j.news, pics } } } }];
