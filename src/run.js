// node run.js model.json outdir image...   reads pictures with the real engine and writes words with boxes
const fs = require('fs'), path = require('path'), { PNG } = require('pngjs');
let X; const [, , model, out, ...files] = process.argv;
if (model.endsWith('.json')) { const r = require('./pack.js')(model); X = r.X; if (process.env.NOWASM) X.nowasm(); X.load(r.text) }
const ms = [0, 0, 0]; fs.mkdirSync(out, { recursive: true });
for (const f of files) {
  const p = PNG.sync.read(fs.readFileSync(f)), im = { data: p.data, width: p.width, height: p.height }; let t = performance.now();
  const ls = X.read.find(im); ms[0] += performance.now() - t; t = performance.now(); const W = [];
  for (const l of ls) {
    const q = X.read.line(im, l); if (!q.text.trim() || q.conf < .45) continue;
    const y = l.y + l.s * l.w / 2;
    for (const m of q.text.matchAll(/\S+/g)) { const a = l.x + q.at[m.index] - l.h * .15, b = l.x + q.at[m.index + m[0].length - 1] + l.h * .15; W.push([m[0], a, l.y + l.s * (a - l.x), b, l.y + l.s * (a - l.x) + l.h, q.conf]) }
  }
  ms[1] += performance.now() - t; ms[2]++; fs.writeFileSync(out + '/' + path.basename(f, '.png') + '.json', JSON.stringify(W))
}
console.log(`find ${(ms[0] / ms[2]).toFixed(0)} ms, read ${(ms[1] / ms[2]).toFixed(0)} ms per picture`)
