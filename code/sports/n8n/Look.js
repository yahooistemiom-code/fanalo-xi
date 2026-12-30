// The watch of Fanalo Sports: one look every 3 minutes. It decides WHEN something may be posted; Sports Desk makes and checks the post.
// Formula 1 and tennis only. News counts from the minute the source put it out; a result only from a race or match that has just ended.
const now = Date.now(), ny = DateTime.now().setZone('America/New_York'), DAY = ny.minus({ hours: 6 }).toISODate(), run = String($execution.id);
const rows = $input.all().map(x => x.json).filter(r => r.k), row = rows.find(r => r.k === 'state');
const quiet = (why, stop) => [{ json: { why, run, jobs: [], stop, k: 'hold', players: '[]', at: now, story: why } }];
if (!row) return quiet('no memory', false);   // better silent than twice
let st = {}; try { st = JSON.parse(row.story || '{}'); } catch (e) {}
// The newest watch takes over at its first look and the older one goes to sleep at its next look: so there is never a gap and never two for long.
const byHand = $('Test start').isExecuted;
if (Number(st.run) > Number(run) && now - Number(row.at) < 15 * 6e4 && !byHand) return quiet('a newer watch is awake', true);
if (!byHand) st.run = run;
if (st.day !== DAY) st = { run: st.run, day: DAY, seen: st.seen || null, done: (st.done || []).slice(-60), wait: st.wait || [], asks: 0, plan: 0, next: 0, rp: st.rp || [], weighed: 0 };
const H = { 'User-Agent': 'FanaloMatchDesk/1.0' }, get = url => this.helpers.httpRequest({ url, json: true, timeout: 15000, headers: H }), jobs = [], log = [];
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase(), esc = t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), last = p => flat(p).split(' ').slice(1).join(' '), named = (t, l) => new RegExp('\\b' + esc(l) + '\\b').test(flat(t));
// 1. Who counts. The first group is known by everybody, the second only with something really big.
const TOP = 'Max Verstappen|Lewis Hamilton|Kimi Antonelli|Lando Norris|Charles Leclerc|George Russell|Oscar Piastri|Fernando Alonso|Novak Djokovic|Carlos Alcaraz|Jannik Sinner|Alexander Zverev|Aryna Sabalenka|Iga Swiatek|Coco Gauff|Elena Rybakina|Naomi Osaka|Rafael Nadal|Roger Federer|Serena Williams|Venus Williams|Nick Kyrgios|Emma Raducanu|Andy Murray|Daniil Medvedev|Ben Shelton|Taylor Fritz'.split('|');
const MORE = 'Carlos Sainz|Isack Hadjar|Liam Lawson|Franco Colapinto|Pierre Gasly|Oliver Bearman|Gabriel Bortoleto|Arvid Lindblad|Sergio Pérez|Valtteri Bottas|Daniel Ricciardo|Sebastian Vettel|Frances Tiafoe|Jack Draper|Holger Rune|Lorenzo Musetti|Stefanos Tsitsipas|Alex de Minaur|Casper Ruud|Arthur Fils|Joao Fonseca|Jessica Pegula|Madison Keys|Mirra Andreeva|Jasmine Paolini|Qinwen Zheng|Alexandra Eala|Paula Badosa|Stan Wawrinka|Maria Sharapova'.split('|');
const STAR = [...TOP, ...MORE];
// People and clubs from outside that the whole world knows: a star of ours together with one of them is a story of its own ("cross"). Cities that also stage a race or a tournament count only as a club name.
const WORLD = /\b(messi|cristiano ronaldo|neymar|mbappe|haaland|lamine yamal|bellingham|vinicius|beckham|zidane|ronaldinho|mohamed salah|harry kane|modric|guardiola|mourinho|klopp|tevez|ibrahimovic|lebron|(?:steph(?:en)? )curry|kevin durant|antetokounmpo|doncic|wembanyama|jokic|michael jordan|shaquille|real madrid|fc barcelona|manchester (?:united|city)|man (?:united|utd|city)|arsenal|liverpool|chelsea|juventus|ac milan|inter milan|bayern|paris saint-germain|psg|boca juniors|river plate|lakers|golden state warriors|knicks|celtics|champions league|premier league|fifa world cup|nba)\b/;
// 2. The safe sources. One is enough.
const FEEDS = { bbct: 'https://feeds.bbci.co.uk/sport/tennis/rss.xml', bbcf: 'https://feeds.bbci.co.uk/sport/formula1/rss.xml', skyt: 'https://www.skysports.com/rss/12110', skyf: 'https://www.skysports.com/rss/12433', atht: 'https://www.nytimes.com/athletic/rss/tennis/', athf: 'https://www.nytimes.com/athletic/rss/formula-1/', guat: 'https://www.theguardian.com/sport/tennis/rss', guaf: 'https://www.theguardian.com/sport/formulaone/rss', auto: 'https://www.autosport.com/rss/f1/news/', moto: 'https://www.motorsport.com/rss/f1/news/', race: 'https://www.the-race.com/rss/' };
const FAST = ['bbct', 'bbcf', 'skyt', 'skyf', 'auto', 'moto'];
const ent = t => t.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&(apos|rsquo|lsquo);/g, "'").replace(/&(ldquo|rdquo);/g, '"').replace(/&nbsp;/g, ' ').replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d)).replace(/&amp;/g, '&');
const plain = t => ent(ent(String(t || '').replace(/<!\[CDATA\[|\]\]>/g, '')).replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const feed = async src => String(await this.helpers.httpRequest({ url: FEEDS[src], timeout: 10000, headers: H })).split(/<item[\s>]/).slice(1).map(x => { const tag = n => (x.match(new RegExp('<' + n + '[^>]*>([\\s\\S]*?)</' + n + '>')) || [])[1] || ''; const link = plain(tag('link')).split('?')[0], a = plain(tag('description')), b = plain(tag('content:encoded')); return { src, link, id: src + '-' + (link.replace(/\/$/, '').split('/').filter(p => p.length > 6).pop() || link).slice(-70), title: plain(tag('title')), about: a, text: b.length > a.length ? b : a, at: Date.parse(plain(tag('pubDate'))) }; }).filter(x => x.at && x.link && x.title);
st.out = Object.fromEntries(Object.entries(st.out || {}).filter(([, t]) => now - t < 14 * 6e4));
const NAMES = new Set(STAR.flatMap(n => flat(n).split(' '))), seen = new Set(st.seen || []), first = !st.seen, items = [], bad = /\b(quiz|podcast|newsletter|how to watch|live stream|tv (?:channel|guide|schedule)|betting|odds|picks|predictions?|fantasy|gallery|in pictures|ticket\w*|hospitality|wallpaper|lego|video game|drink[- ]driv\w*|police|arrest\w*|charged|court of|lawsuit|rape|assault|domestic|dies|dead|death|killed|funeral|cancer|suicide|gaza|israel\w*|trump|motogp|f2|formula 2|formula e|indycar|nascar|padel|pickleball)\b/i;
const kindOf = t => Object.entries({ quote: /["“”‘]|\bsays?\b|\badmits?\b|\breveals?\b|\bjokes?\b|\bexplains?\b|\bslams?\b|\bhits? (?:back|out)\b|\bwarns?\b|\binsists?\b/i, move: /\b(sign(?:s|ed|ing)?|join(?:s|ed)?|leav(?:e|es|ing)|left|contract|extension|split(?:s|ting)?|part(?:s|ed)? (?:ways|company)|replac\w+|appoint\w*|sack\w*|fired?|coach)\b/i, out: /\b(withdr[ae]w\w*|out of|miss(?:es|ing)?|injur\w+|surgery|pulls? out|skip\w*|retir\w+|comeback|return\w*|wild ?card|ban(?:ned)?|suspen\w+|penalt\w+|disqualif\w+)\b/i, mark: /\b(record|histor\w+|first|youngest|oldest|most|streak|milestone|\d+(?:st|nd|rd|th))\b/i, list: /\b(vot(?:e|ed|es)|poll|rank(?:s|ed|ing|ings)|award\w*|named|best)\b/i, warm: /\b(tribute|tears?|emotional|hug\w*|surpris\w+|fans?|family|birthday|wedding|married|engaged|baby|gift|heartwarming|embrace\w*|touching|farewell|honou?r\w*)\b/i, cross: WORLD, look: /\b(outfit|helmet|livery|dress\w*|kit|wears?|wore|racket|shoes|unveil\w*|special design|haircut)\b/i, win: /\b(w[io]ns?|beat\w*|defeat\w*|title|champion\w*|pole|podium|victory|stun\w*|upset|crash\w*|final|knock\w*)\b/i }).filter(([k, r]) => r.test(k === 'cross' ? flat(t) : t)).map(([k]) => k);
try {
  for (const lg of ['racing/f1', 'tennis/atp']) for (const a of (await get('https://site.api.espn.com/apis/site/v2/sports/' + lg + '/news?limit=20')).articles || []) if (a.id && ['HeadlineNews', 'Story'].includes(a.type)) items.push({ src: 'espn', id: 'espn-' + a.id, title: String(a.headline || ''), about: String(a.description || ''), text: '', at: Date.parse(a.published), link: '' });
} catch (e) { log.push('espn: ' + e.message); }
// football and basketball pages: only a story that names one of our stars in full is taken in
if (Math.floor(now / 18e4) % 3 === 0 || first) for (const lg of ['soccer/all', 'basketball/nba']) try {
  for (const a of (await get('https://site.api.espn.com/apis/site/v2/sports/' + lg + '/news?limit=50')).articles || []) if (a.id && ['HeadlineNews', 'Story'].includes(a.type) && STAR.some(n => flat(a.headline + ' ' + a.description).includes(flat(n)))) items.push({ src: 'espn', id: 'espn-' + a.id, title: String(a.headline || ''), about: String(a.description || ''), text: '', at: Date.parse(a.published), link: '', far: true });
} catch (e) { log.push(lg + ': ' + e.message); }
const load = async L => { const R = await Promise.allSettled(L.map(feed)); L.forEach((s, i) => { if (R[i].status === 'fulfilled') { items.push(...R[i].value); if (!R[i].value.length) log.push(s + ': empty'); } else log.push(s + ': ' + String((R[i].reason || {}).message).slice(0, 60)); }); };
await load(Math.floor(now / 18e4) % 2 && !first ? FAST : Object.keys(FEEDS));
if (first) { for (const x of items) seen.add(x.id); log.push('first look: ' + items.length + ' old stories put aside'); }
else {
  const fresh = items.filter(x => !seen.has(x.id) && now - x.at > -10 * 6e4 && now - x.at < 60 * 6e4).sort((a, b) => b.at - a.at);
  for (const x of items) if (now - x.at >= 60 * 6e4) seen.add(x.id);
  for (const x of fresh) {
    if ((st.asks || 0) >= 30 || jobs.length >= 2) break;
    seen.add(x.id);
    const K = kindOf(x.title); if (!K.includes('cross') && WORLD.test(flat(x.about))) K.push('cross'); if (bad.test(x.title) || !K.length) continue;
    const who = STAR.filter(n => (x.far ? flat(x.title + ' ' + x.about).includes(flat(n)) : named(x.title, last(n))) && (flat(x.title + ' ' + x.about + ' ' + x.text).includes(flat(n)) || (TOP.includes(n) && !/williams$/i.test(n)))).sort((a, b) => flat(x.title).indexOf(last(a)) - flat(x.title).indexOf(last(b)));
    if (!who.length || (!TOP.includes(who[0]) && !K.some(k => ['mark', 'move', 'out', 'win', 'warm', 'look', 'cross'].includes(k)))) continue;
    // told before by anybody? the same person and the same kind of event in an older headline
    if (st.out[last(who[0])]) { seen.delete(x.id); continue; }   // the desk is busy with this person: a second source waits, and comes back only if the first gave no post
    const old = items.find(o => o !== x && x.at - o.at > 60 * 6e4 && now - o.at < 40 * 36e5 && named(o.title, last(who[0])) && kindOf(o.title).some(k => k !== 'quote' && k !== 'mark' && K.includes(k)) && flat(o.title).split(/\W+/).filter(w => w.length > 4 && flat(x.title).includes(w) && !NAMES.has(w)).length >= 2);
    if (old) { log.push(x.id + ' was told before: ' + old.id); continue; }
    st.asks = (st.asks || 0) + 1; st.out[last(who[0])] = now; jobs.push({ slot: 'news', article: { id: x.id, src: x.src, link: x.link, title: x.title, about: x.about.slice(0, 600), text: x.text.slice(0, 6000), first: x.at, who, kinds: K } }); log.push('ask: ' + x.id);
  }
}
st.seen = [...seen].slice(-900);
// 3. Results from the tables themselves.
const d8 = ms => new Date(ms).toISOString().slice(0, 10).replace(/-/g, ''), done = new Set(st.done || []);
if (now >= (st.next || 0)) try {
  st.next = now + 8 * 6e4; let busy = false;
  const F = (await get('https://site.api.espn.com/apis/site/v2/sports/racing/f1/scoreboard')).events || [];
  for (const e of F) for (const c of e.competitions || []) {
    if ((c.type || {}).abbreviation !== 'Race') continue; const k = 'f1-' + e.id, t = Date.parse(c.date);
    if (now > t && now < t + 6 * 36e5) busy = true;
    if (done.has(k) || c.status.type.state !== 'post') continue; done.add(k);
    if (c.status.type.completed && now - t < 6 * 36e5) st.wait.push({ k: 'sonuc:' + k, at: now, n: 0, job: { try: ['race'], day: d8(t) } });
  }
  for (const t of ['atp', 'wta']) for (const e of (await get('https://site.api.espn.com/apis/site/v2/sports/tennis/' + t + '/scoreboard')).events || []) {
    const big = e.major || /ATP Finals|WTA Finals|Indian Wells|BNP Paribas|Miami|Monte|Madrid|Rome|Internazionali|Italian|Canad|Cincinnati|Shanghai|Paris Masters|Six Kings|China Open|Wuhan|Doha|Qatar|Dubai/i.test(e.name);
    if (!big) continue;
    for (const g of e.groupings || []) { if (g.grouping.slug !== (t === 'atp' ? 'mens-singles' : 'womens-singles')) continue;
      for (const c of g.competitions || []) {
        const k = 't-' + c.id, s = Date.parse(c.date), rd = (c.round || {}).displayName || '';
        if (c.status.type.state === 'in') busy = true;
        if (done.has(k) || c.status.type.state !== 'post' || !(e.major || rd === 'Final')) continue;
        if (now - s > 9 * 36e5) continue;
        done.add(k); if (c.status.type.completed) st.wait.push({ k: 'sonuc:' + k, at: now, n: 0, final: rd === 'Final', job: { try: ['match'], tour: t, match: String(c.id), day: d8(s) } });
      } }
  }
  if (busy) st.next = now + 2 * 6e4;
} catch (e) { log.push('results: ' + e.message); }
st.done = [...done].slice(-400);
// A result first looks for a photo of that very day, again after 12 and 30 minutes; then any good photo of the winner will do.
const shown = new Set(rows.map(r => r.k));
st.wait = (st.wait || []).filter(w => !shown.has(w.k) && now - w.at < 100 * 6e4 && w.n < 4);
for (const w of st.wait) if (now - w.at >= [0, 12, 30, 48][w.n] * 6e4 && jobs.length < 3) { w.n++; jobs.push({ slot: 'result', big: w.final || w.job.try[0] === 'race', job: { ...w.job, near: w.n < 3 } }); }
// 4. One planned post a day, two names side by side, early afternoon in New York; the second try comes in the evening when nothing went out.
const h = ny.hour + ny.minute / 60, today = rows.filter(r => !['state', 'hold'].includes(r.k) && !/^repost:/.test(r.k) && now - Number(r.at) < 12 * 36e5).length;
if (!jobs.length && ((h >= 13 && h < 15 && !st.plan) || (h >= 19 && h < 21 && st.plan < 2 && !today))) { st.plan = h < 15 ? 1 : 2; jobs.push({ slot: 'plan', job: { try: ['pair'] } }); }
// 5. At most one giant moment a day from our own football and basketball accounts, as a repost. Their tables are only read. Ten minutes of patience: a post they take back is not shared.
const ripe = ms => now - Number(ms) > 10 * 6e4 && now - Number(ms) < 3 * 36e5, asked = new Set(st.rp || []), other = n => { try { return $(n).all().map(x => x.json); } catch (e) { log.push(n + ': ' + e.message); return []; } };
if (!jobs.length && h >= 9 && h < 23 && !rows.some(r => /^repost:/.test(r.k) && now - Number(r.at) < 20 * 36e5) && (st.weighed || 0) < 20) {
  const soft = /\b(reportedly|per reports?|could|would|might|may|wants?|interest\w*|keen|consider\w*|close to|set to|expected|target|proposed|enquired|talks|says|said|claims?|admits?)\b|["“”]|\?/i, plainText = t => String(t || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
  const F = other('Football posts').filter(r => r.durum === 'YAYINDA' && /^\d{15,20}$/.test(String(r.tweet)) && r.tur !== 'yassiz' && ['kesin', 'resmi'].includes(r.kesinlik) && ripe(r.atildi_ms) && r.metin && !soft.test(plainText(r.metin))).map(r => ({ from: 'fc', k: 'fc-' + r.kimlik, id: String(r.tweet), text: String(r.metin) }));
  const NBA = 'LeBron James|Stephen Curry|Kevin Durant|Giannis Antetokounmpo|Luka Doncic|Nikola Jokic|Victor Wembanyama|Shai Gilgeous-Alexander|Anthony Davis|Joel Embiid|Jayson Tatum|Anthony Edwards|Kawhi Leonard|James Harden|Kyrie Irving|Damian Lillard|Jimmy Butler|Devin Booker|Donovan Mitchell|Ja Morant|Zion Williamson|Cooper Flagg'.split('|');
  const B = other('Basketball posts').map(r => ({ ...r, who: (() => { try { return JSON.parse(r.players)[0]; } catch (e) { return ''; } })() })).filter(r => /^news:/.test(r.k) && ripe(r.at) && NBA.includes(r.who) && /trade|sign|join|mvp|record|champion|retire/i.test(r.k)).map(r => ({ from: 'hoops', k: r.k, at: Number(r.at), who: r.who }));
  const c = [...B, ...F].find(x => !asked.has(x.k)); if (c) { asked.add(c.k); st.weighed = (st.weighed || 0) + 1; jobs.push({ slot: 'repost', ...c }); log.push('weigh: ' + c.k); }
}
st.rp = [...asked].slice(-60);
const dry = $('Test start').isExecuted;   // started by hand = nothing is posted
return [{ json: { run, log, jobs: jobs.map(j => ({ ...j, dry })), stop: false, k: 'state', players: '[]', at: now, story: JSON.stringify(st) } }];
