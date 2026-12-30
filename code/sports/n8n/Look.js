// The watch of Fanalo Sports: one look every 3 minutes. It decides WHEN something may be posted; Sports Desk makes and checks the post.
// The big news of all sports (the owner, 30 Dec 2026): football and basketball first, then Formula 1, tennis and golf. News counts from the minute the source put it out; a result only from a race or match that has just ended.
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
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase(), esc = t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), SHORT = {"Vinícius Júnior": "Vinícius", "Son Heung-Min": "Son Heung-Min"}, last = p => flat(SHORT[p] || (p.includes(' ') ? p.split(' ').slice(1).join(' ') : p)), named = (t, l) => new RegExp('\\b' + esc(l) + '\\b').test(flat(t));
// 1. Who counts. The first group is known by everybody, the second only with something really big.
const TOP = 'Max Verstappen|Lewis Hamilton|Kimi Antonelli|Lando Norris|Charles Leclerc|George Russell|Oscar Piastri|Fernando Alonso|Novak Djokovic|Carlos Alcaraz|Jannik Sinner|Alexander Zverev|Aryna Sabalenka|Iga Swiatek|Coco Gauff|Elena Rybakina|Naomi Osaka|Rafael Nadal|Roger Federer|Serena Williams|Venus Williams|Nick Kyrgios|Emma Raducanu|Andy Murray|Daniil Medvedev|Ben Shelton|Taylor Fritz|Christian Horner|Toto Wolff|Fred Vasseur'.split('|');
const MORE = 'Carlos Sainz|Isack Hadjar|Liam Lawson|Franco Colapinto|Pierre Gasly|Oliver Bearman|Gabriel Bortoleto|Arvid Lindblad|Sergio Pérez|Valtteri Bottas|Daniel Ricciardo|Sebastian Vettel|Frances Tiafoe|Jack Draper|Holger Rune|Lorenzo Musetti|Stefanos Tsitsipas|Alex de Minaur|Casper Ruud|Arthur Fils|Joao Fonseca|Jessica Pegula|Madison Keys|Mirra Andreeva|Jasmine Paolini|Qinwen Zheng|Alexandra Eala|Paula Badosa|Stan Wawrinka|Maria Sharapova'.split('|');
// football, basketball and golf: only names the whole world knows. The same lists stand in isim.json for the photo search (kural.cjs compares them).
const FOOT = 'Cristiano Ronaldo|Lionel Messi|Kylian Mbappé|Erling Haaland|Lamine Yamal|Vinícius Júnior|Jude Bellingham|Mohamed Salah|Neymar|Harry Kane|Ousmane Dembélé|Raphinha|Robert Lewandowski|Kevin De Bruyne|Luka Modric|Bukayo Saka|Cole Palmer|Florian Wirtz|Jamal Musiala|Pedri|Bruno Fernandes|Marcus Rashford|Virgil van Dijk|Phil Foden|Declan Rice|Antoine Griezmann|Rodri|Achraf Hakimi|Michael Olise|Arda Güler|Kenan Yildiz|Endrick|Paul Pogba|Sergio Ramos|Thibaut Courtois|Gianluigi Donnarumma|Victor Osimhen|Rafael Leão|Son Heung-Min|Alexander Isak|Khvicha Kvaratskhelia|Julián Álvarez|Lautaro Martínez|Federico Valverde|Trent Alexander-Arnold|José Mourinho|Pep Guardiola|Jürgen Klopp|Carlo Ancelotti|Mikel Arteta|Diego Simeone|Xabi Alonso|Luis Enrique|Hansi Flick|Zinedine Zidane|Mauricio Pochettino|Thomas Tuchel|David Beckham|Zlatan Ibrahimovic'.split('|');
const NBA = 'LeBron James|Stephen Curry|Kevin Durant|Giannis Antetokounmpo|Luka Doncic|Nikola Jokic|Victor Wembanyama|Shai Gilgeous-Alexander|Anthony Davis|Joel Embiid|Jayson Tatum|Jaylen Brown|Anthony Edwards|Kawhi Leonard|James Harden|Kyrie Irving|Damian Lillard|Jimmy Butler|Devin Booker|Donovan Mitchell|Ja Morant|Zion Williamson|Cooper Flagg|Jalen Brunson|Karl-Anthony Towns|Draymond Green|Klay Thompson|Russell Westbrook|Chris Paul|Paul George|Trae Young'.split('|');
const GOLF = 'Tiger Woods|Rory McIlroy|Scottie Scheffler|Bryson DeChambeau|Jon Rahm|Brooks Koepka|Jordan Spieth|Phil Mickelson|Xander Schauffele|Nelly Korda'.split('|');
const ONE = 'Cristiano Ronaldo|Lionel Messi|Kylian Mbappé|Erling Haaland|Lamine Yamal|Vinícius Júnior|Jude Bellingham|Mohamed Salah|José Mourinho|Pep Guardiola|Jürgen Klopp|LeBron James|Luka Doncic|Nikola Jokic|Victor Wembanyama|Giannis Antetokounmpo|Rory McIlroy|Bryson DeChambeau'.split('|');   // their last name alone says who it is
const STAR = [...TOP, ...MORE, ...FOOT, ...NBA, ...GOLF], OF = { football: FOOT, nba: NBA, golf: GOLF }, starsOf = sp => OF[sp] || [...TOP, ...MORE];
const FIRST = 'LeBron James|Stephen Curry|Kevin Durant|Giannis Antetokounmpo|Luka Doncic|Nikola Jokic|Victor Wembanyama|Shai Gilgeous-Alexander|Anthony Edwards|Jayson Tatum'.split('|');
const GIANT = 'Real Madrid|Barcelona|Atlético Madrid|Manchester United|Manchester City|Liverpool|Arsenal|Chelsea|Bayern Munich|Borussia Dortmund|Juventus|AC Milan|Internazionale|Napoli|Paris Saint-Germain'.split('|');
// People and clubs from outside that the whole world knows: a star of ours together with one of them is a story of its own ("cross"). Cities that also stage a race or a tournament count only as a club name.
const WORLD = /\b(messi|cristiano ronaldo|neymar|mbappe|haaland|lamine yamal|bellingham|vinicius|beckham|zidane|ronaldinho|mohamed salah|harry kane|modric|guardiola|mourinho|klopp|tevez|ibrahimovic|lebron|(?:steph(?:en)? )curry|kevin durant|antetokounmpo|doncic|wembanyama|jokic|michael jordan|shaquille|real madrid|fc barcelona|manchester (?:united|city)|man (?:united|utd|city)|arsenal|liverpool|chelsea|juventus|ac milan|inter milan|bayern|paris saint-germain|psg|boca juniors|river plate|lakers|golden state warriors|knicks|celtics|champions league|premier league|fifa world cup|nba)\b/;
// 2. The safe sources. One is enough.
const FEEDS = { bbct: 'https://feeds.bbci.co.uk/sport/tennis/rss.xml', bbcf: 'https://feeds.bbci.co.uk/sport/formula1/rss.xml', skyt: 'https://www.skysports.com/rss/12110', skyf: 'https://www.skysports.com/rss/12433', atht: 'https://www.nytimes.com/athletic/rss/tennis/', athf: 'https://www.nytimes.com/athletic/rss/formula-1/', guat: 'https://www.theguardian.com/sport/tennis/rss', guaf: 'https://www.theguardian.com/sport/formulaone/rss', auto: 'https://www.autosport.com/rss/f1/news/', moto: 'https://www.motorsport.com/rss/f1/news/', race: 'https://www.the-race.com/rss/', bbcs: 'https://feeds.bbci.co.uk/sport/football/rss.xml', skys: 'https://www.skysports.com/rss/12040', guas: 'https://www.theguardian.com/football/rss', aths: 'https://www.nytimes.com/athletic/rss/football/', athn: 'https://www.nytimes.com/athletic/rss/nba/', guan: 'https://www.theguardian.com/sport/nba/rss', bbcn: 'https://feeds.bbci.co.uk/sport/basketball/rss.xml', bbcg: 'https://feeds.bbci.co.uk/sport/golf/rss.xml', skyg: 'https://www.skysports.com/rss/12176', athg: 'https://www.nytimes.com/athletic/rss/golf/' };
const SPORT = src => /^(bbcs|skys|guas|aths|fc)$/.test(src) ? 'football' : /n$/.test(src) && src !== 'espn' ? 'nba' : /^(bbc|sky|ath)g$/.test(src) ? 'golf' : /t$/.test(src) ? 'tennis' : 'f1';
const FAST = ['bbcs', 'skys', 'guas', 'athn', 'bbcf', 'bbct', 'auto'];
const ent = t => t.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&(apos|rsquo|lsquo);/g, "'").replace(/&(ldquo|rdquo);/g, '"').replace(/&nbsp;/g, ' ').replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d)).replace(/&amp;/g, '&');
const plain = t => ent(ent(String(t || '').replace(/<!\[CDATA\[|\]\]>/g, '')).replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const feed = async src => String(await this.helpers.httpRequest({ url: FEEDS[src], timeout: 10000, headers: H })).split(/<item[\s>]/).slice(1).map(x => { const tag = n => (x.match(new RegExp('<' + n + '[^>]*>([\\s\\S]*?)</' + n + '>')) || [])[1] || ''; const link = plain(tag('link')).split('?')[0], a = plain(tag('description')), b = plain(tag('content:encoded')); return { src, sport: SPORT(src), link, id: SPORT(src) + '.' + src + '-' + (link.replace(/\/$/, '').split('/').filter(p => p.length > 6).pop() || link).slice(-70), title: plain(tag('title')), about: a, text: b.length > a.length ? b : a, at: Date.parse(plain(tag('pubDate'))) }; }).filter(x => x.at && x.link && x.title);
st.out = Object.fromEntries(Object.entries(st.out || {}).filter(([, t]) => now - t < 14 * 6e4));
const NAMES = new Set(STAR.flatMap(n => flat(n).split(' '))), short = id => { let h = 5381, g = 52711; for (const c of id) { h = (h * 33 ^ c.charCodeAt(0)) >>> 0; g = (g * 31 + c.charCodeAt(0)) >>> 0; } return h.toString(36) + g.toString(36).slice(-3); }, SEEN = new Set((st.seen || []).filter(x => !x.includes('.'))), seen = { has: id => SEEN.has(short(id)), add: id => SEEN.add(short(id)), delete: id => SEEN.delete(short(id)) }, first = !st.seen || st.seen.some(x => x.includes('.')), items = [], bad = /\b(quiz|podcast|newsletter|how to watch|live stream|tv (?:channel|guide|schedule)|betting|odds|picks|predictions?|fantasy|gallery|in pictures|ticket\w*|hospitality|wallpaper|lego|video game|drink[- ]driv\w*|police|arrest\w*|charged|court of|lawsuit|rape|assault|domestic|dies|dead|death|killed|funeral|cancer|suicide|gaza|israel\w*|trump|motogp|f2|formula 2|formula e|indycar|nascar|padel|pickleball)\b/i;
const kindOf = t => Object.entries({ quote: /["“”‘]|(?:^|[\s:])'[A-Z]|\bsays?\b|\badmits?\b|\breveals?\b|\bjokes?\b|\bexplains?\b|\bslams?\b|\bhits? (?:back|out)\b|\bwarns?\b|\binsists?\b/i, move: /\b(trad(?:e|es|ed|ing)|deal|waive[sd]?|buyout|acquir\w+|lands?|hire[sd]?|dismiss\w*|sell|sold|sign(?:s|ed|ing)?|join(?:s|ed)?|leav(?:e|es|ing)|left|contract|extension|split(?:s|ting)?|part(?:s|ed)? (?:ways|company)|replac\w+|appoint\w*|sack\w*|fired?|coach)\b/i, out: /\b(withdr[ae]w\w*|out of|miss(?:es|ing)?|injur\w+|surgery|pulls? out|skip\w*|retir\w+|comeback|return\w*|wild ?card|ban(?:ned)?|suspen\w+|penalt\w+|disqualif\w+)\b/i, mark: /\b(record|histor\w+|first|youngest|oldest|most|streak|milestone|\d+(?:st|nd|rd|th))\b/i, list: /\b(vot(?:e|ed|es)|poll|rank(?:s|ed|ing|ings)|award\w*|named|best)\b/i, warm: /\b(tribute|tears?|emotional|hug\w*|surpris\w+|fans?|family|birthday|wedding|married|engaged|baby|gift|heartwarming|embrace\w*|touching|farewell|honou?r\w*)\b/i, cross: WORLD, look: /\b(outfit|helmet|livery|dress\w*|kit|wears?|wore|racket|shoes|unveil\w*|special design|haircut)\b/i, win: /\b(w[io]ns?|beat\w*|defeat\w*|title|champion\w*|pole|podium|victory|stun\w*|upset|crash\w*|final|knock\w*)\b/i }).filter(([k, r]) => r.test(k === 'cross' ? flat(t) : t)).map(([k]) => k);
// ESPN: football and basketball at every look, the others at every third
for (const [lg, sport] of [['soccer/all', 'football'], ['basketball/nba', 'nba'], ...(Math.floor(now / 18e4) % 3 === 0 || first ? [['racing/f1', 'f1'], ['tennis/atp', 'tennis'], ['golf/pga', 'golf']] : [])]) try {
  for (const a of (await get('https://site.api.espn.com/apis/site/v2/sports/' + lg + '/news?limit=' + (/soc|bas/.test(lg) ? 50 : 20))).articles || []) if (a.id && ['HeadlineNews', 'Story'].includes(a.type)) items.push({ src: 'espn', sport, id: sport + '.espn-' + a.id, title: String(a.headline || ''), about: String(a.description || ''), text: '', at: Date.parse(a.published), link: '' });
} catch (e) { log.push(lg + ': ' + e.message); }
// what our football desk has posted: it reads far more sources than we do. Taken 20 minutes later, in other words and with another photo; its table is only read
const table = n => { try { return $(n).all().map(x => x.json); } catch (e) { log.push(n + ': ' + e.message); return []; } }, same = n => STAR.find(q => flat(q) === flat(n)), FC = table('Football posts').filter(r => r.durum === 'YAYINDA' && r.metin && r.tweet), taken = [...new Set([...table('Basketball posts').map(r => String(r.players || '')), ...FC.map(r => r.foto_url + ' ' + r.foto)].flatMap(t => t.match(/\br\d{6,}(?:_\d+)?/g) || []))], toldFC = n => FC.filter(r => now - Number(r.atildi_ms) < 8 * 36e5 && flat(String(r.metin).normalize('NFKD')).includes(last(n))).map(r => String(r.metin).normalize('NFKD').slice(0, 300)).slice(0, 3);
const fromFC = FC.filter(r => r.tur === 'haber' && ['kesin', 'resmi', 'anlasma'].includes(r.kesinlik) && r.baslik && /^https?:/.test(r.kaynak) && !/reportedly|per reports/i.test(r.baslik) && now - Number(r.atildi_ms) > 20 * 6e4 && now - Number(r.atildi_ms) < 60 * 6e4 && now - Number(r.ilk_ms) < 4 * 36e5).map(r => ({ src: 'fc', sport: 'football', id: 'football.fc-' + r.kimlik, link: String(r.kaynak), title: String(r.baslik), about: '', text: '', at: Math.max(Number(r.ilk_ms) || 0, now - 58 * 6e4), who: [...new Set(String(r.kisi).split('|').map(same).filter(Boolean))] })).filter(x => x.who.length);
items.push(...fromFC);
const load = async L => { const R = await Promise.allSettled(L.map(feed)); L.forEach((s, i) => { if (R[i].status === 'fulfilled') { items.push(...R[i].value); if (!R[i].value.length) log.push(s + ': empty'); } else log.push(s + ': ' + String((R[i].reason || {}).message).slice(0, 60)); }); };
await load(Math.floor(now / 18e4) % 2 && !first ? FAST : Object.keys(FEEDS));
if (first) { for (const x of items) seen.add(x.id); log.push('first look: ' + items.length + ' old stories put aside'); }
else {
  const fresh = items.filter(x => !seen.has(x.id) && now - x.at > -10 * 6e4 && now - x.at < 120 * 6e4).sort((a, b) => b.at - a.at);
  for (const x of items) if (now - x.at >= 120 * 6e4) seen.add(x.id);
  for (const x of fresh) {
    if ((st.asks || 0) >= 45 || jobs.length >= 2) break;
    seen.add(x.id);
    const K = kindOf(x.title).filter(k => k !== 'cross' || !OF[x.sport]); if (!OF[x.sport] && !K.includes('cross') && WORLD.test(flat(x.about))) K.push('cross');   // inside football and basketball every story names a famous club: that alone is nothing
    if (bad.test(x.title) || (!K.length && !x.who)) continue;
    if (OF[x.sport] && /^(?:how|why|what|where|who|when|can|will|would|should|is|are|does|do|did|ranking|inside|every|\d+)\b|\?|\blive\b|team news|rumou?rs?\b|\brated\b|ratings|ranked|explained|analysis|preview|best xi|notebook|grades|mailbag/i.test(x.title)) continue;   // opinion pieces and live pages are no news
    const who = x.who || starsOf(x.sport).filter(n => named(x.title, last(n)) && (flat(x.title + ' ' + x.about + ' ' + x.text).includes(flat(n)) || ONE.includes(n) || (TOP.includes(n) && !/williams$/i.test(n)))).sort((a, b) => flat(x.title).indexOf(last(a)) - flat(x.title).indexOf(last(b)));
    if (!who.length || (MORE.includes(who[0]) && !K.some(k => ['mark', 'move', 'out', 'win', 'warm', 'look', 'cross'].includes(k)))) continue;
    // told before by anybody? the same person and the same kind of event in an older headline
    if (st.out[last(who[0])]) { seen.delete(x.id); continue; }   // the desk is busy with this person: a second source waits, and comes back only if the first gave no post
    const old = x.src !== 'fc' && items.find(o => o !== x && x.at - o.at > 60 * 6e4 && now - o.at < 40 * 36e5 && named(o.title, last(who[0])) && kindOf(o.title).some(k => k !== 'quote' && k !== 'mark' && K.includes(k)) && flat(o.title).split(/\W+/).filter(w => w.length > 4 && flat(x.title).includes(w) && !NAMES.has(w)).length >= 2);
    if (old) { log.push(x.id + ' was told before: ' + old.id); continue; }
    st.asks = (st.asks || 0) + 1; st.out[last(who[0])] = now; jobs.push({ slot: 'news', article: { id: x.id, src: x.src, sport: x.sport, twin: toldFC(who[0]), taken, link: x.link, title: x.title, about: x.about.slice(0, 600), text: x.text.slice(0, 6000), first: x.at, who, kinds: K } }); log.push('ask: ' + x.id);
  }
}
st.seen = [...SEEN].slice(-3500);   // about 1,150 stories stand in the feeds at any time: the memory must hold far more than one look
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
// The great night of a basketball star and the big football result: from the tables, told by code (yildiz.py checks it all once more with the same rules).
if (now >= (st.star || 0)) {
  st.star = now + 5 * 6e4; const day = DAY.replace(/-/g, ''), U = 'https://site.api.espn.com/apis/site/v2/sports/', n2 = x => flat(x).replace(/[^a-z0-9]+/g, ' ').trim().replace(/ /g, '-');
  try {
    for (const e of (await get(U + 'basketball/nba/scoreboard?dates=' + day)).events || []) {
      const c = e.competitions[0], k = 'nba-' + e.id; if (done.has(k) || !c.status.type.completed) continue; done.add(k);
      if (now - Date.parse(c.date) > 4.5 * 36e5) continue;
      const B = [];
      for (const t of ((await get(U + 'basketball/nba/summary?event=' + e.id)).boxscore || {}).players || []) for (const q of (t.statistics || []).slice(0, 1)) for (const a of q.athletes || []) {
        const n = NBA.find(x => flat(x) === flat(a.athlete.displayName)); if (!n || (a.stats || []).length !== q.names.length) continue;
        const s = ['PTS', 'REB', 'AST', 'STL', 'BLK'].map(x => Number(a.stats[q.names.indexOf(x)]) || 0), [p, r, as, , b] = s, tens = s.filter(x => x >= 10).length, top = FIRST.includes(n);
        if (p >= (top ? 40 : 45) || (tens >= 3 && (p >= (top ? 28 : 35) || n === 'LeBron James')) || (p >= 30 && (r >= 18 || as >= 16)) || b >= 9 || tens >= 4) B.push([p + r + as + (top ? 10 : 0), n]);
      }
      B.sort((a, b) => b[0] - a[0]); if (B.length) st.wait.push({ k: 'sonuc:nba-' + e.id + '-' + n2(B[0][1]), at: now, n: 0, sport: 'nba', job: { try: ['night'], event: String(e.id), who: B[0][1] } });
    }
  } catch (e) { log.push('nba nights: ' + e.message); }
  try {
    for (const e of (await get(U + 'soccer/all/scoreboard?limit=300&dates=' + day)).events || []) {
      const c = e.competitions[0], k = 'fb-' + e.id, slug = (e.season || {}).slug || ''; if (done.has(k) || !c.status.type.completed) continue; done.add(k);
      if (now - Date.parse(c.date) > 3 * 36e5 || !['STATUS_FULL_TIME', 'STATUS_FINAL'].includes(c.status.type.name) || /women|wsl|nwsl|youth|u-?\d\d|friendl|reserve/i.test(slug)) continue;
      const T = c.competitors, G = {}; for (const d of c.details || []) if (d.scoringPlay && !d.shootout && !d.ownGoal) { const n = FOOT.find(x => flat(x) === flat(((d.athletesInvolved || [])[0] || {}).displayName)); if (n) G[n] = (G[n] || 0) + 1; }
      const big = T.map(x => GIANT.includes(x.team.displayName)), two = Object.values(G).some(v => v >= 2), five = T.some((x, i) => big[i] && x.winner && Number(x.score) >= 5);
      if (two || (big[0] && big[1]) || five) st.wait.push({ k: 'sonuc:' + k, at: now, n: 0, sport: 'football', job: { try: ['score'], event: String(e.id), day } });
    }
  } catch (e) { log.push('football results: ' + e.message); }
}
st.done = [...done].slice(-400);
// A result first looks for a photo of that very day, again after 12 and 30 minutes; then any good photo of the winner will do.
const shown = new Set(rows.map(r => r.k));
st.wait = (st.wait || []).filter(w => !shown.has(w.k) && now - w.at < 100 * 6e4 && w.n < (w.sport ? 5 : 4));
let star = 0;   // two great games that end together: one now, the other a little later
for (const w of st.wait) if (now - w.at >= (w.sport ? [0, 15, 38, 60, 85] : [0, 12, 30, 48])[w.n] * 6e4 && jobs.length < 3 && !(w.sport && star++)) { w.n++; jobs.push({ slot: 'result', sport: w.sport || '', big: w.final || w.job.try[0] === 'race', job: { ...w.job, near: w.n < 3 } }); }
// Only news: no planned posts and no reposts any more (the owner, 30 Dec 2026).
const dry = $('Test start').isExecuted;   // started by hand = nothing is posted
return [{ json: { run, log, jobs: jobs.map(j => ({ ...j, dry })), stop: false, k: 'state', players: '[]', at: now, story: JSON.stringify(st) } }];
