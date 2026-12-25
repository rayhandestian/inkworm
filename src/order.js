// Lines in reading order, joined into text. Indentation survives when the letters are evenly spaced, so code stays code.
const over = (a, b, x, w) => Math.min(a[x] + a[w], b[x] + b[w]) - Math.max(a[x], b[x]);
function order(ls) {
  // blocks: lines that sit close together
  let B = ls.map(l => [l]);
  const box = l => { const x = Math.min(...l.map(a => a.x)), y = Math.min(...l.map(a => a.y)); return { x, y, w: Math.max(...l.map(a => a.x + a.w)) - x, h: Math.max(...l.map(a => a.y + a.h)) - y } }, short = l => l.reduce((s, a) => s + a.text.length, 0) / l.length < 18,
    merge = near => { for (let i = 0; i < B.length; i++) for (let j = 0; j < i; j++) if (near(B[i], B[j])) { B[j] = B[j].concat(B[i]); B.splice(i, 1); i = Math.max(j - 1, -1); break } };
  const row = (a, b) => over(a, b, 'y', 'h') > Math.min(a.h, b.h) * .6 && Math.max(a.h, b.h) < Math.min(a.h, b.h) * 1.7;
  merge((p, q) => p.some(a => q.some(b => { const h = Math.min(a.h, b.h), side = -over(a, b, 'x', 'w'); return Math.max(a.h, b.h) < h * 1.7 && (side < 0 && -over(a, b, 'y', 'h') < h * 1.1 || row(a, b) && side < h * 1.3) })));
  // tables, receipts, line numbers: columns whose rows match are read across, if one of them holds only short pieces
  merge((p, q) => { const [s, t] = p.length < q.length ? [p, q] : [q, p]; return (short(s) || short(t)) && s.length > 1 && -over(box(p), box(q), 'x', 'w') < s[0].h * 14 && s.filter(a => t.some(b => row(a, b))).length > s.length * .7 });
  B = B.map(l => ({ l, ...box(l) })).sort((a, b) => a.y - b.y || a.x - b.x);
  // a block waits for those above it in the same column and those to its left in the same band
  const out = [];
  while (B.length) out.push(B.splice(Math.max(0, B.findIndex(b => !B.some(a => a != b && (over(a, b, 'x', 'w') > 0 ? a.y < b.y : over(a, b, 'y', 'h') > Math.min(a.h, b.h) * .3 && a.x < b.x)))), 1)[0]);
  return out.map(b => {
    const rows = []; b.l.sort((a, c) => a.y - c.y);
    for (const l of b.l) { const r = rows.find(r => r.some(o => row(o, l))); if (r) r.push(l); else rows.push([l]) }
    const cw = b.l.filter(l => l.text.length > 4).map(l => l.w / l.text.length).sort((a, c) => a - c), m = cw[cw.length >> 1], mono = cw[1] && cw[cw.length * .85 | 0] - cw[cw.length * .15 | 0] < m * .1;
    return rows.map(r => r.sort((a, c) => a.x - c.x).reduce((s, l) => s + (mono ? ' '.repeat(Math.max(s ? 1 : 0, Math.round((l.x - b.x) / m) - s.length)) : s ? '  ' : '') + l.text.trim(), '')).join('\n')
  }).join('\n\n')
}
