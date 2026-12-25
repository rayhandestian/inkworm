// The bookmark: click a picture, a video or the whole tab, and its text can be selected.
const D0 = document, ce = (t, c, p, s) => { const e = D0.createElement(t); if (c) e.className = c; if (s) e.textContent = s; p && p.append(e); return e };
function ui() {
  const host = ce('div'), root = host.attachShadow({ mode: 'open' }), css = new CSSStyleSheet, nap = () => new Promise(r => setTimeout(r));
  css.replaceSync(CFG.css);
  root.adoptedStyleSheets = [css]; host.style.cssText = 'position:absolute;top:0;left:0;z-index:2147483647'; D0.documentElement.append(host);
  const bar = ce('div', 'b', root), msg = ce('span', '', bar), say = s => msg.textContent = s, sorry = () => say('Not allowed. Paste a screenshot instead.'), btn = (s, f, c) => { const b = ce('button', c, bar, s); b.onclick = f; return b };
  const frame = ce('div', 'f', root); let target, all = [], picking = 1, job = 0;
  const clear = () => root.querySelectorAll('.t').forEach(e => e.remove()), place = (e, r) => Object.assign(e.style, { left: r.left + scrollX + 'px', top: r.top + scrollY + 'px', width: r.width + 'px', height: r.height + 'px' });
  const url = e => { const m = /url\("?(.*?)"?\)/.exec(getComputedStyle(e).backgroundImage); return m && m[1] };
  const under = (x, y) => D0.elementsFromPoint(x, y).find(e => e != host && (/^(img|video|canvas|svg)$/i.test(e.tagName) || url(e)));
  const move = e => { if (!picking) return; target = under(e.clientX, e.clientY); if (target) place(frame, target.getBoundingClientRect()); frame.hidden = !target };
  const pick = e => { if (!picking || e.composedPath().includes(host)) return; if (target) { e.preventDefault(); e.stopPropagation(); if (e.type == 'click') take(target) } };
  const grab = (src, w, h) => { const c = ce('canvas'), z = Math.min(1, Math.sqrt(6e6 / w / h)); c.width = Math.round(w * z); c.height = Math.round(h * z); const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(src, 0, 0, c.width, c.height); return g.getImageData(0, 0, c.width, c.height) };
  const load = (u, cors) => new Promise((y, n) => { const i = new Image; if (cors) i.crossOrigin = 'anonymous'; i.onload = () => y(i); i.onerror = n; i.src = u });
  // the pixels of an element. Browsers hide pictures from other sites, so there are several ways to ask
  const pixels = async e => {
    const t = e.tagName.toLowerCase();
    if (/video|canvas/.test(t)) return grab(e, e.videoWidth || e.width, e.videoHeight || e.height);
    if (t == 'svg') { const r = e.getBoundingClientRect(), q = e.cloneNode(1); q.style.position = 'static'; q.setAttribute('width', r.width); q.setAttribute('height', r.height); return grab(await load('data:image/svg+xml,' + encodeURIComponent(new XMLSerializer().serializeToString(q))), r.width * 2, r.height * 2) }
    const u = t == 'img' ? e.currentSrc || e.src : url(e);
    try { const i = t == 'img' ? e : await load(u); return grab(i, i.naturalWidth, i.naturalHeight) } catch (x) { }
    try { const b = await createImageBitmap(await (await fetch(u)).blob()); return grab(b, b.width, b.height) } catch (x) { }
    const i = await load(u, 1); return grab(i, i.naturalWidth, i.naturalHeight)
  };
  const screen = async r => {
    const s = await navigator.mediaDevices.getDisplayMedia({ video: { displaySurface: 'browser' }, preferCurrentTab: true, selfBrowserSurface: 'include' }), v = ce('video'); v.srcObject = s; v.muted = true; host.style.display = 'none';
    await v.play(); await new Promise(r => setTimeout(r, 350));
    const z = v.videoWidth / innerWidth, i = grab(v, v.videoWidth, v.videoHeight); s.getTracks().forEach(t => t.stop()); host.style.display = '';
    if (!r) return i;
    const c = ce('canvas'), g = c.getContext('2d'); c.width = i.width; c.height = i.height; g.putImageData(i, 0, 0); const q = i.width / innerWidth; return g.getImageData(r.left * q, r.top * q, Math.max(1, r.width * q), Math.max(1, r.height * q))
  };
  const take = async e => {
    const r = e.getBoundingClientRect(); picking = 0; frame.hidden = 1;
    let im; say('Reading…'); await nap();
    try { im = await pixels(e) } catch (x) { say('This site locks its pictures.'); more.textContent = 'Read it off the screen'; more.onclick = async () => { try { await show(await screen(e.getBoundingClientRect()), e.getBoundingClientRect(), e) } catch (x) { sorry() } }; picking = 1; return }
    show(im, r, e)
  };
  // put selectable text over the picture, line by line as it is read
  const show = async (im, r, el) => {
    const me = ++job, box = ce('div', el || r ? 't' : 't m'); let into = box, z; picking = 0; frame.hidden = 1;
    root.insertBefore(box, bar);
    if (r) {
      place(box, r); z = r.width / im.width; let dx = 0, dy = 0;
      if (el && getComputedStyle(el).objectFit != 'fill' && /img|video/i.test(el.tagName)) { const f = getComputedStyle(el).objectFit, s = Math[f == 'cover' ? 'max' : 'min'](r.width / im.width, r.height / im.height); z = s; dx = (r.width - im.width * s) / 2; dy = (r.height - im.height * s) / 2 }
      into = ce('div', '', box); into.style.cssText = `position:absolute;left:${dx}px;top:${dy}px`
    } else { into = ce('div', '', box); z = Math.min(1, (innerWidth - 60) / im.width); into.style.cssText = `position:relative;margin:auto;width:${im.width * z}px`; const c = ce('canvas', '', into); c.width = im.width; c.height = im.height; c.style.width = im.width * z + 'px'; c.getContext('2d').putImageData(im, 0, 0) }
    say('Looking for text…'); await nap();
    const ls = find(im).sort((a, b) => a.y - b.y); let t = performance.now(), n = 0; all = [];
    for (const l of ls) {
      const q = line(im, l); if (me != job) return; n++;
      if (q.text.trim() && q.conf > .45) {
        Object.assign(l, q); all.push(l);
        const e = ce('div', 'l', into), fs = l.h * z * .82; e.style.cssText = `left:${l.x * z}px;top:${l.y * z}px;width:${l.w * z}px;height:${l.h * z}px;font-size:${fs}px;line-height:${l.h * z}px;transform:rotate(${Math.atan(l.s)}rad)`;
        // one span per word, stretched to where the word really is
        for (const m of l.text.matchAll(/\S+\s*/g)) { const a = m.index && l.at[m.index] - l.h * .2, b = l.at[m.index + m[0].length] || l.w, s = ce('span', '', e, m[0]); s.style.left = a * z + 'px'; s.style.transform = `scaleX(${(b - a - l.h * .1) * z / (s.offsetWidth || 1)})` }
        e.append('\n')
      }
      if (performance.now() - t > 40) { say(`Reading ${n} of ${ls.length}`); await nap(); t = performance.now() }
    }
    say(all.length ? `${all.length} line${all.length > 1 ? 's' : ''}. Select, or` : 'No text found.');
    more.textContent = 'Another'; more.onclick = again; copy.hidden = !all.length; whole.hidden = 1
  };
  const again = () => { job++; clear(); picking = 1; say('Click a picture or video, or paste a screenshot'); more.textContent = 'Open…'; more.onclick = file; copy.hidden = 1; whole.hidden = 0 };
  const file = () => { const i = ce('input'); i.type = 'file'; i.accept = 'image/*'; i.onchange = () => open(i.files[0]); i.click() };
  const open = async f => { clear(); const b = await createImageBitmap(f); show(grab(b, b.width, b.height)) };
  const paste = e => { const f = [...(e.clipboardData || e.dataTransfer).items].find(i => i.type.startsWith('image/')); if (f) { e.preventDefault(); open(f.getAsFile()) } };
  const key = e => { if (e.key == 'Escape') close() };
  const copy = btn('Copy all', async () => { const s = order(all); try { await navigator.clipboard.writeText(s) } catch (x) { const a = ce('textarea', '', root); a.value = s; a.select(); D0.execCommand('copy'); a.remove() } copy.textContent = 'Copied'; setTimeout(() => copy.textContent = 'Copy all', 1200) }, 'y');
  const whole = btn('Whole tab', async () => { try { const i = await screen(); show(i, { left: 0, top: 0, width: innerWidth, height: innerHeight }) } catch (x) { sorry() } });
  const more = btn('Open…'), x = btn('✕', () => close());
  const L = [['mousemove', move], ['click', pick], ['pointerdown', pick], ['paste', paste], ['keydown', key]];
  const close = () => { job++; L.forEach(([a, b]) => removeEventListener(a, b, true)); host.remove(); window[TAG] = 0 };
  L.forEach(([a, b]) => addEventListener(a, b, true)); again();
  return close
}
