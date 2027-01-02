// Not good = no post. No answer of the free Gemini = no post either: nobody else looks at it.
const card = $('Card').first().json; let a = null; try { a = JSON.parse($json.candidates[0].content.parts.map(p => p.text || '').join('')); } catch (e) {}
const bad = a ? ['free', 'natural', 'fits', 'clean'].find(k => a[k] !== true) : 'no answer'; return [{ json: bad ? { fine: false, why: 'the finished photo: ' + bad + ' (' + String((a || {}).why || '').slice(0, 100) + ')', text: card.text } : { ...card, fine: true } }];
