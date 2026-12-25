"""The line finder's data, targets and loss."""
import torch,torch.nn.functional as F,numpy as np,cv2,json,glob,random,threading,queue,time,math,sys
from charset import IDX,norm
SX,SY=4,2; LO,HI=8.0,31.0; LO0,HI0=6.0,40.0      # target text heights (ascender+descender, px)
def targets(lines,H,W,f,ox,oy):
    """lines in page px; returns core map (H/2,W/4) with -1 = ignore, up, down (H/4... same grid) in px, weight"""
    h2,w4=H//SY,W//SX; core=np.zeros((h2,w4),np.float32); up=np.zeros((h2,w4),np.float32); dn=np.zeros((h2,w4),np.float32); wt=np.zeros((h2,w4),np.float32)
    yc=np.arange(h2)*SY+SY/2
    for l in lines:
        x0,y0,x1,y1,a,d,xh,bad=l[:8]; x0=x0*f-ox;x1=x1*f-ox;y0=y0*f-oy;y1=y1*f-oy;a*=f;d*=f;xh*=f; h=a+d
        if x1<0 or x0>W or max(y0,y1)<-h or min(y0,y1)-h>H: continue
        c0=max(0,int(round(x0/SX-.25))); c1=min(w4,int(round(x1/SX+.25)))
        if c1<=c0: c1=c0+1
        if c0>=w4 or c1<=0: continue
        xs=np.arange(c0,min(c1,w4))*SX+SX/2; yb=y0+(xs-x0)*(y1-y0)/max(1,x1-x0); ym=yb-xh/2
        state=1 if LO<=h<=HI and not bad else 0 if (h<LO0 or h>HI0) and not bad else -1
        if state==0: continue
        ht=max(1.15,.3*xh) if state==1 else h*.5
        D=np.abs(yc[:,None]-ym[None]); M=D<=ht
        if state==-1: core[:,c0:c0+len(xs)][M & (core[:,c0:c0+len(xs)]<=0)]=-1; continue
        s=core[:,c0:c0+len(xs)]; s[M]=1; near=(D<=h*.75)&~M&(s<=0); wt[:,c0:c0+len(xs)][near]=1.5
        T=np.broadcast_to(yc[:,None]-(yb-a)[None],M.shape); B=np.broadcast_to((yb+d)[None]-yc[:,None],M.shape)
        up[:,c0:c0+len(xs)][M]=T[M]; dn[:,c0:c0+len(xs)][M]=B[M]; wt[:,c0:c0+len(xs)][M]=max(1,2.5*min(1,12/max(1,len(xs)))*2)
        # the gap just past each end of the line matters: it separates columns
        for c in (c0-2,c0-1,c0+len(xs),c0+len(xs)+1):
            if 0<=c<w4: 
                k=min(max(c-c0,0),len(xs)-1); m=np.abs(yc-ym[k])<=ht; wt[m&(core[:,c]==0),c]=3
    return core,up,dn,wt
