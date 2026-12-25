const fs=require('fs'),r=require('./pack.js')(process.argv[2]),X=r.X; const t=performance.now(); X.load(r.text); console.log('load ms',(performance.now()-t).toFixed(0),X.CH.length,X.K);
const j=JSON.parse(fs.readFileSync(process.argv[3])); 
for(const [w,h,wd,x,y] of j){X.M.set(x,X.top);const [a,b]=X.net(w,h,wd),st=w?X.K:8,k=w?X.CH.length+1:4;let e=0,mx=0;for(let i=0;i<a*b;i++)for(let c=0;c<k;c++){const d=Math.abs(X.M[X.top+i*st+c]-y[i*k+c]);e=Math.max(e,d);mx=Math.max(mx,Math.abs(y[i*k+c]))}console.log('net',w,a,b,'max error',e.toFixed(4),'of',mx.toFixed(2))}
