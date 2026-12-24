// The last gate, seconds before X: still fresh, not shown before, the words obey the rules, the picture is whole.
const c = $('Card').first(), j = $('Job').first().json, x = c.json, H = { 'User-Agent': 'FanaloMatchDesk/1.0' }, no = why => [{ json: { go: false, why } }];
if (j.dry) return no('dry run, not posted');
const rows = $('Shown again').all().map(r => r.json).filter(r => r.k); if (!rows.length) return no('the list of shown cards could not be read');
if (rows.some(r => r.k === x.k || (x.story && String(r.story) === x.story))) return no('already shown');
if (rows.filter(r => !['state', 'hold'].includes(r.k) && Date.now() - Number(r.at) < 20 * 36e5).length >= 5) return no('five posts today');
if (!x.text || x.text.length > 275 || /#|https?:|@|\?|undefined|null|NaN/.test(x.text)) return no('the text breaks a rule');
if (!(x.size > 80000 && x.size < 4800000)) return no('picture size ' + x.size);
if (j.job.news) {
  if (Date.now() - j.first > 75 * 6e4) return no('not fresh any more');
  try { const h = ((await this.helpers.httpRequest({ url: 'https://content.core.api.espn.com/v1/sports/news/' + x.story, json: true, timeout: 15000, headers: H })).headlines || [])[0]; if (!h) return no('the story is gone'); } catch (e) { return no('the story could not be read again'); }
}
if (j.job.day && DateTime.now().setZone('America/New_York').minus({ hours: 6 }).toISODate() !== j.job.day) return no('that was yesterday');
if (/^tonight:/.test(x.k)) { const e = await this.helpers.httpRequest({ url: 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event=' + x.k.split(':')[1], json: true, timeout: 15000, headers: H }); if (e.header.competitions[0].status.type.state !== 'pre') return no('the game has started'); }
return [{ json: { ...x, go: true }, pairedItem: { item: 0 }, binary: c.binary }];
