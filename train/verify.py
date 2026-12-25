"""python verify.py det.pt rec.pt out.json   answers of the PyTorch networks, for src/verify.js to compare"""
import torch,json,sys,numpy as np
from export import *
from quant import Quant
# run the network with rounded weights, scales and biases, as the JavaScript will
def rounded(f):
    m,K=load(f); Q=Quant(m); Q.on=False; Q.K={k:K[n] for k,n in Q.names.items()}
    freeze(m,K); return m
out=[]
for w,f in enumerate(sys.argv[1:3]):
    m=rounded(f); torch.manual_seed(0); x=torch.randn(1,24,104,1) if w else torch.randn(1,64,88,1)*.3
    with torch.no_grad(): y=m(x)
    y=y[0] if w else y[0].permute(1,2,0)
    out.append([w,x.shape[1],x.shape[2],x.flatten().tolist(),y.contiguous().flatten().tolist()])
json.dump(out,open(sys.argv[3],'w'))
