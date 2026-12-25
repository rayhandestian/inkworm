// Ground truth: every visible line of text on the page, with its baseline and font metrics.
window.__gt=(opt)=>{
 opt=opt||{};const cv=document.createElement('canvas').getContext('2d'),mc={};
 const met=(cs)=>{const f=`${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;if(mc[f])return mc[f];cv.font=f;
  const a=cv.measureText('dHbl'),b=cv.measureText('pqgy'),x=cv.measureText('x');
  return mc[f]={A:Math.round(a.fontBoundingBoxAscent),B:Math.round(a.fontBoundingBoxDescent),a:a.actualBoundingBoxAscent,d:b.actualBoundingBoxDescent,x:x.actualBoundingBoxAscent}};
 const cc=new Map();const clip=e=>{if(!e||e===document.documentElement)return[-1e9,1e9,-1e9,1e9];let c=cc.get(e);if(c)return c;c=clip(e.parentElement).slice();const o=getComputedStyle(e);if(e!==document.body&&(o.overflowX!='visible'||o.overflowY!='visible')){const b=e.getBoundingClientRect();c=[Math.max(c[0],b.left),Math.min(c[1],b.right),Math.max(c[2],b.top),Math.min(c[3],b.bottom)]}cc.set(e,c);return c};
 const W=[];const tw=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n,bi=0;const r=document.createRange();
 while(n=tw.nextNode()){
  const p=n.parentElement;if(!p||!n.data.trim())continue;const tag=p.tagName;if(/^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|TEXTAREA|OPTION|TITLE)$/.test(tag))continue;
  const cs=getComputedStyle(p);if(cs.visibility!='visible'||+cs.opacity<.3||cs.display=='none')continue;const fs=parseFloat(cs.fontSize);if(fs<6)continue;
  const m=met(cs);let bad=cs.fontVariantCaps!='normal'||cs.writingMode!='horizontal-tb'||p.closest('[data-x]')?1:0;
  const K=clip(p);const s=n.data,re=/\S+/g;let k;
  while(k=re.exec(s)){
   let parts=[[k.index,k.index+k[0].length]];r.setStart(n,parts[0][0]);r.setEnd(n,parts[0][1]);let q=r.getClientRects();
   if(!q.length)continue;
   if(q.length>1&&q[0].top!=q[q.length-1].top){parts=[];let st=k.index,py=null;for(let i=k.index;i<k.index+k[0].length;i++){r.setStart(n,i);r.setEnd(n,i+1);const c=r.getClientRects()[0];if(!c)continue;if(py!==null&&Math.abs(c.top-py)>3){parts.push([st,i]);st=i}py=c.top}parts.push([st,k.index+k[0].length])}
   for(const [a,b] of parts){r.setStart(n,a);r.setEnd(n,b);let c=r.getBoundingClientRect(),b2=b,a2=a;if(c.width<1||c.height<4)continue;
    if(c.left>=K[1]-1||c.right<=K[0]+1||(c.top+c.bottom)/2>K[3]||(c.top+c.bottom)/2<K[2])continue;
    if(c.right>K[1]+1.5||c.left<K[0]-1.5){let u=-1,v=-1;for(let i=a;i<b;i++){r.setStart(n,i);r.setEnd(n,i+1);const q=r.getBoundingClientRect();if(q.right<=K[1]+1&&q.left>=K[0]-1){if(u<0)u=i;v=i+1}}if(u<0)continue;a2=u;b2=v;r.setStart(n,u);r.setEnd(n,v);c=r.getBoundingClientRect()}
    let t=s.slice(a2,b2);const tt=cs.textTransform;if(tt=='uppercase')t=t.toUpperCase();else if(tt=='lowercase')t=t.toLowerCase();else if(tt=='capitalize')t=t.replace(/^[^\p{L}]*\p{L}/u,z=>z.toUpperCase());
    const ls=parseFloat(cs.letterSpacing)||0;
    // the text box: the font's ascent and descent around the baseline
    const h=m.A+m.B,base=c.top+(c.height-h)/2+m.A;
    let ex=bad;if(opt.check){const X=(c.left+c.right)/2,Y=base-m.x/2;if(X>=0&&Y>=0&&X<innerWidth&&Y<innerHeight){const e=document.elementFromPoint(X,Y);if(!e||!(p.contains(e)||e.contains(p)))ex=1;}else ex=1}
    W.push({t,x0:c.left+scrollX,x1:c.right+scrollX-ls,y:base+scrollY,a:m.a,d:m.d,x:m.x,fs,bad:ex,c:cs.color,w:[[c.left+scrollX,c.right+scrollX-ls,t]]})}}}
 // join words into lines
 const L=[];W.sort((a,b)=>Math.abs(a.y-b.y)>2.5?a.y-b.y:a.x0-b.x0);
 const open=[];
 for(const w of W){let best=null;for(let i=L.length-1;i>=0&&i>L.length-400;i--){const l=L[i];if(Math.abs(l.y-w.y)<=2.5&&w.x0>=l.x1-3&&w.x0-l.x1<=1.0*Math.max(w.fs,l.fs)&&Math.max(w.fs,l.fs)/Math.min(w.fs,l.fs)<1.45){best=l;break}if(w.y-l.y>40)break}
  if(best){const g=w.x0-best.x1;if(g>.12*w.fs)best.w.push(w.w[0]);else{const z=best.w[best.w.length-1];z[1]=w.x1;z[2]+=w.t}best.t+=(g>.12*w.fs?' ':'')+w.t;best.x1=Math.max(best.x1,w.x1);best.a=Math.max(best.a,w.a);best.d=Math.max(best.d,w.d);best.bad|=w.bad;best.gap=Math.max(best.gap,g/w.fs)}
  else L.push({...w,gap:0})}
 return L};
