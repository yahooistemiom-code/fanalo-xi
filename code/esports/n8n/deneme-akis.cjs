// the desk as a test flow: started by hand, real Gemini, Google and GitHub, but the two X steps are switched off and have no credential
const fs = require('fs'), j = JSON.parse(fs.readFileSync(__dirname + '/out/desk.json')), N = j.nodes, o = N.find(n => n.name === 'Order');
Object.assign(o, { type: 'n8n-nodes-base.code', typeVersion: 2, parameters: { jsCode: 'return [];' } }); N.push({ parameters: {}, type: 'n8n-nodes-base.manualTrigger', typeVersion: 1, position: [-240, 0], id: '5e5e0000-0000-4000-a000-000000000001', name: 'Test start' }); j.connections['Test start'] = { main: [[{ node: 'Order', type: 'main', index: 0 }]] };
for (const n of ['Upload', 'Post']) { const x = N.find(q => q.name === n); delete x.credentials; x.disabled = true; }
const r = N.find(n => n.name === 'Read'); r.parameters.jsCode = r.parameters.jsCode.replace('today is ${new Date().toLocaleDateString', 'today is ${new Date(s.first).toLocaleDateString');   // old stories are judged as on their own day
for (const n of ['Photo job', 'Eye']) { const x = N.find(q => q.name === n); x.parameters.jsCode = x.parameters.jsCode; }
if (process.argv[2] === 'metin') delete j.connections['Ask Google?'], delete j.connections['Proved?'];   // words only: stops before the photos
j.name = 'Esports test (temporary)'; fs.writeFileSync(__dirname + '/out/' + (process.argv[2] || 'test') + '.json', JSON.stringify(j)); console.log('test', N.length, 'nodes; X credentials left:', N.filter(n => JSON.stringify(n.credentials || {}).includes(JSON.parse(fs.readFileSync(__dirname + '/../ids.json')).x)).length);
