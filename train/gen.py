import sys,random,os,json,numpy as np,cv2,time,traceback
from playwright.sync_api import sync_playwright
from shot import launch,render
from crops import *
who=int(sys.argv[1]); npages=int(sys.argv[2]); out=sys.argv[3]; test=len(sys.argv)>4
os.makedirs(out,exist_ok=True); rng=random.Random(9000+who if not test else 777000+who); rng.id=f'{out}{who}'.replace('/','_')
def flush(buf,k):
    n=sum(c.shape[1] for c,_,_ in buf); a=np.empty((H,n),np.uint8); w=[];x=0
    for c,_,_ in buf: a[:,x:x+c.shape[1]]=c; x+=c.shape[1]; w.append(c.shape[1])
    np.save(f'{out}/r{who:02d}_{k:04d}.npy',a); json.dump(dict(w=w,t=[t for _,t,_ in buf],h=[round(float(h),1) for *_,h in buf]),open(f'{out}/r{who:02d}_{k:04d}.json','w'),ensure_ascii=False)
buf=[];k=0;tot=0;t0=time.time()
with sync_playwright() as p:
    br=launch(p,rng)
    for i in range(npages):
        if i%60==59: br.close(); br=launch(p,rng)
        try:
            scan=rng.random()<(.05 if MILD else .16); im,L=render(br,rng,scan,testfonts=test)
            for v in range(2):
                im2,A=degrade(im,rng,scan); M=mapL(L,A); S=line_samples(im2,M,rng); rng.shuffle(S)
                buf+=[(c,t,h) for c,t,h,*_ in S[:230 if MILD else 190]]
                if v==i%2:
                    cv2.imwrite(f'{out}/p{who:02d}_{i:05d}.png',cv2.cvtColor(im2,cv2.COLOR_BGR2GRAY),[cv2.IMWRITE_PNG_COMPRESSION,2])
                    json.dump([[*map(lambda z:round(float(z),2),(*l['p'],*l['q'],l['a'],l['d'],l['x'])),int(l['bad']),l['src']['t']] for l in M],open(f'{out}/p{who:02d}_{i:05d}.json','w'),ensure_ascii=False)
        except Exception as e:
            print('ERR',i,repr(e)[:200],flush=True)
            try: br.close()
            except Exception: pass
            br=launch(p,rng); continue
        if len(buf)>=20000: tot+=len(buf); flush(buf,k); k+=1; buf=[]; print(i,tot,round(time.time()-t0),flush=True)
    if buf: flush(buf,k)
    br.close()
