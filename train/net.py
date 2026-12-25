"""Both networks, channels last, on the primitives in ops.c. A network is a list of layers; the same list drives the JavaScript engine.
 ('c',out,k,s,p)      convolution, batch norm, relu
 ('d',out,k,s,p,res)  depthwise convolution, 1x1 convolution, batch norm, [add input,] relu"""
import torch,torch.nn as nn,torch.nn.functional as F,math
from fastops import DW,BN,CTC,L as C_,p as P_,I as I_
from charset import BASE,CHARS,comp,accs
# classes: 0 is "nothing", then the plain characters, then accented letters, scored as letter + accent
NB=len(BASE)+1; NA=len(accs)
bi=torch.tensor([0]+[BASE.index(c)+1 for c in BASE]+[BASE.index(comp[c][0])+1 for c in comp]); ai=torch.tensor([0]*NB+[1+comp[c][1] for c in comp])
SQ,BQ=8,12
class Norm(nn.Module):
    def __init__(s,c,z=1.): super().__init__(); s.g=nn.Parameter(torch.full((c,),z)); s.b=nn.Parameter(torch.zeros(c)); s.register_buffer('mu',torch.zeros(c)); s.register_buffer('va',torch.ones(c)); s.mom=.05; s.K=None
    def ints(s):
        """scale and bias on the grids of the file: powers of 2^(1/SQ), multiples of 1/BQ. s.K is what the layer's integers are divided by"""
        a=s.g/torch.sqrt(s.va+1e-5); sg=torch.sign(a.detach()); l=torch.log2(a.abs()+1e-9)-math.log2(s.K); l=l+((l*SQ).round()/SQ-l).detach(); b=s.b-s.mu*a; b=b+((b*BQ).round()/BQ-b).detach()
        return sg*2**(l+math.log2(s.K)),b
    def forward(s,x,relu):
        if s.K:         # last part of training: statistics fixed, scale and bias rounded
            a,b=s.ints(); y=x*a+b; return F.relu(y,inplace=True) if relu else y
        y,m,v=BN.apply(x,s.g,s.b,s.mu,s.va,int(relu),int(s.training))
        if s.training:
            with torch.no_grad(): s.mu.lerp_(m,s.mom); s.va.lerp_(v,s.mom)
        return y
def mm(x,w):
    s=x.shape; return torch.mm(x.reshape(-1,s[-1]).bfloat16(),w.bfloat16()).float().view(*s[:-1],w.shape[1])
