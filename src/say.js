// node say.js model.json picture.png   prints the text in reading order
const fs = require('fs'), { PNG } = require('pngjs'), r = require('./pack.js')(process.argv[2]), X = r.X; X.load(r.text);
for (const f of process.argv.slice(3)) { const p = PNG.sync.read(fs.readFileSync(f)), im = { data: p.data, width: p.width, height: p.height }, L = []; for (const l of X.read.find(im)) { const q = X.read.line(im, l); if (q.text.trim() && q.conf > .45) L.push({ ...l, ...q }) } console.log('=== ' + f + '\n' + X.order(L)) }