class Pages:
    def __init__(s,d,seed=0,size=384,bs=16,pool=48,maxn=None,q=6,every=6):
        s.f=sorted(q for e in d.split(',') for q in glob.glob(e+'/p*.json'))[:maxn]; s.w=[2 if 'train3' in q else 1 for q in s.f]; s.size=size; s.bs=bs; s.r=random.Random(seed); s.pool=[]; s.np=pool; s.every=every; s.q=queue.Queue(q); s.stop=False; threading.Thread(target=s.run,daemon=True).start()
    def load(s):
        f=s.r.choices(s.f,s.w)[0]; im=cv2.imread(f[:-4]+'png',0); L=json.load(open(f)); 
        for l in L: l[7]=1 if l[7] or any(c not in IDX for c in norm(l[8])) else 0
        return im,[l[:8] for l in L if l[4]+l[5]>3]
    def sample(s):
        r=s.r; im,L=r.choice(s.pool); Z=s.size; H,W=im.shape
        hs=[l[4]+l[5] for l in L if not l[7] and l[4]+l[5]>5] or [14]; t=r.choice(hs); want=math.exp(r.uniform(math.log(8.2),math.log(30))); f=want/t
        if r.random()<.45: f=1.0
        if r.random()<.1: f=math.exp(r.uniform(math.log(.2),0))
        f=min(max(f,Z/max(H,W)*.8 if f<1 else f, .12),1.8)
        zz=int(Z/f)+2; ox=r.randint(-int(zz*.1),max(1,W-int(zz*.9))); oy=r.randint(-int(zz*.1),max(1,H-int(zz*.9)))
        x0,y0=max(0,ox),max(0,oy); c=im[y0:max(y0+1,min(H,oy+zz)),x0:max(x0+1,min(W,ox+zz))]; bg=r.choice([0,255,128,int(c[0,0]) if c.size else 0])
        P=np.full((zz,zz),bg,np.uint8); P[y0-oy:y0-oy+c.shape[0],x0-ox:x0-ox+c.shape[1]]=c
        k=max(1,int(round(1/f)));
        if k>1: q=zz//k*k; P=cv2.resize(P[:q,:q],(q//k,q//k),interpolation=cv2.INTER_AREA)
        g=f*k; M=np.array([[1/g,0,.5/g-.5],[0,1/g,.5/g-.5]]); P=cv2.warpAffine(P,M,(Z,Z),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE) if abs(g-1)>1e-6 or P.shape!=(Z,Z) else P
        if r.random()<.12: P=255-P
        if r.random()<.15: P=cv2.convertScaleAbs(P,alpha=r.uniform(.4,1),beta=r.uniform(0,100))
        T=targets(L,Z,Z,f,ox*f,oy*f)
        if r.random()<.5: P=P[:,::-1]; T=[t[:,::-1] for t in T]
        return P.copy(),[t.copy() for t in T]
    def run(s):
        while len(s.pool)<s.np:
            try: s.pool.append(s.load())
            except Exception as e: print('bad page',repr(e)[:150],flush=True)
        n=0
        while not s.stop:
            b=[s.safe() for _ in range(s.bs)]; n+=1
            s.q.put((np.stack([p for p,_ in b]).astype(np.float32)/255-.5,*[np.stack([t[k] for _,t in b]) for k in range(4)]))
            if n%s.every==0:
                try: s.pool[s.r.randrange(s.np)]=s.load()
                except Exception as e: print('bad page',repr(e)[:150],flush=True)
    def safe(s):
        while True:
            try: return s.sample()
            except Exception as e: print('bad sample',repr(e)[:150],flush=True)
def loss_fn(o,core,up,dn,wt):
    n,_,h,w=o.shape; o=o.float()
    z=torch.stack([o[:,0],o[:,1]],2).reshape(n,2*h,w)     # interleave the two half rows
    U=o[:,2].repeat_interleave(2,1); D=o[:,3].repeat_interleave(2,1)
    off=torch.tensor([-1.,1.]).repeat(h)[None,:,None]     # offsets are predicted from the centre of the 4 px cell
    care=(core>=0).float(); pos=(core>0).float(); W=care*(1+wt)
    bce=F.binary_cross_entropy_with_logits(z,pos,weight=W,reduction='sum')/W.sum()
    p=torch.sigmoid(z)*care; dice=1-(2*(p*pos).sum((1,2))+1)/((p*p).sum((1,2))+(pos).sum((1,2))+1)
    tu=(up-off)/8; td=(dn+off)/8; w=pos*wt; reg=((F.smooth_l1_loss(U,tu,reduction='none',beta=.1)+F.smooth_l1_loss(D,td,reduction='none',beta=.1))*w).sum()/(w.sum()+1)
    return bce,dice.mean(),reg
