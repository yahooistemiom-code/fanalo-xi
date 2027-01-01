// The watch: one look every 2 minutes, all day. It decides WHEN something may be posted; Hoops Desk makes and checks the card.
// Nothing old can leave from here: news counts from the minute ESPN FIRST put it out, a game card only from a game that has just ended.
const now = Date.now(), ny = DateTime.now().setZone('America/New_York'), DAY = ny.minus({ hours: 6 }).toISODate(), run = String($execution.id);
const row = $input.all().map(x => x.json).find(r => r.k === 'state');
const quiet = (why, stop) => [{ json: { why, run, jobs: [], stop, k: 'hold', players: '[]', at: now, story: why } }];
// Without its memory the watch does nothing: better silent than twice.
if (!row) return quiet('no memory', false);
let st = {}; try { st = JSON.parse(row.story || '{}'); } catch (e) {}
// Only one watch at a time. A new one takes over when the old one fell asleep, and every morning at six.
if (st.run && st.run !== run && now - Number(row.at) < 14 * 6e4 && !($runIndex === 0 && ny.hour === 6)) return quiet('another watch is awake', true);
st.run = run;
if (st.day !== DAY) st = { run, day: DAY, seen: st.seen || null, done: [], big: '', star: false, slot: [], news: 0, fresh: 0, next: 0, asked: 0 };
const H = { 'User-Agent': 'FanaloMatchDesk/1.0' }, get = url => this.helpers.httpRequest({ url, json: true, timeout: 15000, headers: H }), jobs = [], log = [];
// 1. News. Seen once = never again. One safe source is enough (the owner's word, 27 Dec 2026); the safe ones are ESPN and the five feeds below, nothing else.
const FEEDS = { realgm: 'https://basketball.realgm.com/rss/wiretap/0/0.xml', athletic: 'https://www.nytimes.com/athletic/rss/nba/', yahoo: 'https://sports.yahoo.com/nba/rss/', cbs: 'https://www.cbssports.com/rss/headlines/nba/', rumors: 'https://www.hoopsrumors.com/feed' }, EURO = { eurohoops: 'https://www.eurohoops.net/en/feed/', sportando: 'https://sportando.basketball/en/feed/' };
const event = /\b(trad(e|es|ed|ing)|acquir\w+|deal|injur\w*|out (for|indefinitely|at least|vs|against|with)|ruled out|will miss|to miss|misses|torn?|tears?|tore|ruptur\w+|fractur\w+|broken|surgery|sprain\w*|strain\w*|sidelined|MRI|hyperexten\w*|concussion|achilles|ACL|meniscus|carted off|helped off|suspen\w+|ban(ned)?|eject\w*|waiv\w+|sign(s|ed|ing)?|agree\w*|extension|buyout|retir\w+|return(s|ing)?|record|history)\b/i;
const soft = /\b(guide|proposals?|reflects?|could|might|may|rumou?rs?|interest(ed)?|talks|consider\w*|exploring|eyeing|target\w*|mock|rank\w*|grad(es?|ing)|predict\w*|fantasy|betting|odds|picks|preview|how to watch|schedule|podcast|why|what|how|best|top \d+|takeaways|debate|jersey|shoes?|sneakers?|says?|WNBA|college|lawsuit|police|arrest\w*|charged|dies|dead|death)\b/i;
const softer = /\b(notes|observations|latest|hopes?|wants?|doubtful|questionable|probable|expected|likely|per report|month-by-month|poll|voting|winners|recap|score|salary|details|past|win over|loss to|in (?:a )?(?:win|loss|victory)|leads? \w+ (?:past|to)|\w+n't)\b|\?|:.*:|(?:^|\s)['"‘“]/i;
const kinds = t => Object.entries({ hurt: /injur|\bout\b|miss|\btor|tear|ruptur|fractur|broken|surgery|sprain|strain|sidelined|concussion|achilles|\bacl\b|meniscus|carted|helped off/i, scan: /(undergo|have|having|get|getting|for|awaits?|await).{0,20}\bMRI\b|hyperexten/i, result: /\bMRI (results?|shows?|reveals?|confirms?|finds?|comes?|clean|negative)|(clean|negative) MRI|no structural/i, move: /trad(e|ing)|acquir|\bdeal\b|sign|agree|extension|buyout|waiv/i, ban: /suspen|\bban|eject/i, back: /return/i, mark: /record|history/i, end: /retir/i }).filter(([, r]) => r.test(t)).map(([k]) => k);
const flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase(), last = p => flat(p).replace(/[.,]/g, '').split(' ').filter(x => !/^(jr|sr|ii|iii|iv)$/.test(x)).pop(), named = (t, l) => new RegExp('\\b' + l + '\\b').test(flat(t));
const ent = t => t.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&(apos|rsquo|lsquo);/g, "'").replace(/&nbsp;/g, ' ').replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d)).replace(/&amp;/g, '&');
const plain = t => ent(ent(String(t || '').replace(/<!\[CDATA\[|\]\]>/g, '')).replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const feed = async src => String(await this.helpers.httpRequest({ url: FEEDS[src] || EURO[src], timeout: 10000, headers: H })).split(/<item[\s>]/).slice(1).map(x => { const tag = n => (x.match(new RegExp('<' + n + '[^>]*>([\\s\\S]*?)</' + n + '>')) || [])[1] || ''; const link = tag('link').trim(), a = plain(tag('description')), b = plain(tag('content:encoded')); return { src, link, id: src + '-' + ((link.match(/\d{5,}/) || [])[0] || link.replace(/\/$/, '').split('/').pop().slice(0, 70)), title: plain(tag('title')), about: a, text: b.length > a.length ? b : a, ...(EURO[src] ? { cats: plain((x.match(/<category[^>]*>[\s\S]*?<\/category>/g) || []).join(' ')), pic: (x.match(/https:\/\/images\.eurohoops\.net\/[^"'\s<>]+\.(?:jpe?g|png)/) || [])[0] || '' } : {}), at: Date.parse(tag('pubDate')) }; })
  // Yahoo's feed is mostly other sites; only its own newsroom counts
  .filter(x => x.at && x.link && (src !== 'yahoo' || /\/article\//.test(x.link)));
st.out = Object.fromEntries(Object.entries(st.out || {}).filter(([, t]) => now - t < 8 * 6e4));   // whom the desk is busy with: a second source waits, and comes back only if the first gave no post
const seen = new Set(st.seen || []), items = [], MAX = 12;
const send = (article, who) => { st.news++; for (const l of who) st.out[l] = now; jobs.push({ slot: 'news', article }); };
try {
  const A = (await get('https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news?limit=30')).articles || [];
  for (const a of A) {
    const id = String(a.id || ''); if (!id) continue;
    items.push({ src: 'espn', id, title: String(a.headline || ''), at: Date.parse(a.published) });
    if (seen.has(id)) continue;
    if (!['HeadlineNews', 'Story'].includes(a.type)) { seen.add(id); continue; }
    if (now - Date.parse(a.published) > 60 * 6e4 || !event.test(a.headline) || soft.test(a.headline)) { seen.add(id); continue; }
    const players = (a.categories || []).filter(c => c.type === 'athlete').map(c => c.description).filter(Boolean).slice(0, 10), who = players.map(last).filter(l => named(a.headline, l));
    if (who.some(l => st.out[l])) continue;
    const h = ((await get('https://content.core.api.espn.com/v1/sports/news/' + id)).headlines || [])[0]; seen.add(id);
    if (!h || !h.originallyPosted) continue;
    const age = (now - Date.parse(h.originallyPosted)) / 6e4;
    log.push(id + ' ' + Math.round(age) + ' min');
    if (age > 45 || age < -5) continue;
    const text = String(h.story || '').replace(/<[^>]+>/g, ' ').replace(/&#?\w+;/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 3500);
    if (text.length < 120 || !players.length || st.news >= MAX) continue;
    send({ id, title: h.headline || a.headline, about: h.description || '', text, players, first: Date.parse(h.originallyPosted) }, who);
  }
} catch (e) { log.push('news: ' + e.message); }
const W = 'sunday monday tuesday wednesday thursday friday saturday'.split(' '), d0 = new Date(DAY + 'T12:00:00Z').getUTCDay(), before = new RegExp('\\b(yesterday|last night|on (?:early |late )?(?:' + [1, 2, 3].map(k => W[(d0 + 7 - k) % 7]).join('|') + '))\\b');
// The other safe sources. They often retell what somebody else had first, so here the EVENT must be new, not only the page.
try {
  const got = {}, load = async L => { const w = L.filter(s => !got[s]), R = await Promise.allSettled(w.map(feed)); w.forEach((s, i) => { got[s] = true; if (R[i].status === 'fulfilled') { items.push(...R[i].value); if (!R[i].value.length && s !== 'yahoo') log.push(s + ': empty'); } else log.push(s + ': ' + String((R[i].reason || {}).message).slice(0, 60)); }); };
  // the two quick ones at every look, the big slow ones at every second look
  await load(Math.floor(now / 12e4) % 2 ? Object.keys(FEEDS) : ['realgm', 'athletic']);
  const good = t => event.test(t) && !soft.test(t);
  const C = items.filter(x => x.src !== 'espn' && !seen.has(x.id) && now - x.at < 45 * 6e4 && now - x.at > -5 * 6e4 && good(x.title) && !softer.test(x.title));
  if (C.length && st.news < MAX) {
    await load(Object.keys(FEEDS));
    const T = await get('https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/statistics/byathlete?isqualified=false&limit=700&sort=offensive.avgPoints%3Adesc'), at = T.categories.find(c => c.name === 'offensive').names.indexOf('avgPoints');
    const BIG = 'Stephen Curry|LeBron James|Kevin Durant|Kawhi Leonard|Damian Lillard|Jimmy Butler III|Ja Morant|Jaylen Brown|Kyrie Irving|Anthony Davis|Joel Embiid|Paul George|James Harden|Russell Westbrook|Klay Thompson|Draymond Green|Zion Williamson|Trae Young|Tyrese Haliburton|Jayson Tatum|Giannis Antetokounmpo|Luka Doncic|Nikola Jokic|Victor Wembanyama|Shai Gilgeous-Alexander|Devin Booker|Donovan Mitchell|Anthony Edwards|Jalen Brunson|Cooper Flagg'.split('|');
    const men = new Map(BIG.map(n => [n, 99])); for (const a of T.athletes || []) if (!men.has(a.athlete.displayName)) men.set(a.athlete.displayName, Number(((a.categories.find(c => c.name === 'offensive') || {}).values || [])[at]) || 0);
    const bare = n => flat(n).replace(/ (jr\.?|sr\.?|ii|iii|iv)$/, '');
    for (const x of C) {
      if (st.news >= MAX) break;
      const all = flat(x.title + ' ' + x.text), players = [...men.keys()].filter(n => all.includes(bare(n))), where = n => flat(x.title).search(new RegExp('\\b' + last(n) + '\\b'));
      const him = players.filter(n => where(n) >= 0 && men.get(n) >= (/\btrad/i.test(x.title) ? 9 : 17)).sort((a, b) => where(a) - where(b))[0];
      if (!him) { seen.add(x.id); continue; }
      const l = last(him); if (st.out[l]) continue;
      seen.add(x.id);
      const K = kinds(x.title), hurt = K.some(k => ['hurt', 'scan', 'result'].includes(k)), S = x.text.split(/(?<=[.!?])\s+/);
      // an injury report always tells on which day he got hurt: there only the first sentence counts, without its side clauses
      const head = flat(x.title + '. ' + (hurt ? S[0].replace(/, (?:who|which|after|suffered|sustained)\b[^,]*,/g, '') : S.slice(0, 3).join(' '))); if (before.test(head)) { log.push(x.id + ' tells of an earlier day'); continue; }
      // the same man and the same kind of event in any headline of the last 30 hours: not breaking any more
      let old = null; const how = /week|month|season|indefinite|surgery|\btorn?\b|\btears?\b|ruptur|fractur|broken|achilles|\bacl\b/i, long = hurt && how.test(x.title);   // how long he is out is news, also when the injury itself is known
      for (const o of items) { if (o === x || (long && !how.test(o.title)) || !named(o.title, l) || !good(o.title) || !kinds(o.title).some(k => K.includes(k)) || now - o.at > 30 * 36e5) continue; let t = o.at; if (o.src === 'espn' && now - t < 45 * 6e4) { const h = ((await get('https://content.core.api.espn.com/v1/sports/news/' + o.id)).headlines || [])[0]; if (h && h.originallyPosted) t = Date.parse(h.originallyPosted); } if (now - t > 45 * 6e4) { old = o; break; } }
      if (old) { log.push(x.id + ' was already told: ' + old.id); continue; }
      if ((x.title + x.text).length < 120) continue;
      log.push(x.id + ' ' + Math.round((now - x.at) / 6e4) + ' min');
      send({ id: x.id, src: x.src, link: x.link, title: x.title, about: x.about.length > 320 ? x.about.split(/(?<=[.!?])\s+/)[0].slice(0, 320) : x.about, text: x.text.slice(0, 3500), players: [him, ...players.filter(n => n !== him)].slice(0, 25), first: x.at }, [l]);
    }
  }
} catch (e) { log.push('more news: ' + e.message); }
// EuroLeague (Derin, 1 Jan 2027): one post a day at most, only a star of the league and only what is done. ESPN has no EuroLeague, so two basketball sites that report it first-hand.
if (Math.floor(now / 12e4) % 2 && !st.eu && st.news < MAX) try {
  const E = (await Promise.allSettled(Object.keys(EURO).map(feed))).flatMap((r, i) => { if (r.status === 'rejected') log.push(Object.keys(EURO)[i] + ': ' + String((r.reason || {}).message).slice(0, 60)); return r.status === 'fulfilled' ? r.value : []; }).filter(x => /euroleague/i.test(x.cats));
  const done = /\b(officially|joins?|inks?|completes?|part(s|ed)? ways|leaves|announces?)\b/i, maybe = /\b(reported(ly)?|reports?|set to|close to|near(s|ing)?|monitor\w*|linked|offers?|pursu\w*|coach\w*|appoint\w*|roundup|power ranking|EuroCup|fined?)\b/i, small = /\b(round \d+|week|month|MVP)\b/i, ok = t => (event.test(t) || done.test(t)) && !soft.test(t.replace(/picks up/i, '')) && !softer.test(t) && !maybe.test(t) && (!small.test(t) || /\b(history|record|weeks|months)\b/i.test(t));
  const C = E.filter(x => !seen.has(x.id) && now - x.at < 45 * 6e4 && now - x.at > -5 * 6e4 && ok(x.title) && !/\breportedly\b/i.test(x.text.slice(0, 500)));
  if (C.length) {
    const FAME = /^(sasha vezenkov|vasilije micic|kendrick nunn|walter tavares|evan fournier|mario hezonja|nigel hayes davis|shane larkin|mathias lessort|tj shorts|nadir hifi|patty mills|jonas valanciunas|dario saric|kevin punter|wade baldwin|talen horton tucker|facundo campazzo|theo maledon|carsen edwards)$/, bare = n => flat(n).replace(/ (jr\.?|sr\.?|ii|iii|iv)$/, '').replace(/-/g, ' ').replace(/[^a-z ]/g, '');
    const M = ((await get('https://api-live.euroleague.net/v3/competitions/E/statistics/players/traditional?SeasonMode=Single&SeasonCode=E2026&statisticMode=PerGame&limit=400')).players || []).map(p => { const [a, b] = p.player.name.split(', '); return { club: p.player.team.name.replace(/ (AKTOR|Piraeus|Athens|Istanbul|Belgrade|Villeurbanne|Kaunas|Vitoria-Gasteiz)\b/g, '').replace(/\b(FC|LDLC|IBI|Rapyd|Kosner|Fuzul|Tarfin|Meridianbet|Mozzart Bet|Armani) ?/g, '').trim(), n: bare((b || '') + ' ' + a.replace(/ (JR|SR|II|III|IV)\.?$/, '')), pir: p.pir }; });
    for (const x of C) {
      const T = x.title.replace(/-/g, ' '), body = (x.title + ' ' + x.text).replace(/-/g, ' '), me = M.filter(m => (m.pir >= 14 || FAME.test(m.n)) && new RegExp('\\b' + m.n.split(' ').slice(1).join(' ') + '\\b').test(flat(T)) && flat(body).includes(m.n)).sort((a, b) => b.pir - a.pir)[0];
      seen.add(x.id); if (!me || st.out[last(me.n)]) continue;
      const S = x.text.split(/(?<=[.!?])\s+/); if (before.test(flat(x.title + '. ' + S.slice(0, 3).join(' ')))) { log.push(x.id + ' tells of an earlier day'); continue; }
      const k = kinds(x.title), old = E.find(o => o !== x && now - o.at > 45 * 6e4 && now - o.at < 30 * 36e5 && new RegExp('\\b' + last(me.n) + '\\b').test(flat(o.title)) && ok(o.title) && kinds(o.title).some(q => k.includes(q))); if (old) { log.push(x.id + ' was already told: ' + old.id); continue; }
      // his name as the page writes it, with its hyphens and capitals
      const page = (x.title + ' ' + x.text).normalize('NFD').match(new RegExp(me.n.split(' ').map(w => [...w].map(c => c + '\\p{M}*').join('')).join('[ -]'), 'iu'));
      if (!page) continue;
      st.eu = x.id; log.push(x.id + ' ' + Math.round((now - x.at) / 6e4) + ' min');
      send({ eu: true, club: me.club, id: x.id, src: x.src, link: x.link, pic: x.pic, title: x.title, about: x.about.split(/(?<=[.!?])\s+/)[0].slice(0, 320), text: x.text.slice(0, 3500), players: [page[0].normalize('NFC')], first: x.at }, [last(me.n)]); break;
    }
  }
} catch (e) { log.push('euro: ' + e.message); }
// Words of a star, told today. One post a day at most, never at night; the desk takes them only letter by letter from the page.
const WORDS = false;   // Derin, 28 Dec 2026: only the labels and emojis for now; true = quotes on
if (WORDS && !jobs.length && (st.asked || 0) < 5 && ny.hour >= 8) try {
  const no = /\b(polic\w*|arrest\w*|charged|court|dies|dead|death|lawsuit|gambl\w*|bet\w*|odds|WNBA|college|funeral|cancer|trump|politic\w*|shot down|notes)\b/i, STAR = 'Stephen Curry|LeBron James|Kevin Durant|Kawhi Leonard|Damian Lillard|Ja Morant|Jaylen Brown|Kyrie Irving|Anthony Davis|Joel Embiid|James Harden|Russell Westbrook|Klay Thompson|Draymond Green|Trae Young|Tyrese Haliburton|Jayson Tatum|Giannis Antetokounmpo|Luka Doncic|Nikola Jokic|Victor Wembanyama|Shai Gilgeous-Alexander|Devin Booker|Donovan Mitchell|Anthony Edwards|Jalen Brunson|Cooper Flagg|Karl-Anthony Towns|Cade Cunningham|Tyrese Maxey|Austin Reaves'.split('|');
  for (const x of items) {
    if (!['realgm', 'yahoo'].includes(x.src) || seen.has('q' + x.id) || now - x.at > 45 * 6e4 || now - x.at < -5 * 6e4 || no.test(x.title)) continue;
    const all = flat(x.title + ' ' + x.text), him = STAR.filter(n => named(x.title, last(n)) && all.includes(flat(n))).find(n => new RegExp('["”“],? ?(?:said|says|added|admitted|explained|told \\w+) (?:' + flat(n).split(' ')[0] + ' )?' + last(n) + '\\b|["”“],? ?(?:' + flat(n).split(' ')[0] + ' )?' + last(n) + ' (?:said|says|added|admitted|explained|told)\\b').test(all));
    seen.add('q' + x.id); if (!him || st.out[last(him)] || before.test(flat(x.text.split(/(?<=[.!?])\s+/).slice(0, 2).join(' ')))) continue;
    st.asked = (st.asked || 0) + 1; st.out[last(him)] = now; log.push('words: ' + x.id);
    jobs.push({ slot: 'news', article: { kind: 'quote', id: x.id, src: x.src, link: x.link, title: x.title, about: '', text: x.text.slice(0, 3500), players: [him, ...STAR.filter(n => n !== him && all.includes(flat(n)))], first: x.at } }); break;
  }
} catch (e) { log.push('words: ' + e.message); }
st.seen = [...seen].slice(-250);
// 2. Games: the big one at its final whistle, a 40-point night at once, otherwise the best man when the last game is over.
if (now >= (st.next || 0)) try {
  const E = (await get('https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=' + DAY.replace(/-/g, ''))).events || [];
  const pct = t => { const [w, l] = (((t.records || [])[0] || {}).summary || '0-0').split('-').map(Number); return w / Math.max(1, w + l); };
  const worth = e => { const p = e.competitions[0].competitors.map(pct); const fans = { LAL: .35, GS: .35, NY: .2, BOS: .2, SA: .2, DAL: .2, PHI: .2, OKC: .1, DEN: .1, HOU: .1 }; return p[0] + p[1] + Math.min(...p) + e.competitions[0].competitors.reduce((s, t) => s + (fans[(t.team || {}).abbreviation] || 0), 0); };
  const top = e => Math.max(0, ...e.competitions[0].competitors.flatMap(t => (t.leaders || []).filter(l => l.name === 'points').map(l => Number(((l.leaders || [])[0] || {}).value) || 0)));
  if (!st.big && E.length) st.big = [...E].sort((a, b) => worth(b) - worth(a))[0].id;
  for (const e of E) {
    const t = e.status.type; if (st.done.includes(e.id) || t.state !== 'post') continue;
    st.done.push(e.id);
    // called off, or over long before this watch could see it
    if (!t.completed || now - Date.parse(e.date) > 4 * 36e5) continue;
    st.fresh++;
    // a 40-point night goes out at once, one a night
    if (top(e) >= 40 && !st.star) { st.star = true; jobs.push({ slot: 'game', try: ['mile', 'night'], game: e.id, day: DAY }); }
  }
  const left = E.filter(e => !st.done.includes(e.id));
  // no such night: only a round career number can still be news
  if (E.length && !left.length && !st.star && st.fresh > 1) { st.star = true; jobs.push({ slot: 'game', try: ['mile'], game: '', day: DAY }); }
  st.next = left.length ? Math.max(now, Math.min(...left.map(e => Date.parse(e.date))) + 110 * 6e4) : now + 36e5;
  if (!E.length) st.next = now + 2 * 36e5;
} catch (e) { log.push('games: ' + e.message); }
// 3. Two planned posts, at the hours that did best in 1,100 posts of 26 accounts (New York time): 1-3 pm and 7-11 pm; 11 am-1 pm was the worst. `slot` = the tries already given today; the second try is only used when the first gave no post.
const t = ny.hour + ny.minute / 60, had = Array.isArray(st.slot) ? st.slot : [];
for (const [id, a, b, again] of [['noon', 13.1, 14.3, 0], ['noon2', 14.3, 15.5, 1], ['eve', 19.2, 20.4, 0], ['eve2', 20.4, 23, 1]]) if (t >= a && t < b && !had.includes(id)) { had.push(id); if (again && !had.includes(id.slice(0, -1))) had.push(id.slice(0, -1)); jobs.push(again ? { slot: 'plan', again: true } : { slot: 'plan' }); }
st.slot = had;
const dry = $('Test start').isExecuted;   // started by hand = nothing is posted
return [{ json: { run, log, jobs: jobs.map(j => ({ ...j, dry })), stop: false, k: 'state', players: '[]', at: now, story: JSON.stringify(st) } }];
