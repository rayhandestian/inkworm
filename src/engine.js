// A tiny convolution engine. Every map is height x width x channels, stored at M[p...].
// P: matrix product over channels, D: depthwise convolution. Both exist twice: as WebAssembly SIMD, and here as plain JavaScript
// for pages whose security policy forbids WebAssembly.
let M, P, D, top = 0;
const lists = {}, jsP = (x, w, y, n, ci, co, relu) => {
  // most weights and most inputs are zero, so without SIMD it pays to keep lists of the others
  let L = lists[w];
  if (!L) {
    const at = [0], to = [], v = [];
    for (let i = 0; i < ci; i++) { for (let o = 0; o < co; o++) { const q = M[w + (o >> 3) * 8 * (ci + 1) + 8 + i * 8 + (o & 7)]; if (q) to.push(o), v.push(q) } at.push(to.length) }
    L = lists[w] = [new Int32Array(at), new Int32Array(to), new Float32Array(v), new Float32Array(co).map((_, o) => M[w + (o >> 3) * 8 * (ci + 1) + (o & 7)])]
  }
  const [at, to, v, bias] = L, a = new Float32Array(co);
  for (let j = 0; j < n; j++) {
    a.set(bias);
    for (let i = 0; i < ci; i++) { const u = M[x++]; if (u) for (let k = at[i], e = at[i + 1]; k < e; k++) a[to[k]] += u * v[k] }
    for (let o = 0; o < co; o++) M[y++] = relu && a[o] < 0 ? 0 : a[o]
  }
};
const jsD = (x, w, y, h, wd, c, r, kh, kw, sh, sw) => {
  const m = M;
  for (let i = 0; i < h; i++) for (let j = 0; j < wd; j++, y += c) {
    m.fill(0, y, y + c);
    let q = w;
    for (let u = 0; u < kh; u++) for (let v = 0; v < kw; v++) {
      const s = x + (i * sh + u) * r + (j * sw + v) * c;
      for (let o = 0; o < c; o++) m[y + o] += m[s + o] * m[q++]
    }
  }
};
function init(bytes, mb = 192, noWasm) {
  try {
    if (noWasm) throw 0;
    const mem = new WebAssembly.Memory({ initial: mb * 16 }), e = new WebAssembly.Instance(new WebAssembly.Module(bytes), { env: { memory: mem } }).exports;
    M = new Float32Array(mem.buffer); top = 16;
    P = (x, w, y, n, ci, co, r) => e.p(x * 4, w * 4, y * 4, n, ci, co, r);
    D = (x, w, y, h, wd, c, r, a, b, s, t) => e.d(x * 4, w * 4, y * 4, h, wd, c, r, a, b, s, t)
  } catch (e) { M = new Float32Array(mb << 18); P = jsP; D = jsD; top = 16 }
}
// one layer: {t:'c'|'d', i, o, k:[h,w], s:[h,w], p:[h,w], r:residual, w: where its weights are}
function layer(l, p, h, w) {
  const [kh, kw] = l.k, [sh, sw] = l.s, [ph, pw] = l.p, c = l.i, H = h + 2 * ph, W = w + 2 * pw, r = W * c, oh = ((H - kh) / sh | 0) + 1, ow = ((W - kw) / sw | 0) + 1, n = oh * ow;
  let e = p + Math.max(h * w * c, n * l.o);
  M.fill(0, e, e + H * r);
  for (let i = 0; i < h; i++) M.copyWithin(e + (i + ph) * r + pw * c, p + i * w * c, p + i * w * c + w * c);
  let f = e + H * r;
  if (l.t == 'c') {
    let q = f;
    for (let i = 0; i < oh; i++) for (let j = 0; j < ow; j++) for (let u = 0; u < kh; u++) { const s = e + (i * sh + u) * r + j * sw * c; for (let v = 0; v < kw * c; v++) M[q++] = M[s + v] }
    P(f, l.w, p, n, c * kh * kw, l.o, 1)
  } else {
    D(e, l.w, f, oh, ow, c, r, kh, kw, sh, sw);
    const g = l.w + kh * kw * c;
    if (l.r) { P(f, g, e, n, c, l.o, 0); for (let i = 0; i < n * c; i++) { const v = M[p + i] + M[e + i]; M[p + i] = v > 0 ? v : 0 } }
    else P(f, g, p, n, c, l.o, 1)
  }
  return [oh, ow]
}
if (typeof module != 'undefined') module.exports = { init, layer, mem: () => M, alloc: n => (top += n) - n, P: (...a) => P(...a), D: (...a) => D(...a) };
