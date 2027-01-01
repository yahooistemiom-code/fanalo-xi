// News only: four times yes and a proof for every claim, then the Google search for a fresh photo of him (the key lives in n8n alone).
const plan = $('Plan').first().json;
let c; try { c = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) { throw new Error('free Gemini did not answer the second look: ' + plan.article.title); }   // the alarm tells Telegram
if (!['happened', 'new_today', 'major', 'decent'].every(k => c[k] === true)) return [];
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(), src = flat($('Read').first().json.src);
if (!Array.isArray(c.claims) || !c.claims.length || !c.claims.every(k => k.same === true && flat(k.quote).length > 8 && src.includes(flat(k.quote)))) return [];
if (Date.now() - plan.article.first > 60 * 6e4) return [];
const n = $('Read').first().json.news, him = n.players[0].replace(/"/g, ''), SEASON = 'cdr:1,cd_min:10/1/2026,', BIG = 'isz:lt,islt:4mp', club = plan.article.club || '';
// As the football desk asks (1 Jan 2027): this season only. Europe has no other photos, so two questions there: all big photos, then the really big files. The NBA has ESPN first, one question is enough.
return (n.eu ? [[him + ' ' + club, SEASON + 'isz:l'], ['"' + him + '" ' + club + ' celebrates', SEASON + BIG]] : [['"' + him + '" NBA', SEASON + BIG]]).map(([q, tbs]) => ({ json: { q: q.replace(/\s+/g, ' ').trim(), tbs } }));
