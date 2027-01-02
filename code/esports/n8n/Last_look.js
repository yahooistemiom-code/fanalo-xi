// The last gate, seconds before X: not shown before, still fresh, the words obey the rules, the picture is whole. And the lock: nothing goes out before the owner has said "basla".
const x = $('Card').first().json, n = $('Job').first().json.news, no = why => [{ json: { go: false, why, text: x.text } }], rows = $('Shown again').all().map(r => r.json).filter(r => r.k); if (!rows.length) return no('the list of shown posts could not be read');
if ($('Plan').first().json.dry) return no('dry run, not posted');
if (!rows.some(r => r.k === 'acik' && r.story === 'evet')) return no('the desk is not opened yet: the owner has not said basla');
const posts = rows.filter(r => /^haber:/.test(r.k)), age = r => Date.now() - Number(r.at); if (posts.some(r => r.k === x.k)) return no('already shown'); if (posts.filter(r => age(r) < 20 * 36e5).length >= 5) return no('five posts today'); if (posts.some(r => age(r) < 50 * 6e4)) return no('a post went out a moment ago');
if (!(x.size > 60000 && x.size < 4800000)) return no('picture size ' + x.size); if (Date.now() - n.first > 9 * 36e5) return no('not fresh any more');
if (/#|https?:|@|undefined|null|NaN/.test(x.text) || x.text.length < 50) return no('the text breaks a rule'); return [{ json: { ...x, go: true } }];
