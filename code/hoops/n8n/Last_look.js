// The last gate, seconds before X: still fresh, not shown before, the words obey the rules, the picture is whole.
const c = $('Card').first(), j = $('Job').first().json, x = c.json, H = { 'User-Agent': 'FanaloMatchDesk/1.0' }, no = why => [{ json: { go: false, why } }];
if (j.dry) return no('dry run, not posted');
const rows = $('Shown again').all().map(r => r.json).filter(r => r.k); if (!rows.length) return no('the list of shown cards could not be read');
if (rows.some(r => r.k === x.k || (x.story && String(r.story) === x.story))) return no('already shown');
if (rows.filter(r => !['state', 'hold'].includes(r.k) && Date.now() - Number(r.at) < 20 * 36e5).length >= (j.job.news ? 8 : 5)) return no('enough posts today');
if (!x.text || x.text.length > 275 || /#|https?:|@|\?|undefined|null|NaN/.test(x.text)) return no('the text breaks a rule');
if (!(x.size > 80000 && x.size < 4800000)) return no('picture size ' + x.size);
if (j.job.news) {
  if (Date.now() - j.first > 75 * 6e4) return no('not fresh any more');
  const n = j.job.news, who = JSON.parse(x.players || '[]')[0];
  if (rows.some(r => /^(news|soz):/.test(r.k) && Date.now() - Number(r.at) < (n.src ? 12 : 2) * 36e5 && (() => { try { return JSON.parse(r.players)[0] === who; } catch (e) { return false; } })())) return no('he was breaking news a moment ago');
  const FEEDS = { realgm: 'https://basketball.realgm.com/rss/wiretap/0/0.xml', athletic: 'https://www.nytimes.com/athletic/rss/nba/', yahoo: 'https://sports.yahoo.com/nba/rss/', cbs: 'https://www.cbssports.com/rss/headlines/nba/', rumors: 'https://www.hoopsrumors.com/feed', eurohoops: 'https://www.eurohoops.net/en/feed/', sportando: 'https://sportando.basketball/en/feed/' };
  if (n.src) { try { if (!FEEDS[n.src] || !n.link || !String(await this.helpers.httpRequest({ url: FEEDS[n.src], timeout: 15000, headers: H })).includes(n.link)) return no('the story is gone'); } catch (e) { return no('the story could not be read again'); } }
  else try { const h = ((await this.helpers.httpRequest({ url: 'https://content.core.api.espn.com/v1/sports/news/' + x.story, json: true, timeout: 15000, headers: H })).headlines || [])[0]; if (!h) return no('the story is gone'); } catch (e) { return no('the story could not be read again'); }
}
if (j.job.day && DateTime.now().setZone('America/New_York').minus({ hours: 6 }).toISODate() !== j.job.day) return no('that was yesterday');
if (/^ikili:/.test(x.k) !== !!x.two && !x.story) return no('two men need two pictures');
return [{ json: { ...x, go: true }, pairedItem: { item: 0 }, binary: c.binary }];
