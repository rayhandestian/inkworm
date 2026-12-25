// npm test
const fs = require('fs'), path = require('path'), { PNG } = require('pngjs'), pack = require('./pack.js'), root = path.join(__dirname, '..');
let bad = 0; const ok = (name, yes, more = '') => { console.log((yes ? 'ok    ' : 'FAIL  ') + name + (more ? '   ' + more : '')); if (!yes) bad++ };
const url = fs.readFileSync(root + '/bookmark.txt', 'utf8');
ok('fits in a bookmark', url.length <= 65535, url.length + ' characters');
ok('only characters that an address keeps', /^[\x20-\x7e]*$/.test(url) && !/[#?]/.test(url) && !/%(?!2[35]|3F)/.test(url) && !url.endsWith(' '));
ok('no detour that a strict site would block', !/\beval\(|new Function|innerHTML|insertAdjacentHTML|document\.write/.test(url));

const r = pack(root + '/model/model.json'), X = r.X;
{ // what goes in comes out
  const enc = X.encoder(), C = [], v = Array.from({ length: 3000 }, (_, i) => Math.round(Math.sin(i * i) * (i % 7)));
  v.forEach(x => X.int(enc, C, 0, x)); const dec = X.decoder(enc.end()), D = [];
  ok('numbers survive the coder', v.every(x => X.int(dec, D, 0) === x));
}
const see = X => fs.readdirSync(root + '/test').filter(f => f.endsWith('.png')).map(f => {
  const p = PNG.sync.read(fs.readFileSync(root + '/test/' + f)), im = { data: p.data, width: p.width, height: p.height }, L = [];
  for (const l of X.read.find(im)) { const q = X.read.line(im, l); if (q.text.trim() && q.conf > .45) L.push({ ...l, ...q }) }
  return [f, X.order(L)]
});
X.load(r.text); const got = see(X);
for (const [f, t] of got) {
  const g = root + '/test/' + f.replace('.png', '.txt');
  if (process.argv.includes('--accept')) fs.writeFileSync(g, t + '\n');
  ok('reads ' + f, fs.readFileSync(g, 'utf8') == t + '\n')
}
const s = pack(root + '/model/model.json'); s.X.nowasm(); s.X.load(s.text);
ok('same answers without WebAssembly', JSON.stringify(see(s.X)) == JSON.stringify(got));
process.exit(bad ? 1 : 0)
