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
if (st.day !== DAY) st = { run, day: DAY, seen: st.seen || null, done: [], big: '', star: false, slot: [], news: 0, fresh: 0, next: 0 };
const H = { 'User-Agent': 'FanaloMatchDesk/1.0' }, get = url => this.helpers.httpRequest({ url, json: true, timeout: 15000, headers: H }), jobs = [], log = [];
// 1. News. Seen once = never again.
try {
  const A = (await get('https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news?limit=30')).articles || [], seen = new Set(st.seen || []);
  const event = /\b(trad(e|es|ed|ing)|acquir\w+|deal|injur\w*|out (for|indefinitely|at least|vs|against|with)|ruled out|will miss|to miss|misses|torn?|tears?|tore|ruptur\w+|fractur\w+|broken|surgery|sprain\w*|strain\w*|sidelined|suspen\w+|ban(ned)?|eject\w*|waiv\w+|sign(s|ed|ing)?|agree\w*|extension|buyout|retir\w+|return(s|ing)?|record|history)\b/i;
  const soft = /\b(could|might|may|rumou?rs?|interest(ed)?|talks|consider\w*|exploring|eyeing|target\w*|mock|rank\w*|grades?|predict\w*|fantasy|betting|odds|picks|preview|how to watch|schedule|podcast|why|what|how|best|top \d+|takeaways|debate|jersey|shoes?|sneakers?|says?|WNBA|college|lawsuit|police|arrest\w*|charged|dies|dead|death)\b/i;
  for (const a of A) {
    const id = String(a.id || ''); if (!id || seen.has(id)) continue;
    if (!['HeadlineNews', 'Story'].includes(a.type)) { seen.add(id); continue; }
    if (now - Date.parse(a.published) > 60 * 6e4 || !event.test(a.headline) || soft.test(a.headline)) { seen.add(id); continue; }
    const h = ((await get('https://content.core.api.espn.com/v1/sports/news/' + id)).headlines || [])[0]; seen.add(id);
    if (!h || !h.originallyPosted) continue;
    const age = (now - Date.parse(h.originallyPosted)) / 6e4;
    log.push(id + ' ' + Math.round(age) + ' min');
    if (age > 45 || age < -5) continue;
    const text = String(h.story || '').replace(/<[^>]+>/g, ' ').replace(/&#?\w+;/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 3500), players = (a.categories || []).filter(c => c.type === 'athlete').map(c => c.description).filter(Boolean).slice(0, 10);
    if (text.length < 120 || !players.length || st.news >= 8) continue;
    st.news++; jobs.push({ slot: 'news', article: { id, title: h.headline || a.headline, about: h.description || '', text, players, first: Date.parse(h.originallyPosted) } });
  }
  st.seen = [...seen].slice(-250);
} catch (e) { log.push('news: ' + e.message); }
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
for (const [id, a, b, again] of [['noon', 13.1, 14.3, 0], ['noon2', 14.3, 15.5, 1], ['eve', 19.2, 20.4, 0], ['eve2', 20.4, 21.8, 1]]) if (t >= a && t < b && !had.includes(id)) { had.push(id); if (again && !had.includes(id.slice(0, -1))) had.push(id.slice(0, -1)); jobs.push(again ? { slot: 'plan', again: true } : { slot: 'plan' }); }
st.slot = had;
const dry = $('Test start').isExecuted;   // started by hand = nothing is posted
return [{ json: { run, log, jobs: jobs.map(j => ({ ...j, dry })), stop: false, k: 'state', players: '[]', at: now, story: JSON.stringify(st) } }];
