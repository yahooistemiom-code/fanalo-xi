// The last gate, seconds before X: not shown before, still fresh, the words obey the rules, the picture is whole.
const c = $('Card').first(), j = $('Job').first().json, x = c.json, no = why => [{ json: { go: false, why, text: x.text } }];
if (j.dry) return no('dry run, not posted');
const rows = $('Shown again').all().map(r => r.json).filter(r => r.k); if (!rows.length) return no('the list of shown posts could not be read');
if (rows.some(r => r.k === x.k || (x.story && String(r.story) === x.story))) return no('already shown');
const posts = rows.filter(r => !['state', 'hold'].includes(r.k) && !/^repost:/.test(r.k)); if (posts.filter(r => Date.now() - Number(r.at) < 20 * 36e5).length >= 5) return no('enough posts today');
const who = JSON.parse(x.players || '[]')[0], him = r => { try { return JSON.parse(r.players)[0]; } catch (e) { return ''; } };
if (!/^sonuc:/.test(x.k) && posts.some(r => Date.now() - Number(r.at) < 12 * 36e5 && him(r) === who)) return no('this person was shown a moment ago');
if (/^sonuc:/.test(x.k) && posts.some(r => Date.now() - Number(r.at) < 5 * 36e5 && him(r) === who && /^(haber:(result|record)|sonuc)/.test(r.k))) return no('this result was already told');
if (/^sonuc:(nba|fb)/.test(x.k) && posts.some(r => Date.now() - Number(r.at) < 25 * 6e4)) return no('another post went out a moment ago, this one waits');
if (/^sonuc:(fb|nba)/.test(x.k) || /^(full[- ]time|ft)\b/i.test(x.text)) return no('no match results');
const len = [...String(x.text || '')].reduce((n, q) => n + (q.codePointAt(0) > 0x10ff && !(q.codePointAt(0) >= 0x2010 && q.codePointAt(0) <= 0x201f) ? 2 : 1), 0);
if (len < 20 || len > 278 || /#|https?:|@|\?|undefined|null|NaN/.test(x.text)) return no('the text breaks a rule');
if (!(x.size > 60000 && x.size < 4800000)) return no('picture size ' + x.size);
if (j.first && Date.now() - j.first > 160 * 6e4) return no('not fresh any more');
if (/^ikili:/.test(x.k) !== !!x.two) return no('two people need two pictures');
return [{ json: { ...x, go: true }, pairedItem: { item: 0 }, binary: c.binary }];
