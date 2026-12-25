"""python fit.py rec|det name minutes [key=value ...]   two processes, one thread each"""
import os,sys
os.environ.setdefault('OMP_NUM_THREADS','1')
import torch,torch.nn as nn,numpy as np,time,math,json,glob,random,torch.distributed as dist,torch.multiprocessing as mp
from net import *
def evalrec(m,T,ids,px=24*300*64):
    from recdata import batch
    m.eval(); q=getattr(m,'_q',None); r=np.random.default_rng(0); w=T.idx[:,2]; ids=ids[np.argsort(w[ids])]; e=n=ok=0;i=0;eb={};bad=[]
    with torch.no_grad():
        while i<len(ids):
            k=max(4,int(px/24/(w[ids[min(len(ids)-1,i+20)]]+8))); b=ids[i:i+k]; i+=k; X,wl,_,_=batch(T,b,r,False)
            y=greedy(m(torch.from_numpy(X).permute(0,2,3,1).contiguous()),(wl+3)//4*2)
            for j,t in zip(b,y):
                g=T.t[j]; d=edit(g,t.strip()); e+=d;n+=len(g);ok+=d==0; h='<10' if T.h[j]<10 else '<14' if T.h[j]<14 else '<20' if T.h[j]<20 else '20+'; z=eb.setdefault(h,[0,0]); z[0]+=d; z[1]+=len(g)
                if d: bad.append((g,t.strip()))
    m.train(); return e/n,ok/len(ids),{k:round(v[0]/v[1]*100,2) for k,v in sorted(eb.items())},bad
def main(rank,world,kind,name,minutes,o,port):
    torch.set_num_threads(1); dist.init_process_group('gloo',init_method=f'tcp://127.0.0.1:{port}',rank=rank,world_size=world,timeout=__import__('datetime').timedelta(seconds=300)); torch.manual_seed(o.get('seed',0))
    cfg=o.get('cfg',{}); m=(Rec if kind=='rec' else Det)(**cfg); say=(lambda *a:print(*a,flush=True)) if rank==0 else (lambda *a:0)
    if o.get('init'): 
        sd=torch.load(o['init'],weights_only=False); m.load_state_dict(sd['m'] if 'm' in sd else sd)
    lam=o.get('lam',0); Q=None
    if lam or o.get('quant'):
        from quant import Quant
        Q=Quant(m,std=o.get('std',1.6)); 
        if o.get('init') and 'K' in sd: Q.K={k:sd['K'][n] for k,n in Q.names.items()}
    ps=[p for p in m.parameters()]; dec=[p for n,p in m.named_parameters() if p.ndim>1]; nd=[p for p in m.parameters() if p.ndim<=1]
    lr=o.get('lr',3e-3 if kind=='rec' else 5e-3); opt=torch.optim.AdamW([dict(params=dec,weight_decay=o.get('wd',.01)),dict(params=nd,weight_decay=0)],lr=lr,betas=(.9,.98)); warm=o.get('warm',300)
    if kind=='rec':
        from recdata import Shards,Loader; S=Shards(o.get('data','data/train')); sel=np.concatenate([np.arange(len(S))]+[np.array([i for i,(k,_,_) in enumerate(S.idx) if pat in S.web[k]],np.int64) for pat,times in o.get('rep',{}).items() for _ in range(times)]); D=Loader(S,o.get('px',24*300*32),seed=100+rank+o.get('dseed',0)*10,sel=sel); say(name,'lines',len(S),'params',cost(m),cfg)
    else:
        from det import Pages; D=Pages(o.get('data','data/train'),seed=rank+o.get('dseed',0)*10,size=o.get('size',384),bs=o.get('bs',8),pool=o.get('pool',40)); say(name,'pages',len(D.f),'params',cost(m),cfg)
    frozen=False; t0=time.time(); st=0; H=[]; seen=0; target=o.get('kbit',0)*1000; lamv=lam
    while True:
        if st%10==0:
            fr=torch.tensor([(time.time()-t0)/60/minutes]); dist.broadcast(fr,0); fr=float(fr)
        if Q: Q.on=st%3==0
        if fr>=1: break
        a=min(1,(st+1)/warm)*(.5+.5*math.cos(math.pi*fr)) if not o.get('flat') else min(1,(st+1)/warm)*min(1,(1-fr)/.3)
        for g in opt.param_groups: g['lr']=lr*a+1e-6
        if Q and fr>o.get('freeze',.7) and not frozen: freeze(m,{n:Q.K[k] for k,n in Q.names.items()}); frozen=True; say(name,'norms fixed at step',st)
        if kind=='rec':
            X,wl,Y,yl=D.q.get(timeout=240); z=m(torch.from_numpy(X).permute(0,2,3,1).contiguous()); n=len(Y); loss=CTC.apply(z,torch.from_numpy(Y),torch.from_numpy(yl),torch.from_numpy((wl+3)//4*2))/n; h=[loss.item()]; seen+=len(yl)
        else:
            from det import loss_fn
            b=[torch.from_numpy(v) for v in D.q.get(timeout=240)]; l=loss_fn(m(b[0][...,None].contiguous()),*b[1:]); loss=sum(l); h=[v.item() for v in l]; seen+=len(b[0])
        if Q is not None:
            if Q.on: bits=Q.total(); kb=float(bits.detach())/1000
            h.append(kb)
            if target and Q.on: # steer the price so that the size lands on the target
                want=target*(1.35-.35*min(1,fr/.5)) if not o.get('fast') else target
                lamv=min(max(lamv*math.exp(.012*max(-1,min(1,(kb*1000/want-1)*8))),lam*.1),lam*12)
            if Q.on: loss=loss+3*lamv*bits/1000
        opt.zero_grad(); loss.backward()
        g=torch.cat([p.grad.view(-1) for p in ps]); dist.all_reduce(g); g/=world; nrm=g.norm(); g*=min(1,2/(float(nrm)+1e-6)) if math.isfinite(float(nrm)) else 0
        i=0
        for p in ps: p.grad.copy_(g[i:i+p.numel()].view_as(p)); i+=p.numel()
        opt.step(); st+=1; H.append(h)
        if st%o.get('log',500)==0: say(name,st,'%.1fm'%((time.time()-t0)/60),'loss',np.round(np.mean(H[-300:],0),4),'%.0f/s'%(seen*world/(time.time()-t0)),'q%d'%D.q.qsize(),('lam %.2e'%lamv if Q else ''))
        if rank==0 and st%4000==0: torch.save(dict(m=m.state_dict(),cfg=cfg,K={n:Q.K[k] for k,n in Q.names.items()} if Q else {},frozen=frozen),f'ck_{name}_tmp.pt')
    D.stop=True
    for b in m.buffers():
        if b.dtype==torch.float32: dist.all_reduce(b); b/=world
    if rank==0:
        torch.save(dict(m=m.state_dict(),cfg=cfg,K={n:Q.K[k] for k,n in Q.names.items()} if Q else {},frozen=frozen),f'ck_{name}.pt')
        if Q: say(name,'size %.1f kbit'%(H[-1][-1]))
        if kind=='rec':
            T=Shards('data/test'); ids=np.random.default_rng(1).choice(len(T),min(5000,len(T)),replace=False); c,acc,eb,bad=evalrec(m,T,ids); say(name,'DONE %d steps, %.2fM lines: cer %.2f%% exact %.1f%% by height %s'%(st,seen*world/1e6,c*100,acc*100,eb))
            for g,t in random.Random(0).sample(bad,min(o.get('show',0),len(bad))): say('   ',repr(g[:80]),'\n    ',repr(t[:80]))
        else:
            from det import evaldet
            say(name,'DONE',st,'steps synthetic',evaldet(m,sorted(glob.glob('data/test/p*.json')))[0]); say(name,'web dev',evaldet(m,sorted(glob.glob('data/web_dev/*.json')),True,50)[0])
    dist.barrier(); os._exit(0)
if __name__=='__main__':
    kind,name,minutes=sys.argv[1],sys.argv[2],float(sys.argv[3]); o={a.split('=',1)[0]:eval(a.split('=',1)[1]) for a in sys.argv[4:]}
    mp.spawn(main,(2,kind,name,minutes,o,random.randint(20000,50000)),2)
