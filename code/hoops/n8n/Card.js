const r = $json.body || {}, j = $('Job').first().json;
if (!r.ok || !r.jpg) return [{ json: { ok: false, why: String(r.why || 'the drawing did not come back in time').slice(0, 300) } }];
const news = j.job.news;
return [{ json: { ok: true, text: r.text, k: r.key, players: JSON.stringify([...(r.players || []), ...(r.photos || [])]), story: news ? String(news.id) : '', at: Date.now(), two: !!r.jpg2, size: Buffer.from(r.jpg, 'base64').length }, pairedItem: { item: 0 }, binary: { data: await this.helpers.prepareBinaryData(Buffer.from(r.jpg, 'base64'), 'fanalo-hoops.jpg', 'image/jpeg') } }];
