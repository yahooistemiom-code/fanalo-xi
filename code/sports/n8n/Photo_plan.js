// ESPN had no fitting photo for a proven story: one Google search, the way of the Hoops and football desks. The key lives in n8n alone.
const j = $('Job').first().json.job, n = j.news, sp = String(n.id).split('.')[0], him = n.players[0].replace(/"/g, ''), now = DateTime.now(), y = now.month >= 8 ? now.year : now.year - 1;
// this season only, really big files
const from = { football: '8/1/' + y, nba: '10/1/' + (now.month >= 10 ? now.year : now.year - 1) }[sp] || '1/1/' + now.minus({ months: 9 }).year;
return [{ json: { q: '"' + him + '" ' + ({ nba: 'NBA', football: 'match', tennis: 'tennis', golf: 'golf' }[sp] || ''), tbs: 'cdr:1,cd_min:' + from + ',isz:lt,islt:4mp' } }];
