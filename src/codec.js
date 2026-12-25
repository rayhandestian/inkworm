// Adaptive arithmetic coding with base-90 digits: the model is stored directly in characters a URL leaves alone.
// c.bit(ctx, i, b): coder and decoder share everything above this call.
const AB = ' !$&()*+,-./0123456789:;<=>@ABCDEFGHIJKLMNOPQRSTUVWXYZ[]^_abcdefghijklmnopqrstuvwxyz{|}~' + "'`";
function decoder(s) {
  let i = 0, code = 0, range = 1;
  const D = {}; for (let j = 0; j < 90; j++) D[AB[j]] = j;
  return (c, k) => {
    const o = c[k] || (c[k] = [.5, 0]);
    while (range < 1e10) range *= 90, code = code * 90 + (D[s[i++]] | 0);
    const m = Math.floor(range * o[0]), b = code < m ? 1 : 0;
    if (b) range = m; else code -= m, range -= m;
    return adapt(o, b)
  }
}
// each decision learns its own odds as it goes
function adapt(o, b) {
  o[0] = Math.min(.9995, Math.max(.0005, o[0] + (b - o[0]) / Math.min(++o[1] + 1.5, 400)));
  return b
}
function encoder() {
  let low = 0n, range = 1, n = 0, pend = 0n, pn = 0;
  const parts = [];       // low is one huge number; keep it whole, it is only 50,000 digits
  let bits = 0;
  const f = (c, k, b) => {
    const o = c[k] || (c[k] = [.5, 0]);
    while (range < 1e10) range *= 90, low *= 90n, n++;
    const p = o[0], m = Math.floor(range * p);
    bits -= Math.log2(b ? p : 1 - p);
    if (b) range = m; else low += BigInt(m), range -= m;
    return adapt(o, b)
  };
  f.bits = () => bits;
  f.end = () => { // enough digits to pin the interval
    let v = low + BigInt(Math.floor(range / 2)), s = []; 
    const conv = (x, len) => { if (len <= 40) { let t = ''; for (let j = 0; j < len; j++) { t = AB[Number(x % 90n)] + t; x /= 90n } return t } const h = len >> 1, d = 90n ** BigInt(h); return conv(x / d, len - h) + conv(x % d, h) };
    let t = conv(v, n); return t.replace(/ +$/, '')
  };
  return f
}
// a signed integer: zero?, sign, then unary magnitude; ctx is a table, k picks the row
const int = (bit, c, k, v) => {
  const a = Math.abs(v); let n = 0;
  if (bit(c, k * 32, v === undefined ? v : +(v == 0))) return 0;
  const s = bit(c, k * 32 + 1, v === undefined ? v : +(v < 0));
  do n++; while (!bit(c, k * 32 + 1 + Math.min(n, 30), v === undefined ? v : +(a == n)));
  return s ? -n : n
};
