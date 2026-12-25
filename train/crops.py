import numpy as np, cv2, random, math
from charset import IDX,norm
cv2.setNumThreads(1); import os; MILD=os.environ.get('MILD')
H=32; R0=6; RT=20   # stored crop height, first text row, text rows (ascender top to descender bottom)
MX=5
def degrade(im,rng,scan):
    """returns degraded image and the 2x3 affine that maps old coordinates to new"""
    A=np.array([[1,0,0],[0,1,0]],float); h,w=im.shape[:2]
    if scan:
        g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
        f=rng.uniform(.8,1.6) if w<1500 else rng.uniform(.5,1)
        ang=rng.gauss(0,.7) if rng.random()<.6 else 0; ang=max(-3,min(3,ang))
        M=cv2.getRotationMatrix2D((w/2,h/2),ang,f); M[0,2]+=(f-1)*w/2; M[1,2]+=(f-1)*h/2
        g=cv2.warpAffine(g,M,(int(w*f),int(h*f)),flags=cv2.INTER_AREA if f<.8 else cv2.INTER_LINEAR,borderValue=255); A=M
        if rng.random()<.5: g=cv2.GaussianBlur(g,(0,0),rng.uniform(.4,1.1)*max(1,f))
        k=rng.random()
        if k<.2: g=cv2.erode(g,np.ones((2,2),np.uint8))
        elif k<.3: g=cv2.dilate(g,np.ones((2,2),np.uint8))
        hh,ww=g.shape
        if rng.random()<.6:
            lo=cv2.resize(np.random.default_rng(rng.randrange(2**31)).uniform(rng.uniform(.6,.95),1,(4,4)).astype(np.float32),(ww,hh),interpolation=cv2.INTER_CUBIC); g=np.clip(g*lo,0,255).astype(np.uint8)
        a=rng.uniform(.5,1); b=rng.uniform(0,(1-a)*255); g=cv2.convertScaleAbs(g,alpha=a,beta=b)
        if rng.random()<.7:
            n=np.random.default_rng(rng.randrange(2**31)).normal(0,rng.uniform(2,16),(min(hh,1024),min(ww,1024))).astype(np.float32); n=np.tile(n,(hh//n.shape[0]+1,ww//n.shape[1]+1))[:hh,:ww]
            g=np.clip(g+n,0,255).astype(np.uint8)
        if rng.random()<.2: g=cv2.threshold(g,rng.randint(110,180)*a+b,255,cv2.THRESH_BINARY)[1]
        im=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)
        if rng.random()<.5: im=cv2.imdecode(cv2.imencode('.jpg',im,[1,rng.randint(30,90)])[1],1)
        return im,A
    k=rng.random()
    if k<(.62 if MILD else .3): return im,A
    if rng.random()<.6:
        f=rng.choice([.5,.6,.667,.75,.8,.9,1.1,1.25,1.33,1.5,1.7]) if w<1500 else rng.choice([.333,.4,.5,.5,.5,.6,.667,.75,.8])
        im=cv2.resize(im,None,fx=f,fy=f,interpolation=rng.choice([cv2.INTER_AREA,cv2.INTER_AREA,cv2.INTER_LINEAR,cv2.INTER_CUBIC,cv2.INTER_LANCZOS4]) if f<1 else rng.choice([cv2.INTER_LINEAR,cv2.INTER_CUBIC,cv2.INTER_NEAREST if rng.random()<.2 else cv2.INTER_LINEAR]))
        A=A*np.array([[im.shape[1]/w],[im.shape[0]/h]])
    if rng.random()<.25: im=cv2.GaussianBlur(im,(0,0),rng.uniform(.3,.8))
    if rng.random()<.3: im=cv2.convertScaleAbs(im,alpha=rng.uniform(.5,1),beta=rng.uniform(0,60))
    if rng.random()<.25:
        lut=(np.arange(256)/255.)**rng.uniform(.55,1.8)*255; im=cv2.LUT(im,lut.astype(np.uint8))
    if rng.random()<.6:
        q=rng.randint(28,95); im=cv2.imdecode(cv2.imencode('.jpg' if rng.random()<.7 else '.webp',im,[1 if True else 64,q])[1] if rng.random()<.7 else cv2.imencode('.webp',im,[cv2.IMWRITE_WEBP_QUALITY,q])[1],1)
    return im,A
def mapL(L,A):
    out=[]; s=math.sqrt(abs(A[0,0]*A[1,1]-A[0,1]*A[1,0]))
    for l in L:
        p=A@np.array([l['x0'],l['y'],1]); q=A@np.array([l['x1'],l['y'],1])
        out.append(dict(p=p,q=q,a=l['a']*s,d=l['d']*s,x=l['x']*s,bad=l['bad'],src=l))
    return out
def project(c):
    """RGB crop -> one channel along the main colour axis, text positive, unit variance"""
    f=c.astype(np.float32); z=f[R0:R0+RT].reshape(-1,3); m=z.mean(0); z=z-m; C=z.T@z/len(z)
    if C[0,0]+C[1,1]+C[2,2]<1: return None,0
    w,V=np.linalg.eigh(C); v=V[:,2]; p=z@v; sd=math.sqrt(max(w[2],1e-6))
    sk=float((p*p*p).mean())
    if sk<0: v=-v
    return ((f-m)@v)/sd, sk/sd**3
def crop(pyr,l,x0=None,x1=None,rng=None):
    p,q=l['p'],l['q']; L=np.hypot(*(q-p)); 
    if L<1: return None
    u=(q-p)/L; n=np.array([-u[1],u[0]]); s=RT/(l['a']+l['d'])
    if x0 is None: x0,x1=0,L
    W=int(round((x1-x0)*s))+2*MX; k=max(1,int(round(1/s)))
    if k>12 or W<8: return None
    if k not in pyr: 
        im=pyr[1]; hh,ww=im.shape[0]//k*k,im.shape[1]//k*k; pyr[k]=cv2.resize(im[:hh,:ww],(ww//k,hh//k),interpolation=cv2.INTER_AREA)
    vb=R0+RT*l['a']/(l['a']+l['d'])
    M=np.zeros((2,3)); M[:,0]=u/s; M[:,1]=n/s; M[:,2]=p+u*x0-u*(MX/s)-n*(vb/s)
    # pixel centres, then divide by the box factor
    M[:,2]+=(u+n)/s*.5; M/=k; M[:,2]-=.5
    return cv2.warpAffine(pyr[k],M,(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
def q8(p): return np.clip(p*40+100,0,255).astype(np.uint8)
def line_samples(im,L,rng,maxw=620):
    pyr={1:im}; out=[]; hh,ww=im.shape[:2]
    for l in L:
        if l['bad']: continue
        src=l['src']; t=norm(src['t'])
        if not t or any(c not in IDX for c in t): continue
        if l['a']+l['d']<7.5: continue
        s=RT/(l['a']+l['d']); w=src['w']; X0=src['x0']; sc=np.hypot(*(l['q']-l['p']))/max(1e-6,src['x1']-src['x0'])
        # chunks at word boundaries
        i=0
        while i<len(w):
            j=i+1; lim=maxw if rng.random()<.8 else rng.uniform(60,maxw)
            while j<len(w) and (w[j][1]-w[i][0])*sc*s<lim: j+=1
            tt=' '.join(norm(x[2]) for x in w[i:j]).strip(); a,b=(w[i][0]-X0)*sc,(w[j-1][1]-X0)*sc; whole=(i==0 and j==len(w)); i=j
            if not tt or (b-a)*s>1100: continue
            c=crop(pyr,l,a,b)
            if c is None: continue
            p,sk=project(c)
            if p is None: continue
            out.append((q8(p),tt,l['a']+l['d'],sk,src['c'],c))
    return out
