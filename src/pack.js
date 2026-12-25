// model.json -> the model as text. node pack.js model.json out.txt
const fs = require('fs'), vm = require('vm'), src = ['codec', 'engine', 'model', 'read', 'order'].map(f => fs.readFileSync(__dirname + '/' + f + '.js', 'utf8')).join('\n');
module.exports = (json, extra = {}, wasmFile = __dirname + '/k.wasm') => {
  const nets = JSON.parse(fs.readFileSync(json)), wasm = fs.readFileSync(wasmFile), flat = nets.map(n => n.spec), T = nets.map(n => n.t);
  const ctx = vm.createContext({ console, Math, WebAssembly, module: undefined, performance, Float32Array, Uint8Array, Float64Array, String, Array, BigInt });
  vm.runInContext(src + `\n;var X = { encoder, decoder, matrix, norms, int, blob, cfg: c => { CFG = c; letters() }, walk, load, nowasm: () => { WebAssembly = 0 }, net, read: typeof line == 'undefined' ? 0 : { find, line }, order, get CH() { return CH }, get K() { return K }, get top() { return top }, get M() { return M }, get KN() { return KN } }`, ctx);
  const X = ctx.X, cfg = { ...require('./consts.js'), spec: flat, ...extra }, js = JSON.stringify(cfg, (k, v) => typeof v == 'boolean' ? +v : v); X.cfg(JSON.parse(js));
  const bit = X.encoder(), C = {}, sizes = []; X.blob(bit, C.w = {}, [...wasm]);
  sizes.push(['wasm', bit.bits()]);
  X.blob(bit, C.t = {}, [...Buffer.from(js)]); sizes.push(['tables ' + js.length, bit.bits() - sizes[0][1]]);
  const all = T.flat(); let n = 0;
  X.walk((kind, r, c, g) => { const t = all[n], a = bit.bits(); 
    if (g) { X.matrix(bit, C, kind, r, c, t.q); const b = bit.bits(); X.norms(bit, C, c, t); sizes.push([`m${n} ${r}x${c}`, b - a, bit.bits() - b, (b - a) / r / c]) }
    else { X.matrix(bit, C, kind, r, c, t.q); sizes.push([`d${n} ${r}x${c}`, bit.bits() - a, 0, (bit.bits() - a) / r / c]) } n++; return {} });
  return { text: bit.end(), sizes, bits: bit.bits(), X, flat }
};
if (require.main === module) {
  const r = module.exports(process.argv[2]); fs.writeFileSync(process.argv[3], r.text);
  for (const s of r.sizes) console.log(s[0].padEnd(16), s.slice(1).map(x => x.toFixed(x < 20 ? 2 : 0)).join('  ')); console.log('bits', r.bits | 0, 'chars', r.text.length, 'ideal', Math.ceil(r.bits / Math.log2(90)))
}
