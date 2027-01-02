// The watch of Fanalo Esports: a short look every 10 minutes, then it ends (no long sleeping run: the server has 887 MB for four desks).
// It decides WHICH story is asked about. At most one story a look, at most five posts a day, one hour between two posts (the owner, 2 Jan 2027).
const now = Date.now(), rows = $('State').all().map(x => x.json).filter(r => r.k), row = rows.find(r => r.k === 'state'), dry = $('Test start').isExecuted;
const DAY = DateTime.now().setZone('America/Toronto').minus({ hours: 5 }).toISODate(), log = [], H = { 'User-Agent': 'FanaloMatchDesk/1.0' };
if (!row) return [{ json: { log: ['no memory: silent'], jobs: [], k: 'hold', players: '[]', at: now, story: 'no memory' } }];   // better silent than twice
let st = {}; try { st = JSON.parse(row.story || '{}'); } catch (e) {}
if (st.day !== DAY) st = { ...st, day: DAY, asks: 0 };
//LISTS
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase();
// Only sites whose own rules allow programs (checked 2 Jan 2027). Left out on purpose: Esports.net and Google News (their robots.txt closes the feed), Sheep Esports, Dot Esports, Inven, bo3.gg (403), Flickr (closed to programs)
const FEEDS = { hltv: 'https://www.hltv.org/rss/news', vlr: 'https://www.vlr.gg/rss', dust: 'https://www.dust2.us/rss', pley: 'https://www.pley.gg/feed/', insider: 'https://esportsinsider.com/feed', ginx: 'https://www.ginx.tv/en/rss', mais: 'https://maisesports.com.br/feed/', dexlol: 'https://www.dexerto.com/league-of-legends/feed/', dexesp: 'https://www.dexerto.com/esports/feed/' };
const ent = t => t.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&(apos|rsquo|lsquo);/g, "'").replace(/&(ldquo|rdquo);/g, '"').replace(/&nbsp;/g, ' ').replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d)).replace(/&amp;/g, '&');
const plain = t => ent(ent(String(t || '').replace(/<!\[CDATA\[|\]\]>/g, '')).replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const parse = (src, xml) => String(xml).split(/<item[\s>]/).slice(1).map(x => { const raw = n => (x.match(new RegExp('<' + n + '[^>]*>([\\s\\S]*?)</' + n + '>')) || [])[1] || '', link = plain(raw('link')).split('?')[0], a = plain(raw('description')), b = plain(raw('content:encoded')); return { src, link, id: src + '-' + link.replace(/\/$/, '').split('/').slice(src === 'hltv' || src === 'vlr' ? -2 : -1).join('-').slice(-80), title: plain(raw('title')), about: a, text: b.length > a.length + 40 ? b : a, img: ((ent(x).match(/<(?:media:content|media:thumbnail|enclosure|img)[^>]*?(?:url|src)="(https:\/\/[^"]+)"/) || [])[1] || ''), at: Date.parse(plain(raw('pubDate'))) }; }).filter(x => x.at && x.link && x.title);
const names = Object.keys(FEEDS), R = await Promise.allSettled(names.map(s => this.helpers.httpRequest({ url: FEEDS[s], timeout: 12000, headers: H }))), items = [];
R.forEach((r, i) => { const L = r.status === 'fulfilled' ? parse(names[i], r.value) : []; items.push(...L); if (!L.length) log.push(names[i] + ': ' + (r.status === 'fulfilled' ? 'empty' : String((r.reason || {}).message).slice(0, 60))); });
const short = id => { let h = 5381, g = 52711; for (const c of id) { h = (h * 33 ^ c.charCodeAt(0)) >>> 0; g = (g * 31 + c.charCodeAt(0)) >>> 0; } return h.toString(36) + g.toString(36).slice(-3); }, first = !st.seen, seen = new Set(st.seen || []), jobs = [];
const posts = rows.filter(r => /^haber:/.test(r.k)), today = posts.filter(r => now - Number(r.at) < 20 * 36e5).length, lastPost = Math.max(0, ...posts.map(r => Number(r.at) || 0)), HOURS = 5;
if (first) { items.forEach(x => seen.add(short(x.id))); log.push('first look: ' + items.length + ' old stories put aside'); }
else {
  items.filter(x => now - x.at >= HOURS * 36e5).forEach(x => seen.add(short(x.id)));
  const fresh = items.filter(x => !seen.has(short(x.id)) && x.at - now < 10 * 6e4).map(x => ({ x, p: pick(x) })), wait = now - lastPost < 61 * 6e4 || today >= 5;
  for (const f of fresh) if (!f.p) seen.add(short(f.x.id));
  const good = fresh.filter(f => f.p).sort((a, b) => b.p.weight - a.p.weight || b.x.at - a.x.at);
  if (wait && good.length) log.push(good.length + ' stories wait');   // they stay unseen, so nothing is lost
  else for (const { x, p } of good) {
    if ((st.asks || 0) >= 24) { log.push('enough questions today'); break; }
    seen.add(short(x.id));
    // two sites with one story: the second one is only asked when it is about something else
    const W = t => new Set((flat(t).match(/[a-z0-9]{4,}/g) || [])), a = W(x.title), twin = (st.told || []).find(o => now - o.at < 48 * 36e5 && String(o.who).split('|').some(w => p.who.includes(w)) && (String(o.kind).split('|').some(k => k !== 'quote' && p.kinds.includes(k)) || [...a].filter(w => W(o.title).has(w)).length >= 3));
    if (twin) { log.push(x.id + ' told before: ' + twin.title.slice(0, 60)); continue; }
    st.asks = (st.asks || 0) + 1; st.told = [...(st.told || []), { at: now, who: p.who.join('|'), kind: p.kinds.join('|'), title: x.title.slice(0, 120) }].slice(-60);
    jobs.push({ dry, article: { ...x, text: x.text.slice(0, 7000), first: x.at, who: p.who, game: p.game, kinds: p.kinds, org: p.org } }); log.push('ask: ' + x.id); break;
  }
}
st.seen = [...seen].slice(-900);
return [{ json: { log, jobs, k: 'state', players: '[]', at: now, story: JSON.stringify(st) } }];
