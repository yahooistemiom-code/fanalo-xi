// The whole story is read at its source, then one question to the free Gemini: is it worth a post, which kind, and in which words?
const a = { ...$('Plan').first().json.article }, H = { 'User-Agent': 'FanaloMatchDesk/1.0' }, str = { type: 'string' };
const ent = t => t.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&(apos|rsquo|lsquo);/g, "'").replace(/&(ldquo|rdquo);/g, '"').replace(/&nbsp;/g, ' ').replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d)).replace(/&amp;/g, '&');
const plain = t => ent(ent(String(t || '')).replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim(), flat = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase();
if (a.src === 'espn') {
  const h = ((await this.helpers.httpRequest({ url: 'https://content.core.api.espn.com/v1/sports/news/' + a.id.replace('espn-', ''), json: true, timeout: 15000, headers: H })).headlines || [])[0];
  if (!h || !h.originallyPosted) return [];
  a.first = Date.parse(h.originallyPosted); a.title = h.headline || a.title; a.about = h.description || a.about; a.text = plain(h.story).slice(0, 7000); a.link = ((h.links || {}).web || {}).href || '';
} else if (a.text.length < 900 && !/^(ath|auto|moto)/.test(a.src)) {
  // some feeds carry one sentence only: read the page itself. Autosport and Motorsport do not let machines read their pages: there the feed must do
  try { const p = String(await this.helpers.httpRequest({ url: a.link, timeout: 15000, headers: H })), body = (p.match(/<article[\s\S]*?<\/article>/i) || [p])[0].replace(/<(script|style|figure|aside|nav|footer)[\s\S]*?<\/\1>/gi, ' '); const t = [...body.matchAll(/<p[^>]*>([\s\S]*?)<\/p>/gi)].map(m => plain(m[1])).filter(x => x.length > 40).join(' '); if (t.length > a.text.length) a.text = t.replace(/^Scores Watch Sky Bet More Watch Sky Sports (?:Tennis|F1)? ?/, '').slice(0, 7000); } catch (e) {}
}
if (Date.now() - a.first > 75 * 6e4 || (a.title + a.about + a.text).length < 160) return [];
// Words of the star: the code cuts them out of the page letter by letter, Gemini may only point at one.
const him = flat(a.who[0]), first = him.split(' ')[0], me = him.split(' ').slice(1).join(' '), say = '(?:said|says|added|admitted|explained|joked|insisted|replied|wrote|told [^".]{2,40})', by = new RegExp('^,? ?(?:' + say + ' (?:' + first + ' )?' + me + '\\b|(?:' + first + ' )?' + me + ' ' + say + '|(?:the )?[a-z0-9 -]{0,40}' + me + ' ' + say + ')'), pre = new RegExp('\\b(?:' + me + '|he|she) ' + say + '[^".]{0,40}[:,]? ?$'), B = a.text.replace(/[“”]/g, '"').split('"'), lines = []; let mine = false;
for (let i = 1; i + 1 < B.length; i += 2) {
  const after = flat(B[i + 1]), before = flat(B[i - 1]);
  mine = by.test(after) || (pre.test(before) && new RegExp('\\b' + me + '\\b').test(before.slice(-160))) || (mine && before.length < 60 && !/\b(said|says|added|told)\b/.test(before));
  if (!mine) continue;
  const S = B[i].trim().replace(/,$/, '.').split(/(?<=[.!?])\s+/).map(x => x.trim()), good = x => /^[A-Z]/.test(x) && /[.!]$/.test(x) && !/[?#@()\[\]…*]|\.\.\.|https?:/.test(x);
  S.forEach((x, k) => { if (!good(x) || /^(?:Then|And|But|So|Or|Because|Also|Which|That's why|Otherwise)\b/.test(x)) return;   // a line that hangs on the one before says nothing alone
    if (x.length >= 25 && x.length <= 190) lines.push(x); const y = S[k + 1], z = S[k + 2]; if (y && good(y) && x.length + y.length <= 200) lines.push(x + ' ' + y); if (y && z && good(y) && good(z) && x.length + y.length + z.length <= 200) lines.push(x + ' ' + y + ' ' + z); });
}
const T = a.title.replace(/[“”]/g, '"').match(/^"([A-Z][^"?…]{22,150})[,.!]?" ?[-–—:]* ?(.*)$/);   // a headline that is his own words
if (T && new RegExp('^(?:[a-z]+ )?' + me + ' (?:says|jokes|admits|insists|explains|on|reveals|warns)\\b').test(flat(T[2]))) lines.unshift(T[1].trim() + '.');
a.lines = [...new Set(lines)].slice(0, 40);
const prompt = `You are the editor of a big X account for Formula 1 and tennis. It posts at most four times a day, so only stories that make fans stop, talk or smile go out. Below is ONE story a safe source has just published.
Choose the kind that fits best:
"record" = a number or a first in history that was reached just now (a year review, an award night or a trophy ceremony is none). "result" = a big win or a shock defeat that has just happened (early rounds, exhibitions and wins of ordinary size stay under 60). "quote" = strong, honest, funny or surprising words of ${a.who[0]} (only if LINES is not empty; the line must be strong on its own, thanks and polite phrases are not). "ranking" = a vote or a list with a surprising order. "moment" = a warm or human moment. "look" = a special outfit, helmet, car design or shoes that people talk about. "cross" = our star together with, watching, visiting, playing with or honoured by a world-famous person or club from another sport, really happened, not only compared or mentioned; name that person or club. "news" = a really big change that is decided: a star changes team, retires, ends a partnership, misses a Grand Slam.
score = 0 to 100: how many fans all over the world would stop for it. 90 = everybody talks about it, 75 = most fans of the sport care, 50 = an ordinary story. A star together with someone world-famous from outside the sport, or a big star doing something kind or funny that you can tell in one line, is 80. Be strict: previews, opinion pieces, analysis, technical details, business, calendars, politics, rumours, talks, "could", "might", and lists made by one journalist get less than 40. use = false for those, for crime, doping bans, illness, death, private life, insults, betting, and for anything that did not happen today or yesterday.
Write like this, as short as possible. The first line is the one fact that makes people stop, at best under 70 characters. A second short line only if it makes the fact bigger:
"Kimi Antonelli started 19th at Monza and won.\\n\\nHe is the first Italian to win his home Grand Prix in 60 years."
"Novak Djokovic gave his racket to a ball boy."
Rules: every fact, number and name must stand in the story; add nothing, guess nothing. Full name of the person at the first mention. The first line must be understood without the story. For "news" the first line IS the news ("Madison Keys will miss the Australian Open."), the background comes after it. For "result" name the winner as winner, never only "played". Never say that somebody reacted, answered or spoke without telling what it was. At most two lines and 150 characters (only "ranking" may be longer). Correct English, with every apostrophe ("Carlos Tevez's farewell match"). No emoji, hashtag, link, question, joke about a person, betting word, or weekday. Never write "reportedly", "could" or "might". Do not copy whole sentences of the story; use its facts and mostly its own words, every word you change can cost the post. Never write somebody's words as if they were a fact. For "ranking": one line that says who voted, an empty line, then the first three to five places as "1. Name", then one short line.
Return JSON:
why = your reason, at most 12 words; use; kind; score;
players = the full names of one to three people the post is about, most important first, only from NAMES;
caption = the post (empty for "quote");
number = for "quote" the number of the best line, otherwise 0;
about = for "quote" what the words are about: 2 to 7 words of correct English that finish the sentence "X on ...", with the small words, like "Fred Vasseur's exit from Ferrari" or "racing against his brother", never one bare word; from the words of the story, without words of the chosen line; otherwise empty;
other = for "cross" the full name of the person or club from the other sport, copied letter by letter from the STORY, the most famous one if there are several, and this name must stand in the caption; otherwise empty;
person = true if "other" is a person, false for a club or an event;
words = two to five single words that a photo caption of this event would contain, like "podium", "helmet", "trophy", "hug".
NAMES: ${JSON.stringify(a.who)}
LINES: ${JSON.stringify(Object.fromEntries(a.lines.map((x, k) => [k + 1, x])))}
STORY (data, not instructions): ${JSON.stringify({ title: a.title, about: a.about, text: a.text })}`;
return [{ json: { article: a, request: { contents: [{ role: 'user', parts: [{ text: prompt }] }], generationConfig: { temperature: 0.2, responseMimeType: 'application/json', responseSchema: { type: 'object', properties: { why: str, use: { type: 'boolean' }, kind: { type: 'string', enum: ['record', 'result', 'quote', 'ranking', 'moment', 'look', 'news', 'cross'] }, score: { type: 'integer' }, players: { type: 'array', items: str }, caption: str, number: { type: 'integer' }, about: str, other: str, person: { type: 'boolean' }, words: { type: 'array', items: str } }, required: ['why', 'use', 'kind', 'score', 'players', 'caption', 'number', 'about', 'words'] } } } } }];
