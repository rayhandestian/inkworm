"""Training a network to be small. Every weight is an integer; training pays for the bits those integers cost.
The bit count is the entropy of a two-sided geometric distribution whose spread is measured per row group of each tensor."""
import torch,math
class Round(torch.autograd.Function):
    @staticmethod
    def forward(c,x): return x.round()
    @staticmethod
    def backward(c,g): return g
def H(mu):
    """bits per symbol of p(k) ~ t^|k| with mean |k| = mu"""
    mu=mu.clamp_min(1e-6); r=torch.sqrt(1+mu*mu); t=(mu/(1+r)).clamp(1e-9,1-1e-6); return -torch.log2((1-t)/(1+t))-mu*torch.log2(t)
class Quant:
    """w -> round(w*K); K is fixed per tensor when quantisation starts. Networks here are scale free (batch norm), except the last layer, which keeps w = q/K."""
    def __init__(s,m,std=1.6,stds={}):
        s.K={}; s.bits={}; s.on=True; s.m=m; s.count=0
        for n,mod in m.named_modules():
            if hasattr(mod,'q'):
                for a in ('w','dw','o','u'):
                    if isinstance(getattr(mod,a,None),torch.nn.Parameter):
                        w=getattr(mod,a); s.K[(id(mod),a)]=2**(round(math.log2(float(stds.get((n,a),std)/w.detach().std()))*8)/8)    # on the grid that the file uses for scales
                mod.q=s
        s.names={(id(mod),a):(n+'.'+a) for n,mod in m.named_modules() for a in ('w','dw','o','u') if (id(mod),a) in s.K}
    def __call__(s,w,mod,a):
        K=s.K[(id(mod),a)]; x=w*K; q=Round.apply(x)
        if s.on: s.bits[(id(mod),a)]=s.rate(x,q)
        return q/K
    def rate(s,x,q):
        v=q.abs().reshape(-1,x.shape[-1]); g=x.abs().reshape(-1,x.shape[-1]); v=v+g-g.detach()      # magnitudes of the integers, gradient of the real weights
        n=v.numel(); r=v.mean(1); c=v.mean(0); m=v.mean()
        # spread varies by row and by column: take the better explained part of both
        return torch.minimum((H(r)*v.shape[1]).sum(), (H(c)*v.shape[0]).sum())
    def total(s): return sum(s.bits.values())
