const r = $json.body || {}, n = $('Job').first().json.news;
if (!r.ok || !r.jpg) return [{ json: { ok: false, why: String(r.why || 'the picture did not come back in time').slice(0, 900), what: n.caption } }];
return [{ json: { ok: true, text: n.caption, k: 'haber:' + n.id, players: JSON.stringify([...n.who, ...(r.photos || [])]), story: n.game + ' ' + n.kind, at: Date.now(), two: !!r.jpg2, size: Buffer.from(r.jpg, 'base64').length } }];
