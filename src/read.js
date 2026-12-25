// Image in, lines of text out.   Uses net() from model.js: net(which, h, w) runs a network on the map at M[top...]
const sig = x => 1 / (1 + Math.exp(-x));
// ---- 1. find lines -------------------------------------------------------------------------------------------------
function find(im) {
  const { data: d, width: W, height: H } = im, found = [], grey = new Float32Array(W * H);
  for (let i = 0; i < grey.length; i++) grey[i] = d[i * 4] * .299 + d[i * 4 + 1] * .587 + d[i * 4 + 2] * .114;
  for (const k of [1, 3, 8]) {
    const w = W / k | 0, h = H / k | 0;
    if (k > 1 && Math.min(w, h) < 16) continue;
    const pw = w + 7 & -8, ph = h + 7 & -8, g = top;
    for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++) {        // grey, averaged over k x k, edges repeated
      let s = 0;
      for (let v = 0, p = Math.min(y, h - 1) * W * k + Math.min(x, w - 1) * k; v < k; v++, p += W) for (let u = 0; u < k; u++) s += grey[p + u];
      M[g + y * pw + x] = s / k / k / 255 - .5
    }
    const [oh, ow] = net(0, ph, pw), on = (y, x) => M[g + (y >> 1) * ow * 8 + x * 8 + (y & 1)], seen = new Uint8Array(oh * ow * 2), st = [];
    for (let i = 0; i < seen.length; i++) if (!seen[i] && on(i / ow | 0, i % ow) > 0) {
      // one connected blob of text core: average its edges, weighted by confidence, and fit a slope
      let n = 0, sw = 0, sx = 0, sxx = 0, t = 0, b = 0, tx = 0, bx = 0, a = 1e9, z = 0;
      seen[i] = 1; st.push(i);
      while (st.length) {
        const j = st.pop(), y = j / ow | 0, x = j % ow, c = (y >> 1) * 4 + 2, q = g + ((y >> 1) * ow + x) * 8, s = sig(on(y, x)), T = c - M[q + 2] * 8, B = c + M[q + 3] * 8, X = x * 4 + 2;
        n++; sw += s; sx += s * X; sxx += s * X * X; t += s * T; b += s * B; tx += s * T * X; bx += s * B * X; a = Math.min(a, x); z = Math.max(z, x);
        for (let v = Math.max(0, y - 1); v <= Math.min(oh * 2 - 1, y + 1); v++) for (let u = Math.max(0, x - 1); u <= Math.min(ow - 1, x + 1); u++)
          if (!seen[v * ow + u] && on(v, u) > 0) seen[v * ow + u] = 1, st.push(v * ow + u)
      }
      const m = sx / sw, x0 = a * 4, x1 = z * 4 + 4, hh = (b - t) / sw, s = x1 - x0 > 60 ? ((tx + bx - m * (t + b)) / sw / 2) / (sxx / sw - m * m + 400) : 0, sc = sw / n;
      if (hh > 5 && x1 - x0 > hh / 4) found.push({ x: x0 * k, y: (t / sw + s * (x0 - m)) * k, w: (x1 - x0) * k, h: hh * k, s, k, r: sc - .15 * Math.abs(Math.log(hh / 15)) + .02 * Math.log(Math.max(1, (x1 - x0) / hh)) })
    }
  }
  // the same line can turn up at two scales: keep the better one
  const keep = [];
  for (const l of found.sort((a, b) => b.r - a.r))
    if (!keep.some(q => {
      const t = o => Math.min(o.y, o.y + o.s * o.w), b = o => Math.max(o.y, o.y + o.s * o.w) + o.h, iy = Math.min(b(l), b(q)) - Math.max(t(l), t(q)), ix = Math.min(l.x + l.w, q.x + q.w) - Math.max(l.x, q.x);
      return q.k != l.k && ix > 0 && iy > 0 && ix * iy > .35 * Math.min(l.w * l.h, q.w * q.h)
    })) keep.push(l);
  // very short pieces are read together with their neighbour: on its own, a minus sign or a quote is easy to misread
  const rows = [];
  for (const b of keep.sort((a, b) => a.x - b.x)) {
    const at = a => a.y + a.s * (b.x - a.x), h = a => Math.min(a.h, b.h), a = rows.find(a => Math.min(a.w, b.w) < Math.max(a.h, b.h) * 2.2 && b.x - a.x - a.w < h(a) * (Math.abs(Math.log(a.h / b.h)) < .4 ? 2 : .8) && Math.min(at(a) + a.h, b.y + b.h) - Math.max(at(a), b.y) > h(a) * .8);
    if (a) {
      if (b.w > a.w) a.y = b.y - b.s * (b.x - a.x), a.s = b.s, a.h = b.h;      // the longer piece knows better how the line runs
      a.w = Math.max(a.w, b.x + b.w - a.x)
    } else rows.push(b)
  }
  return rows
}
// ---- 2. read one line ----------------------------------------------------------------------------------------------
const NH = 24, BODY = 20, MX = 4.5, ZOOM = .95, DY = .3;
function line(im, l) {
  const { data: d, width: W, height: H } = im, z = BODY / l.h, k = Math.max(1, Math.round(1 / z)), n = Math.max(12, Math.round(l.w * z + 2 * MX)), g = top;
  // the part of the picture this line needs, k x k pixels averaged into one
  const fx = j => (l.x + (j + .5 - MX) / z) / k - .5, fy = (i, j) => (l.y + ((i + .5 - NH / 2) * ZOOM + BODY / 2 + DY + l.s * (j + .5 - MX)) / z) / k - .5,
    x0 = Math.floor(fx(0)), y0 = Math.floor(Math.min(fy(0, 0), fy(0, n))), cw = Math.floor(fx(n)) - x0 + 2, ch = Math.floor(Math.max(fy(NH, 0), fy(NH, n))) - y0 + 2, cell = new Float32Array(cw * ch * 3);
  for (let y = 0; y < ch * k; y++) for (let x = 0; x < cw * k; x++) {
    const p = (Math.min(H - 1, Math.max(0, y0 * k + y)) * W + Math.min(W - 1, Math.max(0, x0 * k + x))) * 4, q = ((y / k | 0) * cw + (x / k | 0)) * 3;
    for (let o = 0; o < 3; o++) cell[q + o] += d[p + o] / k / k
  }
  // straighten and scale to 24 rows
  const c = new Float32Array(NH * n * 3), mean = [0, 0, 0], C = [0, 0, 0, 0, 0, 0, 0, 0, 0];
  for (let i = 0; i < NH; i++) for (let j = 0; j < n; j++) {
    const X = fx(j) - x0, Y = fy(i, j) - y0, a = X | 0, b = Y | 0, p = X - a, q = Y - b, e = (b * cw + a) * 3, f = e + cw * 3;
    for (let o = 0; o < 3; o++) mean[o] += c[(i * n + j) * 3 + o] = (cell[e + o] * (1 - p) + cell[e + 3 + o] * p) * (1 - q) + (cell[f + o] * (1 - p) + cell[f + 3 + o] * p) * q
  }
  // colour to one channel: the direction in which this line's colours vary most, text positive
  for (let i = 0; i < c.length; i += 3) for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) C[a * 3 + b] += (c[i + a] - mean[a] / NH / n) * (c[i + b] - mean[b] / NH / n);
  let v = [.5, 1, .3];
  for (let t = 0; t < 30; t++) { const r = [0, 3, 6].map(i => C[i] * v[0] + C[i + 1] * v[1] + C[i + 2] * v[2]), m = Math.hypot(...r) || 1; v = r.map(x => x / m) }
  let s2 = 0, s3 = 0;
  for (let i = 0; i < NH * n; i++) { const t = M[g + i] = (c[i * 3] - mean[0] / NH / n) * v[0] + (c[i * 3 + 1] - mean[1] / NH / n) * v[1] + (c[i * 3 + 2] - mean[2] / NH / n) * v[2]; s2 += t * t; s3 += t * t * t }
  const sd = Math.sqrt(s2 / NH / n) * (s3 < 0 ? -1 : 1) || 1;
  for (let i = 0; i < NH * n; i++) M[g + i] /= sd * 1.02;
  const T = net(1, NH, n)[1];         // T steps of 2 px, K scores each
  let last = 0, text = '', at = [], conf = 0, m = 0;
  for (let t = 0; t < T; t++) {
    const r = M.subarray(g + t * K, g + t * K + K); let b = 0;
    for (let i = 0; i < K; i++) if (r[i] > r[b]) b = i;
    if (b && b != last) text += CH[b - 1], at.push((t * 2 + 1 - MX) / z), conf += 1 / r.reduce((s, x) => s + Math.exp(x - r[b]), 0), m++;
    last = b
  }
  return { text, at, conf: m ? conf / m : 0 }
}
