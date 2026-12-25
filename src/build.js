// node build.js [model.json] [folder]  ->  bookmark.txt (the bookmark's address), inkworm.js (the engine as a script), size.json
const fs = require('fs'), { minify } = require('terser'), pack = require('./pack.js');
const LIMIT = 65535, MODEL = process.argv[2] || __dirname + '/../model/model.json';
(async () => {
  const css = fs.readFileSync(__dirname + '/ui.css', 'utf8').replace(/\n/g, ''), r = pack(MODEL, { css }), rl = pack(MODEL), out = process.argv[3] || __dirname + '/../build', rd = f => fs.readFileSync(__dirname + '/' + f + '.js', 'utf8');
  const strip = s => s.replace(/function encoder\(\)[\s\S]*?\n}\n/, '').replace(/if \(typeof module.*\n/, '');
  // Math.max -> a one-letter name
  const maths = s => { const f = [...new Set(s.match(/\bMath\.\w+/g))].map(x => x.slice(5)); return `let {${f.map(x => x + ':M_' + x)}}=Math;` + s.replace(/\bMath\.(\w+)/g, 'M_$1') };
  const core = strip(['codec', 'engine', 'model', 'read', 'order'].map(rd).join('\n'));
  const opt = { compress: { passes: 4, unsafe_math: true, pure_getters: true, booleans_as_integers: true, ecma: 2020, drop_console: true }, mangle: { toplevel: true }, format: { ascii_only: true, quote_style: 3 }, toplevel: true };
  const min = async (body, o = opt) => (await minify(body, o)).code;
  const text = r.text, q = '"' + text + '"';
  // the bookmark: a second click closes it
  const app = await min(`(T=>{${maths(`const TAG='__inkworm';${core}\n${rd('ui')}\n`)}if(window[TAG])window[TAG]();else{load(T);window[TAG]=ui()}})("@@")`);
  let code = app.replace(/;$/, '').replace(/\bconst\b/g, 'let'); const at = code.indexOf('"@@"'); if (at < 0) throw 'marker';
  // the text of the model goes in as it is; the three characters that end a URL's path are escaped in the code
  const esc = s => s.replace(/[%#?]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase());
  const url = 'javascript:' + esc(code.slice(0, at)) + q + esc(code.slice(at + 4));
  const lib = `/* inkworm: reads printed text in pictures. MIT licence. Built by js/build.js, do not edit. */\n` + await min(`const Inkworm=(()=>{${core}\nlet ready;const read=async(src,o={})=>{if(!ready){load("@@");ready=1}let im=src,z=1;const w=src.naturalWidth||src.videoWidth||src.width,h=src.naturalHeight||src.videoHeight||src.height;z=Math.min(1,Math.sqrt(6e6/w/h));if(!src.data||z<1){let s=src;if(src.data){s=new OffscreenCanvas(w,h);s.getContext('2d').putImageData(src,0,0)}const a=Math.round(w*z),b=Math.round(h*z),g=new OffscreenCanvas(a,b).getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,a,b);g.drawImage(s,0,0,a,b);im=g.getImageData(0,0,a,b)}let t=performance.now(),L=[];for(const l of find(im)){const r=line(im,l);if(r.text.trim()&&r.conf>(o.min??.45))L.push({text:r.text,conf:r.conf,x:l.x/z,y:l.y/z,w:l.w/z,h:l.h/z,slope:l.s,at:r.at.map(a=>a/z)});if(performance.now()-t>40&&!o.sync){await new Promise(r=>setTimeout(r));t=performance.now()}}L.sort((a,b)=>a.y-b.y);return{lines:L,text:order(L)}};return{read}})();globalThis.Inkworm=Inkworm;typeof module!='undefined'&&(module.exports=Inkworm)`, { ...opt, mangle: true, toplevel: false }).then(s => s.replace('"@@"', () => '"' + rl.text + '"'));
  fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(out + '/bookmark.txt', url); fs.writeFileSync(out + '/inkworm.js', lib);
  fs.writeFileSync(out + '/model.txt', text);
  const W = r.sizes.slice(2), split = r.flat[0].flat().reduce((s, l) => s + (l[0] == 'd' ? 2 : 1), 2), cells = z => z.reduce((s, x) => s + x[0].split(' ')[1].split('x').reduce((a, b) => a * b), 0), wb = W.reduce((s, x) => s + x[1], 0);
  const parts = { split, finder_weights: cells(W.slice(0, split)), reader_weights: cells(W.slice(split)), bits_per_weight: wb / cells(W), url: url.length, limit: LIMIT, model: text.length, code: url.length - text.length, lib: lib.length, model_bits: Math.round(r.bits), bits_free: Math.round((LIMIT - url.length) * Math.log2(90)) };
  fs.writeFileSync(out + '/size.json', JSON.stringify({ ...parts, sizes: r.sizes })); console.log(parts, url.length > LIMIT ? 'TOO BIG' : 'fits')
})()
