// The two networks: their shape, how their integers are laid out in the stream, and how to run them.
const SQ = 8, BQ = 12;
// tensors of integers. Weights cluster: the size of a weight is predicted from the weights before it in its row and column.
function matrix(bit, C, kind, rows, cols, q) {
  const out = q || [], col = Array(cols).fill(1), T = C[kind] = C[kind] || [];
  for (let r = 0; r < rows; r++) {
    const o = out[r] = out[r] || []; let run = 1;
    for (let c = 0; c < cols; c++) {
      const v = o[c] = int(bit, T, Math.clz32(col[c] * 64) * 32 + Math.clz32(run * 64), q && o[c]), a = Math.min(9, Math.abs(v));
      col[c] += (a - col[c]) / Math.min(r + 2, 60); run += (a - run) / Math.min(c + 2, 16)
    }
  }
  return out
}
// a layer's outputs: scales (steps of 2^(1/8), as differences from their average so far), signs and biases
function norms(bit, C, n, t) {
  const g = t || { s: [], n: [], b: [] }, T = C.n = C.n || []; let p = 0;
  for (let i = 0; i < n; i++) { const a = Math.round(p); g.s[i] = a + int(bit, T, i ? 1 : 0, t && g.s[i] - a); p += (g.s[i] - p) / (i + 1) }
  for (let i = 0; i < n; i++) g.n[i] = bit(T, 200, t && g.n[i]);
  for (let i = 0; i < n; i++) g.b[i] = int(bit, T, 2, t && g.b[i]);
  return g
}
// bytes, each coded after the one before it
function blob(bit, C, v) {
  const o = [], n = raw(bit, C, 13, v && v.length); let p = 0;
  for (let i = 0; i < n; i++) { let t = 1; for (let j = 7; j >= 0; j--) t = t * 2 + bit(C[p] = C[p] || [], t, v && v[i] >> j & 1); o.push(p = t - 256) }
  return o
}
const raw = (bit, C, n, v) => { let t = 0; while (n--) t = t * 2 + bit(C, 'r' + n, v === undefined ? v : v >> n & 1); return t };
// walk over both networks in file order; f(kind, rows, cols, outputs?) handles one matrix
function walk(f) {
  return SPEC.map((net, w) => {
    let c = 1; const L = [];
    const lay = l => { const [t, o, k, s, p, r] = l, i = c; c = o; L.push({ t, i, o, k, s, p, r, d: t == 'd' && f(0, k[0] * k[1], i), m: f(1, t == 'd' ? i : i * k[0] * k[1], o, 1) }) };
    if (w) net.forEach(lay), L.push({ m: f(2, c / 2, KN, 1) });
    else { const [a, b, z] = net; a.forEach(lay); const e = c; b.forEach(lay); L.push({ u: 1, m: f(1, c, e, 1), i: c, o: e }); c = e; z.forEach(lay); L.push({ m: f(2, c, 4, 1), i: c }) }
    return L
  })
}
// characters: class 0 is "nothing"; accented letters are scored as letter + accent
let SPEC, CFG, CH, KN = 0, K = 0, NETS, base = [], acc = [];
function letters() {
  const { typo: TYPO, acc: ACC } = CFG; SPEC = CFG.spec;
  const cp = String.fromCodePoint, B = [...Array(95).keys()].map(i => cp(i + 32)).concat(TYPO.map(c => cp(c)));
  CH = B.slice(); base = [0, ...B.map((_, i) => i + 1)]; acc = base.map(() => 0);
  ACC.forEach(([a, s], k) => { for (const b of s) for (const c of [b, b.toUpperCase()]) { const x = (c + cp(a)).normalize('NFC'); if (x[1] == null && !CH.includes(x)) CH.push(x), base.push(B.indexOf(c) + 1), acc.push(k + 1) } });
  KN = B.length + 1 + ACC.length; K = CH.length + 8 & -8     // classes, rounded up to a multiple of 8
}
// integers -> weights in the memory of the engine, in panels of 8 outputs: [8 biases][inputs x 8]
function pack(rows, cols, get, bias) {
  const c8 = cols + 7 & -8, w = top; top += c8 * (rows + 1);
  for (let c = 0; c < c8; c++) { const p = w + (c >> 3) * 8 * (rows + 1) + (c & 7); M[p] = c < cols ? bias(c) : -1e9; for (let r = 0; r < rows; r++) M[p + 8 + r * 8] = c < cols ? get(r, c) : 0 }
  return w
}
function load(text) {
  const bit = decoder(text), C = {}, wasm = blob(bit, C.w = {});
  CFG = JSON.parse(String.fromCharCode(...blob(bit, C.t = {}))); letters();
  const nets = walk((kind, r, c, g) => { const q = matrix(bit, C, kind, r, c); return g ? { q, ...norms(bit, C, c), r, c } : { q, r, c } });
  init(new Uint8Array(wasm));
  const put = m => { const S = m.s.map((s, i) => 2 ** (s / SQ) * (m.n[i] ? -1 : 1)); return pack(m.r, m.c, (r, c) => m.q[r][c] * S[c], c => m.b[c] / BQ) };
  NETS = nets.map((L, w) => L.map((l, i) => {
    if (l.d) { const p = top; top += l.d.r * l.d.c; l.d.q.forEach((o, r) => o.forEach((v, c) => M[p + r * l.d.c + c] = v)); put(l.m); return { ...l, w: p } }
    if (w && i == L.length - 1) { const s = l.m.s.map(v => 2 ** (v / SQ)), A = c => acc[c] ? KN - CFG.acc.length - 1 + acc[c] : -1, h = l.m; return { w: pack(h.r, CH.length + 1, (r, c) => h.q[r][base[c]] * s[base[c]] + (acc[c] ? h.q[r][A(c)] * s[A(c)] : 0), c => (h.b[base[c]] + (acc[c] ? h.b[A(c)] : 0)) / BQ) } }
    return { ...l, w: put(l.m) }
  }));
  top = top + 15 & -16
}
function net(which, h, w) {
  const L = NETS[which], p = top; let skip, sh, sw, i = 0, c = 1;
  if (which) {
    for (; i < L.length - 1; i++) [h, w] = layer(L[i], p, h, w), c = L[i].o;
    const n = w * 2, q = p + Math.max(n * c / 2, 0); P(p, L[i].w, q, n, c / 2, K, 0); M.copyWithin(p, q, q + n * K); return [1, n]
  }
  const na = SPEC[0][0].length;
  let base0 = p;
  for (; i < na; i++) [h, w] = layer(L[i], p, h, w), c = L[i].o;
  sh = h; sw = w; skip = M.slice(p, p + h * w * c); const c2 = c;
  for (; !L[i].u; i++) [h, w] = layer(L[i], p, h, w), c = L[i].o;
  const q = p + h * w * c; P(p, L[i].w, q, h * w, c, c2, 0); i++; c = c2;
  for (let y = 0, o = 0; y < sh; y++) for (let x = 0; x < sw; x++) { let s = q + ((y >> 1) * w + (x >> 1)) * c; for (let u = 0; u < c; u++, o++) { const v = skip[o] + M[s++]; skip[o] = v > 0 ? v : 0 } }
  M.set(skip, p); h = sh; w = sw;
  for (; i < L.length - 1; i++) [h, w] = layer(L[i], p, h, w);
  const z = p + h * w * c; P(p, L[i].w, z, h * w, c, 8, 0); M.copyWithin(p, z, z + h * w * 8);
  return [h, w]
}