class Layer(nn.Module):
    def __init__(s,ci,spec):
        super().__init__(); s.t,co,s.k,s.st,s.pd=spec[:5]; s.res=len(spec)>5 and spec[5]; s.ci,s.co=ci,co; s.q=None
        if s.t=='c': s.w=nn.Parameter(torch.randn(ci*s.k[0]*s.k[1],co)/math.sqrt(ci*s.k[0]*s.k[1]))
        else: s.dw=nn.Parameter(torch.randn(*s.k,ci)/math.sqrt(s.k[0]*s.k[1])); s.w=nn.Parameter(torch.randn(ci,co)/math.sqrt(ci))
        s.n=Norm(co)
    def forward(s,x):
        w=s.w if s.q is None else s.q(s.w,s,'w')
        if s.t=='c':
            N,H,W,C=x.shape; kh,kw=s.k
            if kw==1 and kh==H and s.pd==(0,0): x=x.permute(0,2,1,3).reshape(N,1,W,kh*C)
            else:
                a=(N,H,W,C,kh,kw,*s.st,*s.pd); y=torch.empty(N,(H+2*s.pd[0]-kh)//s.st[0]+1,(W+2*s.pd[1]-kw)//s.st[1]+1,kh*kw*C); C_.im2col(P_(x),P_(y),*map(I_,a)); x=y
            return s.n(mm(x,w),True)
        d=s.dw if s.q is None else s.q(s.dw,s,'dw')
        y=mm(DW.apply(x,d,s.st,s.pd),w)
        return F.relu(x+s.n(y,False),inplace=True) if s.res else s.n(y,True)
def D(o,k=3,s=(1,1),res=None,pad=None):
    k=(k,k) if isinstance(k,int) else k; return ('d',o,k,s,(k[0]//2,k[1]//2) if pad is None else pad,(s==(1,1) if res is None else res))
def recspec(c0=16,c1=32,c2=48,c3=64,C=112,n1=0,n2=1,n3=1,nt=4,kt=7):
    return [('c',c0,(3,3),(2,2),(1,1)),D(c1,3,res=False)]+[D(c1)]*n1+[D(c2,3,(2,2))]+[D(c2)]*n2+[D(c3,3,(2,1))]+[D(c3)]*n3+[('c',C,(3,1),(1,1),(0,0))]+[D(C,(1,kt))]*nt
class Rec(nn.Module):
    fz=False
    """24 x W line image -> W/2 steps of character scores"""
    def __init__(s,spec=None,rep=1,**k):
        super().__init__(); s.spec=spec or recspec(**k); c=1; L=[]
        for l in s.spec: L.append(Layer(c,l)); c=l[1]
        s.L=nn.ModuleList(L); s.E=c//2; s.o=nn.Parameter(torch.randn(NB+NA,s.E)*.1); s.ob=nn.Parameter(torch.zeros(NB+NA)); s.q=None
        s.register_buffer('bi',bi); s.register_buffer('ai',ai)
    def feat(s,x):
        for l in s.L: x=l(x)
        n,_,w,c=x.shape; return x.reshape(n,2*w,s.E)
    def outw(s):
        w=s.o if s.q is None else s.q(s.o,s,'o'); b=rb(s.ob,s.fz)
        A=torch.cat([torch.zeros_like(w[:1]),w[NB:]]); c=torch.cat([torch.zeros_like(b[:1]),b[NB:]])
        return w[:NB][s.bi]+A[s.ai], b[:NB][s.bi]+c[s.ai]
    def forward(s,x):
        """x: N H W 1"""
        W,b=s.outw(); return mm(s.feat(x),W.t())+b
class Det(nn.Module):
    fz=False
    """grey page -> per 4x4 cell: text-core scores of its two half rows, distance up and down to the edges of the line (in units of 8 px)"""
    def __init__(s,c1=8,c2=24,c3=32,n2=1,n4=1,ctx=((5,5),(3,9),(5,5),(3,9))):
        super().__init__(); a=[('c',c1,(3,3),(2,2),(1,1)),D(c2,3,(2,2))]+[D(c2)]*n2; b=[D(c3,3,(2,2))]+[D(c3,k) for k in ctx]
        s.spec=(a,b,[D(c2)]*n4); c=1; M=[]
        for g in s.spec[:2]:
            L=[]
            for l in g: L.append(Layer(c,l)); c=l[1]
            M.append(nn.ModuleList(L))
        s.a,s.b=M; s.u=nn.Parameter(torch.randn(c3,c2)/math.sqrt(c3)); s.un=Norm(c2); s.c=nn.ModuleList([Layer(c2,l) for l in s.spec[2]]); s.o=nn.Parameter(torch.randn(c2,4)*.05); s.ob=nn.Parameter(torch.tensor([-2.,-2.,1.,1.])); s.q=None
    def forward(s,x):
        for l in s.a: x=l(x)
        a=x
        for l in s.b: x=l(x)
        u=s.u if s.q is None else s.q(s.u,s,'u'); o=s.o if s.q is None else s.q(s.o,s,'o')
        x=s.un(mm(x,u),False).repeat_interleave(2,1).repeat_interleave(2,2)[:,:a.shape[1],:a.shape[2]]; x=F.relu(a+x,inplace=True)
        for l in s.c: x=l(x)
        return (mm(x,o)+rb(s.ob,s.fz)).permute(0,3,1,2)
def rb(b,on): return b+((b*BQ).round()/BQ-b).detach() if on else b
def freeze(m,K):
    """K: name of tensor -> divisor"""
    m.fz=True
    for n,l in m.named_modules():
        if isinstance(l,Layer): l.n.K=K[n+'.w']*(K[n+'.dw'] if l.t=='d' else 1)
        if isinstance(l,Det): l.un.K=K['.u']
def cost(m): return sum(p.numel() for p in m.parameters())
def edit(a,b):
    if a==b: return 0
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1): q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]
def greedy(lp,lens):
    a=lp.argmax(-1).cpu().numpy(); out=[]
    for r,n in zip(a,lens):
        s=[];p=0
        for c in r[:n]:
            if c!=p and c: s.append(CHARS[c-1])
            p=c
        out.append(''.join(s))
    return out
