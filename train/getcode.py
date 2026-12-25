"""python getcode.py folder...   samples source code from any folders you have"""
import os,random,glob,sys
random.seed(5)
roots={k:sys.argv[1:] for k in 'py js ts tsx vue go h c sh json md html css scss rs yml cpp hpp java kt php rb sql toml xml'.split()}
os.makedirs('code',exist_ok=True)
for e,rs in roots.items():
    fs=[]
    for r in rs:
        for d,_,f in os.walk(r):
            fs+= [os.path.join(d,x) for x in f if x.endswith('.'+e)]
            if len(fs)>40000: break
    random.shuffle(fs); out=[];n=0
    for f in fs:
        try: s=open(f,encoding='utf-8').read(200000)
        except Exception: continue
        ls=[l.rstrip().replace('\t','    ') for l in s.split('\n')]
        ls=[l for l in ls if 0<len(l.strip()) and len(l)<140]
        if len(ls)<5: continue
        i=random.randrange(max(1,len(ls)-60)); ls=ls[i:i+60]
        out.append('\n'.join(ls)); n+=len(out[-1])
        if n>1.5e6: break
    open('code/'+e,'w').write('\n\x00\n'.join(out)); print(e,len(fs),n)
