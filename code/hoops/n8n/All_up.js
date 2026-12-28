// "Left is ... Right is ..." must never go out with one picture.
const ids = $input.all().map(x => x.json.data && x.json.data.id).filter(Boolean), want = $('Pictures').all().length;
if (!ids.length || ids.length !== want) throw new Error('only ' + ids.length + ' of ' + want + ' pictures arrived at X');
return [{ json: { ids } }];
