// The last gate of a repost: really giant, at most one a day, never twice, and never when the memory cannot be read.
const w = $('Weigh').first().json, rows = $('Shown for repost').all().map(x => x.json).filter(r => r.k); let a;
try { a = JSON.parse(($('Gemini weighs').last().json.candidates)[0].content.parts.map(p => p.text || '').join('')); } catch (e) { throw new Error('free Gemini did not answer, this repost was not weighed: ' + w.k); }
const no = (why, tell) => [{ json: { go: false, tell: !!tell, why, text: w.text } }], k = 'repost:' + w.from + ':' + w.id;
if (a.kind === 'none' || !(a.score >= 85) || a.done !== true) return no('not a giant moment (' + a.kind + ' ' + a.score + ')');   // the normal day: silence
if (!rows.length) return no('repost: the list of shown posts could not be read', true);
if (rows.some(r => r.k === k)) return no('repost: already shared');
if (rows.some(r => /^repost:/.test(r.k) && Date.now() - Number(r.at) < 20 * 36e5)) return no('repost: one a day is enough', true);
if (w.dry) return no('repost: dry run, not shared', true);
return [{ json: { go: true, k, id: w.id, from: w.from, players: '[]', story: w.k, at: Date.now(), text: w.text } }];
