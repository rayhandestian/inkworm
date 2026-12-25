import numpy as np, json, glob, cv2, threading, queue, random, os
from charset import IDX
cv2.setNumThreads(1)
NH=24
class Shards:
    def __init__(s,d,maxsh=None):
        s.a=[];s.web=[];s.idx=[];s.t=[];s.h=[]
        for k,p in enumerate(sorted(q for e in d.split(',') for q in glob.glob(e+'/r*.json'))[:maxsh]):
            j=json.load(open(p)); a=np.load(p[:-4]+'npy',mmap_mode='r'); s.a.append(a); s.web.append(p); x=0
            o=len(s.a)-1
            for w,t,h in zip(j['w'],j['t'],j['h']): s.idx.append((o,x,w)); s.t.append(t); s.h.append(h); x+=w
        s.idx=np.array(s.idx,np.int64); s.lab=[np.array([IDX[c] for c in t],np.int64) for t in s.t]
    def __len__(s): return len(s.idx)
    def get(s,i): o,x,w=s.idx[i]; return np.asarray(s.a[o][:,x:x+w])
def aug(c,r,train=True,lim=9999,Hs=32,R0=6,RT=20,nh=NH):
    """crop the stored 32-row strip to the network's 24 rows with jitter; text body is 20 of them"""
    w=c.shape[1]
    if train:
        sy=np.exp(r.normal(0,.055)); sx=np.exp(r.normal(0,.07)); dy=r.normal(0,.7); sh=r.normal(0,.05) if r.random()<.3 else 0; mx=r.uniform(0,3.5)
    else: sy=sx=1; dy=0; sh=0; mx=1.5
    sx=min(sx,lim/(w-2*mx)); W=max(12,int(round((w-2*mx)*sx)))
    # dst (u,v) -> src
    M=np.array([[1/sx,sh,mx-sh*12+.5/sx-.5],[0,1/sy,16+dy-12/sy+.5/sy-.5]],np.float64)
    o=cv2.warpAffine(c,M,(W,nh),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    if train:
        if r.random()<.15: o+=r.normal(0,r.uniform(1,9),o.shape).astype(np.float32)
        if r.random()<.02: o=255-o
    m=o.mean(); return (o-m)/(o.std()+4)
def batch(S,ids,r,train=True,W=None):
    X=[aug(S.get(i),r,train,W or 9999) for i in ids]; W=W or (max(x.shape[1] for x in X)+7)//8*8
    B=np.empty((len(X),1,NH,W),np.float32)
    for k,x in enumerate(X): B[k,0]=np.median(x[:, ::3]); B[k,0,:,:x.shape[1]]=x
    lens=np.array([x.shape[1] for x in X]); L=[S.lab[i] for i in ids]
    return B,lens,np.concatenate(L),np.array([len(l) for l in L])
class Loader:
    def __init__(s,S,px=24*300*64,seed=0,nth=1,maxq=8,sel=None):
        s.S=S; s.px=px; s.q=queue.Queue(maxq); s.sel=np.arange(len(S)) if sel is None else sel; s.stop=False
        for i in range(nth): threading.Thread(target=s.run,args=(seed+i,),daemon=True).start()
    def run(s,seed):
        r=np.random.default_rng(seed); w=s.S.idx[:,2]
        while not s.stop:
            pool=r.choice(s.sel,6000,replace=False); W=np.minimum((w[pool]*r.uniform(1,1.12,len(pool))).astype(int)//48*48+48,1200); bs=[]     # few distinct shapes: kernels get reused
            for u in np.unique(W):
                z=r.permutation(pool[W==u]); n=max(2,int(s.px/24/u)); bs+=[(int(u),z[i:i+n]) for i in range(0,len(z)-n+1,n)]
            r.shuffle(bs)
            for u,b in bs:
                try: x=batch(s.S,b,r,True,u)
                except Exception as e: print('bad batch',repr(e)[:150],flush=True); continue
                s.q.put(x)
