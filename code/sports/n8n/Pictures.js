// One item for each picture; two pictures stay two pictures.
const b = $('Card wait').first().json.body;
return [b.jpg, b.jpg2].filter(Boolean).map(jpg => ({ json: { jpg } }));
