// Not good = drawn again with another photo, twice at most; then the story stays away. No answer of the free Gemini = the measured gates of the drawing decide.
const card = $('Card').first(), j = $('Send job').first().json.job; let a = null;
try { a = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) {}
const bad = a && ['free', 'natural', 'fits', 'clean'].find(k => a[k] === false); if (!bad || !j.news) return [{ json: { fine: true, ...card.json }, binary: card.binary, pairedItem: { item: 0 } }];
const shown = JSON.parse(card.json.players || '[]').filter(x => /^[a-z]?\w*\d{4,}|^g[0-9a-f]{10}$/.test(x)), eyes = (j.eyes || 0) + 1, why = 'the finished photo: ' + bad + ' (' + String(a.why || '').slice(0, 100) + ')';
return [{ json: { fine: false, again: eyes < 3, why, what: j.news.caption, job: { ...j, eyes, used: [...(j.used || []), ...shown] } } }];
