// News only: four times yes and a proof for every claim, then one Google search for a fresh photo of him (the key lives in n8n alone).
const plan = $('Plan').first().json;
let c; try { c = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) { throw new Error('free Gemini did not answer the second look: ' + plan.article.title); }   // the alarm tells Telegram
if (!['happened', 'new_today', 'major', 'decent'].every(k => c[k] === true)) return [];
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(), src = flat($('Read').first().json.src);
if (!Array.isArray(c.claims) || !c.claims.length || !c.claims.every(k => k.same === true && flat(k.quote).length > 8 && src.includes(flat(k.quote)))) return [];
if (Date.now() - plan.article.first > 60 * 6e4) return [];
const n = $('Read').first().json.news, him = n.players[0].replace(/"/g, '');
return [{ json: { q: '"' + him + '" ' + (n.eu ? 'EuroLeague game 2026-27' : 'NBA game 2026-27') } }];
