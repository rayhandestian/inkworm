import ctypes,torch,os
from torch.autograd import Function
L=ctypes.CDLL(os.path.dirname(os.path.abspath(__file__))+'/ops.so'); L.ctc.restype=ctypes.c_double
p=lambda t:ctypes.c_void_p(t.data_ptr()); I=ctypes.c_long
class DW(Function):
    """x: N H W C, w: kh kw C"""
    @staticmethod
    def forward(c,x,w,s,pd):
        N,H,W,C=x.shape; kh,kw,_=w.shape; y=x.new_empty(N,(H+2*pd[0]-kh)//s[0]+1,(W+2*pd[1]-kw)//s[1]+1,C); c.a=(N,H,W,C,kh,kw,*s,*pd); c.save_for_backward(x,w)
        L.dw_f(p(x),p(w),p(y),*map(I,c.a)); return y
    @staticmethod
    def backward(c,g):
        x,w=c.saved_tensors; g=g.contiguous(); need=c.needs_input_grad[0]; gx=torch.empty_like(x) if need else x.new_empty(1); gw=torch.empty_like(w); L.dw_b(p(x),p(w),p(g),p(gx),p(gw),*map(I,c.a),I(int(need))); return gx if need else None,gw,None,None
class BN(Function):
    @staticmethod
    def forward(c,x,ga,be,mu,va,relu,train):
        C=x.shape[-1]; y=torch.empty_like(x)
        if train: mu=torch.empty(C); va=torch.empty(C)
        L.bn_f(p(x),p(y),p(ga),p(be),p(mu),p(va),I(x.numel()//C),I(C),I(relu),I(train)); c.save_for_backward(x,y,ga,mu,va); c.relu=relu; return y,mu,va
    @staticmethod
    def backward(c,g,_1,_2):
        x,y,ga,mu,va=c.saved_tensors; C=x.shape[-1]; g=g.contiguous(); gx=torch.empty_like(x); gg=torch.empty(C); gb=torch.empty(C)
        L.bn_b(p(x),p(y),p(g),p(gx),p(gg),p(gb),p(ga),p(mu),p(va),I(x.numel()//C),I(C),I(c.relu)); return gx,gg,gb,None,None,None,None
class CTC(Function):
    @staticmethod
    def forward(c,z,Y,yl,tl):
        N,T,K=z.shape; z=z.contiguous(); g=torch.empty_like(z); per=torch.empty(N); t=L.ctc(p(z),p(g),I(N),I(T),I(K),p(Y),p(yl),p(tl),p(per)); c.g=g; return torch.tensor(t,dtype=torch.float32)
    @staticmethod
    def backward(c,g): return c.g*g,None,None,None
if __name__=='__main__':
    import torch.nn.functional as F,time
    torch.manual_seed(0)
    for s,k,pd in (((1,1),(3,5),(1,2)),((2,2),(3,3),(1,1)),((2,1),(3,3),(1,1))):
        x=torch.randn(4,7,30,24,requires_grad=True); w=torch.randn(*k,24,requires_grad=True); y=DW.apply(x,w,s,pd); g=torch.randn_like(y); y.backward(g)
        x2=x.detach().permute(0,3,1,2).requires_grad_(); w2=w.detach().permute(2,0,1)[:,None].requires_grad_(); y2=F.conv2d(x2,w2,stride=s,padding=pd,groups=24); y2.backward(g.permute(0,3,1,2))
        print('dw',float((y-y2.permute(0,2,3,1)).abs().max()),float((x.grad-x2.grad.permute(0,2,3,1)).abs().max()),float((w.grad-w2.grad[:,0].permute(1,2,0)).abs().max()))
    for r in (0,1):
        x=(torch.randn(3000,24)*3+1).requires_grad_(); ga=torch.rand(24,requires_grad=True); be=torch.randn(24,requires_grad=True); y,m,v=BN.apply(x,ga,be,None,None,r,1); g=torch.randn_like(y); y.backward(g)
        x2=x.detach().clone().requires_grad_(); g2=ga.detach().clone().requires_grad_(); b2=be.detach().clone().requires_grad_(); y2=F.batch_norm(x2,None,None,g2,b2,True); y2=F.relu(y2) if r else y2; y2.backward(g)
        print('bn',float((y-y2).abs().max()),float((x.grad-x2.grad).abs().max()),float((ga.grad-g2.grad).abs().max()),float((be.grad-b2.grad).abs().max()))
    z=torch.randn(8,60,276,requires_grad=True); Y=torch.randint(1,9,(8*12,)); yl=torch.full((8,),12); tl=torch.randint(40,61,(8,)); l=CTC.apply(z,Y,yl,tl); l.backward(); z2=z.detach().clone().requires_grad_(); l2=F.ctc_loss(F.log_softmax(z2,-1).transpose(0,1),Y,tl,yl,reduction='sum'); l2.backward(); print('ctc',float(l),float(l2),float((z.grad-z2.grad).abs().max()))
