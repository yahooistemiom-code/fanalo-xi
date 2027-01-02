// the watch as a test flow: real feeds, stories up to 60 hours old, writes nothing into the memory, hands the story to the real desk as a dry run
const fs = require('fs'), j = JSON.parse(fs.readFileSync(__dirname + '/out/watch.json')), n = x => j.nodes.find(q => q.name === x), L = n('Look').parameters, c = L.jsCode;
L.jsCode = c.replace('HOURS = 5;', 'HOURS = 60;').replace('new Set(st.seen || [])', 'new Set()'); if (L.jsCode.length === c.length) throw new Error('nothing replaced');
n('Remember').disabled = true; j.nodes = j.nodes.filter(q => q.name !== 'Every 10 minutes'); delete j.connections['Every 10 minutes']; j.name = 'Esports test (temporary)'; fs.writeFileSync(__dirname + '/out/izleme.json', JSON.stringify(j)); console.log(j.nodes.length, 'nodes');