def decode(o,H=None,W=None,th=.5,minw=1):
    """o: 4 x h x w array -> list of (x0,y0,x1,y1,a_up,a_dn,score): centre line and extents above/below it"""
    p=np.empty((o.shape[1]*2,o.shape[2]),np.float32); p[::2]=o[0];p[1::2]=o[1]; b=(p>math.log(th/(1-th))).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(b,connectivity=8); out=[]
    ys,xs=np.nonzero(b); ls=lab[ys,xs]; order=np.argsort(ls,kind='stable'); ys,xs,ls=ys[order],xs[order],ls[order]; cut=np.searchsorted(ls,np.arange(1,n+1))
    for i in range(n-1):
        y,x=ys[cut[i]:cut[i+1]],xs[cut[i]:cut[i+1]]; s=1/(1+np.exp(-p[y,x])); sc=s.mean(); m=len(x)
        cy=(y//2)*4+2; top=cy-o[2][y//2,x]*8; bot=cy+o[3][y//2,x]*8
        w=s/s.sum(); xc=x*SX+SX/2; mx=(w*xc).sum(); vx=(w*(xc-mx)**2).sum(); x0,x1=x.min()*SX,(x.max()+1)*SX
        def fit(v):
            mv=(w*v).sum(); k=(w*(xc-mx)*(v-mv)).sum()/(vx+400); return mv,k
        t,kt=fit(top); bb,kb=fit(bot); k=(kt+kb)/2 if x1-x0>60 else 0
        out.append((x0,t+k*(x0-mx),x1,t+k*(x1-mx),bb-t,float(sc),m))
    return out     # x0, top at x0, x1, top at x1, height, score, cells
def detect(m,g,scales=(1,3,8)):
    """g: grey page. returns lines in page px: [x0,yt0,x1,yt1,h,score]"""
    R=[]
    for k in scales:
        H,W=g.shape
        if k>1 and min(H//k,W//k)<16: continue
        z=g if k==1 else cv2.resize(g[:H//k*k,:W//k*k],(W//k,H//k),interpolation=cv2.INTER_AREA)
        ph,pw=(-z.shape[0])%8,(-z.shape[1])%8; z=cv2.copyMakeBorder(z,0,ph,0,pw,cv2.BORDER_REPLICATE)
        with torch.no_grad(),torch.autocast('cpu',torch.bfloat16): o=m(torch.from_numpy(z.astype(np.float32)/255-.5)[None,:,:,None].contiguous())[0].float().numpy()
        for x0,t0,x1,t1,h,s,n in decode(o):
            if h<5 or x1-x0<h*.25: continue
            R.append([x0*k,t0*k,x1*k,t1*k,h*k,s,k])
    # suppress duplicates between scales: keep the higher score x fit to the scale's sweet spot
    R.sort(key=lambda r:-(r[5]-.15*abs(math.log(r[4]/r[6]/15))+.02*math.log(max(1,(r[2]-r[0])/r[4])))); K=[]
    for r in R:
        ok=True; ym=(r[1]+r[3])/2+r[4]/2
        for q in K:
            if q[6]==r[6]: continue
            iy=min(max(r[1],r[3])+r[4],max(q[1],q[3])+q[4])-max(min(r[1],r[3]),min(q[1],q[3])); ix=min(r[2],q[2])-max(r[0],q[0])
            if ix>0 and iy>0 and ix*iy>.35*min((r[2]-r[0])*r[4],(q[2]-q[0])*q[4]): ok=False;break
        if ok: K.append(r)
    return K
def evaldet(m,files,web=False,maxf=40,verbose=False):
    """fraction of true lines found with a box of the right size, and of boxes that are real"""
    m.eval(); tp=fn=fp=0; dh=[]; per=[]
    for f in files[:maxf]:
        g=cv2.imread(f[:-4]+'png',0); L=json.load(open(f))
        if web: G=[(l['x0'],l['y']-l['a'],l['x1'],l['y']-l['a'],l['a']+l['d'],l['bad'] or any(c not in IDX for c in norm(l['t']))) for l in L['L']]
        else: G=[(l[0],l[1]-l[4],l[2],l[3]-l[4],l[4]+l[5],l[7]) for l in L]
        P=detect(m,g); used=set(); t=0; cnt=0
        for q in G:
            best=0;bi=None
            for i,p in enumerate(P):
                ix=min(p[2],q[2])-max(p[0],q[0]); a0,a1=(p[1]+p[3])/2,(p[1]+p[3])/2+p[4]; b0,b1=(q[1]+q[3])/2,(q[1]+q[3])/2+q[4]; iy=min(a1,b1)-max(a0,b0)
                if ix>0 and iy>0:
                    u=ix*iy/((p[2]-p[0])*p[4]+(q[2]-q[0])*q[4]-ix*iy)
                    if u>best: best=u;bi=i
            if q[5] or q[4]<8:
                if bi is not None and best>.1: used.add(bi)
                continue
            cnt+=1
            if best>.6: tp+=1;t+=1; used.add(bi); dh.append(P[bi][4]/q[4])
            else: fn+=1
        fp+=len(P)-len(used); per.append((f,t,cnt,len(P)-len(used)))
    m.train(); return dict(recall=round(tp/(tp+fn+1e-9),4),precision=round(tp/(tp+fp+1e-9),4),hratio=(round(float(np.mean(dh)),3),round(float(np.std(dh)),3)) if dh else None),per
