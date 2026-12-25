"""checkpoint -> integers. python export.py ck_det.pt ck_rec.pt model.json"""
import torch,json,sys,math
from net import *; from net import SQ,BQ
def norm_ints(n,scale):
    g=n.g/torch.sqrt(n.va+1e-5); s=g/scale; b=n.b-n.mu*g; return s,b
def rec_(q,s,b):
    s=s.detach(); b=b.detach(); z=torch.sign(s); assert (z!=0).all()
    return dict(q=q.int().tolist(), s=[int(round(math.log2(abs(float(v))+1e-12)*SQ)) for v in s], n=[int(v<0) for v in s], b=[int(round(float(v)*BQ)) for v in b])
def export(m,K):
    out=[]; N={id(mod):n for n,mod in m.named_modules()}
    k=lambda mod,a:K[N[id(mod)]+'.'+a if N[id(mod)] else '.'+a]; Z=lambda mod,a:(getattr(mod,a).detach()*k(mod,a)).round()
    def lay(l):
        if l.t=='d': out.append(dict(q=Z(l,'dw').reshape(-1,l.ci).int().tolist()))
        s,b=norm_ints(l.n,k(l,'w')*(k(l,'dw') if l.t=='d' else 1)); out.append(rec_(Z(l,'w'),s,b))
    if isinstance(m,Rec):
        for l in m.L: lay(l)
        out.append(rec_(Z(m,'o').T,torch.full((m.o.shape[0],),1/k(m,'o')),m.ob))
        spec=m.spec
    else:
        for l in m.a: lay(l)
        for l in m.b: lay(l)
        s,b=norm_ints(m.un,k(m,'u')); out.append(rec_(Z(m,'u'),s,b))
        for l in m.c: lay(l)
        out.append(rec_(Z(m,'o'),torch.full((4,),1/k(m,'o')),m.ob)); spec=m.spec
    return dict(spec=spec,t=out)
def load(f):
    d=torch.load(f,weights_only=False); 
    kind=Det if any(k.startswith('un.') for k in d['m']) else Rec; m=kind(**d['cfg']); m.load_state_dict(d['m']); m.eval(); return m,d['K']
if __name__=='__main__':
    from quant import Quant
    r=[]
    for f in sys.argv[1:3]:
        m,K=load(f)
        if not K: Q=Quant(m,std=6); K={n:Q.K[k] for k,n in Q.names.items()}
        r.append(export(m,K))
    json.dump(r,open(sys.argv[3],'w'))
