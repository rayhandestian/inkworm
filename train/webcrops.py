"""Real screens -> training lines (data/train3/r*.npy) and finder pages (p*.png/json) with regions to ignore"""
import json,glob,random,cv2,numpy as np,os
from crops import *
from charset import IDX,norm
os.makedirs('data/train3',exist_ok=True); rng=random.Random(8); buf=[];k=0
def flush():
    global buf,k
    n=sum(c.shape[1] for c,_,_ in buf); a=np.empty((H,n),np.uint8); w=[];x=0
    for c,_,_ in buf: a[:,x:x+c.shape[1]]=c; x+=c.shape[1]; w.append(c.shape[1])
    np.save(f'data/train3/r90_{k:04d}.npy',a); json.dump(dict(w=w,t=[t for _,t,_ in buf],h=[round(float(h),1) for *_,h in buf]),open(f'data/train3/r90_{k:04d}.json','w'),ensure_ascii=False); buf=[];k+=1
tot=0; seen={}
for f in sorted(glob.glob('data/web_train/*.json')):
    j=json.load(open(f)); im=cv2.imread(f[:-4]+'png'); b=os.path.basename(f)[:-5]
    for l in j['L']:      # text that repeats on every screen of a site is kept once or twice
        l['skip']=0; key=(b[:3],l['t']); seen[key]=seen.get(key,0)+1
        if seen[key]>2: l['skip']=1
    I=[dict(x0=r[0],x1=r[2],y=r[3],a=r[3]-r[1],d=0,x=r[3]-r[1],bad=1,t='',w=[],c='') for r in j['ig']]
    for v in range(4):
        im2,A=(im,np.array([[1,0,0],[0,1,0]],float)) if v==0 else degrade(im,rng,False); M=mapL([l for l in j['L'] if not l['skip']],A); S=line_samples(im2,M,rng); buf+=[(c,t,h) for c,t,h,*_ in S]
        if v<3:
            allM=mapL(j['L']+I,A); cv2.imwrite(f'data/train3/p90_{b}_{v}.png',cv2.cvtColor(im2,cv2.COLOR_BGR2GRAY),[cv2.IMWRITE_PNG_COMPRESSION,2])
            json.dump([[*map(lambda z:round(float(z),2),(*l['p'],*l['q'],l['a'],l['d'],l['x'])),int(l['bad']),l['src']['t']] for l in allM],open(f'data/train3/p90_{b}_{v}.json','w'),ensure_ascii=False)
    if len(buf)>15000: tot+=len(buf); flush()
tot+=len(buf); flush(); print('lines',tot)
